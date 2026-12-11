#include "drv_i2c_dev.h"
#include "mote_charge.h"
#include "board.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "mote_bright.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include <stdint.h>

static const char *TAG = "i2c";
static i2c_master_bus_handle_t s_bus;
static i2c_master_dev_handle_t s_qt, s_ltr, s_gauge, s_hap;

esp_err_t i2cd_init(void) {
#if BOARD_HAS_I2C
    i2c_master_bus_config_t c = {
        .i2c_port = I2C_NUM_0, .sda_io_num = PIN_I2C_SDA, .scl_io_num = PIN_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT, .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = false,   /* board has 2.2k-4.7k pull-ups (P1) */
    };
    return i2c_new_master_bus(&c, &s_bus);
#else
    return ESP_ERR_NOT_SUPPORTED;
#endif
}
i2c_master_bus_handle_t i2cd_bus(void) { return s_bus; }

esp_err_t i2cd_add(uint8_t addr, i2c_master_dev_handle_t *out) {
    if (!s_bus) return ESP_ERR_INVALID_STATE;
    esp_err_t e = i2c_master_probe(s_bus, addr, 50);
    if (e != ESP_OK) { ESP_LOGW(TAG, "no chip at 0x%02x", addr); return e; }
    i2c_device_config_t d = {.dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = addr, .scl_speed_hz = 400000};
    return i2c_master_bus_add_device(s_bus, &d, out);
}
esp_err_t i2cd_wr8(i2c_master_dev_handle_t d, uint8_t reg, uint8_t v) {
    uint8_t b[2] = {reg, v};
    return i2c_master_transmit(d, b, 2, 50);
}
esp_err_t i2cd_rd(i2c_master_dev_handle_t d, uint8_t reg, uint8_t *buf, size_t n) {
    return i2c_master_transmit_receive(d, &reg, 1, buf, n, 50);
}

/* ---- AT42QT2120 in wheel mode (keys 0-2 = wheel electrodes). Registers: 0 chip ID (0x3E),
 * 2 detection status, 3-4 key status, 5 slider position, 8 low-power mode, 14 slider options. ---- */
static int s_last_pos = -1, s_acc;
bool wheel_init(void) {
    if (i2cd_add(I2C_ADDR_QT2120, &s_qt) != ESP_OK) return false;
    uint8_t id = 0;
    i2cd_rd(s_qt, 0, &id, 1);
    if (id != 0x3E) ESP_LOGW(TAG, "QT2120 id 0x%02x (want 0x3E)", id);
    i2cd_wr8(s_qt, 14, 0xC0);   /* slider enable + wheel */
    i2cd_wr8(s_qt, 8, 2);       /* LP mode: scan every 2 x 8 ms = 16 ms (tune for standby current) */
    return true;
}
int wheel_read_steps(bool *touching) {
    uint8_t b[4] = {0};   /* reading 2..5 also clears CHANGE */
    if (!s_qt || i2cd_rd(s_qt, 2, b, 4) != ESP_OK) { if (touching) *touching = false; return 0; }
    bool slide = b[0] & 0x02;
    if (touching) *touching = b[0] & 0x03;
    if (!slide) { s_last_pos = -1; s_acc = 0; return 0; }
    int pos = b[3];
    if (s_last_pos < 0) { s_last_pos = pos; return 0; }
    int d = pos - s_last_pos;
    if (d > 128) d -= 256;          /* wrap across 0 */
    if (d < -128) d += 256;
    s_last_pos = pos;
    s_acc += d;
    int steps = s_acc / 16;          /* 16 steps per turn (est, tune by feel) */
    s_acc -= steps * 16;
    return steps;
}

/* ---- LTR-303ALS: 0x80 ALS_CONTR, 0x85 MEAS_RATE, 0x86 PART_ID (0xA0), 0x88-0x8B data (CH1 first) ---- */
bool light_init(void) {
    if (i2cd_add(I2C_ADDR_LTR303, &s_ltr) != ESP_OK) return false;
    i2cd_wr8(s_ltr, 0x85, 0x03);    /* 100 ms integration, 500 ms rate */
    i2cd_wr8(s_ltr, 0x80, 0x01);    /* active, gain 1x */
    return true;
}
float light_read_lux(void) {
    uint8_t b[4];
    if (!s_ltr || i2cd_rd(s_ltr, 0x88, b, 4) != ESP_OK) return -1;
    uint16_t ch1 = b[0] | b[1] << 8, ch0 = b[2] | b[3] << 8;
    return mote_ltr303_lux(ch0, ch1, 1, 100);
}

/* ---- MAX17260 fuel gauge. Rsense = 10 mOhm (bom R8): capacity LSB 0.5 mAh, current LSB 156.25 uA.
 * EZ config from the ADI "MAX1726x software implementation guide" (register names and steps). ---- */
static esp_err_t g_rd16(uint8_t reg, uint16_t *v) {
    uint8_t b[2];
    esp_err_t e = i2cd_rd(s_gauge, reg, b, 2);
    *v = (uint16_t)(b[0] | b[1] << 8);
    return e;
}
static esp_err_t g_wr16(uint8_t reg, uint16_t v) {
    uint8_t b[3] = {reg, (uint8_t)v, (uint8_t)(v >> 8)};
    return i2c_master_transmit(s_gauge, b, 3, 50);
}
#define MAX_STATUS   0x00
#define MAX_REPSOC   0x06
#define MAX_TEMP     0x08
#define MAX_DESIGNCAP 0x18
#define MAX_ICHGTERM 0x1E
#define MAX_VEMPTY   0x3A
#define MAX_FSTAT    0x3D
#define MAX_CMD      0x60
#define MAX_HIBCFG   0xBA
#define MAX_MODELCFG 0xDB
#define MAX_DESIGN_MAH   1200
#define MAX_ITERM_MA     55      /* BQ25186 ITERM: 10 % of 550 mA, or 5 % of 1000 mA when fast (F1) */
/* VEmpty: VE = 3.10 V (10 mV LSB, bits 15:7) - above the charger BUVLO 3.0 V, so the gauge says
 * 0 % before the hardware cuts off. VR = 3.88 V (40 mV LSB, bits 6:0). */
#define MAX_VEMPTY_VAL   ((310u << 7) | 97u)
/* Cell NTC on TH (CR-8): set MAX17260_USE_TH_NTC to 1 after the Config register bits
 * (TSel / ETHRM) and the NTC TGain/TOff values are checked in the data sheet. Off now. */
#define MAX17260_USE_TH_NTC 0

bool gauge_init(void) {
    if (i2cd_add(I2C_ADDR_MAX17260, &s_gauge) != ESP_OK) return false;
    uint16_t st = 0;
    if (g_rd16(MAX_STATUS, &st) != ESP_OK) return false;
    if (!(st & 0x0002)) return true;                 /* POR bit clear: model already loaded */
    uint16_t f = 1;
    for (int i = 0; i < 100 && (f & 1); i++) {       /* wait for FStat.DNR = 0 */
        g_rd16(MAX_FSTAT, &f);
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    uint16_t hib = 0;
    g_rd16(MAX_HIBCFG, &hib);
    g_wr16(MAX_CMD, 0x90);                           /* exit hibernate */
    g_wr16(MAX_HIBCFG, 0x0000);
    g_wr16(MAX_CMD, 0x0000);
    g_wr16(MAX_DESIGNCAP, MAX_DESIGN_MAH * 2);       /* 0.5 mAh LSB */
    g_wr16(MAX_ICHGTERM, (uint16_t)(MAX_ITERM_MA * 1000 / 156));   /* 156.25 uA LSB */
    g_wr16(MAX_VEMPTY, MAX_VEMPTY_VAL);
    g_wr16(MAX_MODELCFG, 0x8000);                    /* refresh, 4.2 V charge, model 0 (LiCoO2) */
    uint16_t m = 0x8000;
    for (int i = 0; i < 100 && (m & 0x8000); i++) {  /* wait for the model refresh */
        g_rd16(MAX_MODELCFG, &m);
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    g_wr16(MAX_HIBCFG, hib);
    g_rd16(MAX_STATUS, &st);
    g_wr16(MAX_STATUS, st & ~0x0002);               /* clear POR */
    ESP_LOGI(TAG, "MAX17260 EZ config loaded (1200 mAh)");
    return true;
}
int gauge_soc(void) {
    uint16_t v;
    if (!s_gauge || g_rd16(MAX_REPSOC, &v) != ESP_OK) return -1;
    return v >> 8;
}
int gauge_temp_c10(void) {
    /* MAX17260_USE_TH_NTC 0: Config.TSel = 0 (POR default), so Temp is the gauge die temperature.
     * The gauge sits on the board over the cell, near U3: F1 uses it to stop fast charge when warm. */
    uint16_t v;
    if (!s_gauge || g_rd16(MAX_TEMP, &v) != ESP_OK) return INT32_MIN;
    return (int16_t)v * 10 / 256;                    /* 1/256 C LSB */
}

/* ---- BQ25186 charger. Register map: TI SLUSF69 (register summary). ---- */
static i2c_master_dev_handle_t s_chg;
#define BQ_STAT0     0x00
#define BQ_VBAT_CTRL 0x03
#define BQ_ICHG_CTRL 0x04
#define BQ_CHGCTRL0  0x05
#define BQ_IC_CTRL   0x07
#define BQ_TMR_ILIM  0x08
#define BQ_SHIP_RST  0x09
#define BQ_TS_CTRL   0x0B
bool charger_init(void) {
    if (i2cd_add(I2C_ADDR_BQ25186, &s_chg) != ESP_OK) return false;
    esp_err_t e = ESP_OK;
    e |= i2cd_wr8(s_chg, BQ_IC_CTRL, 0x87);    /* TS_EN, VLOWV 3.0 V, VRCH 100 mV, safety 6 h, WATCHDOG OFF
                                                 (else all registers go back to defaults after 160 s) */
    e |= i2cd_wr8(s_chg, BQ_VBAT_CTRL, 0x46);  /* 3.5 V + 70 x 10 mV = 4.20 V */
    e |= i2cd_wr8(s_chg, BQ_TS_CTRL, 0xC8);    /* JEITA: hot 45 C, cold 0 C, warm off, cool 10 C at 0.5x ICHG (R1.6) */
    if (e != ESP_OK) ESP_LOGE(TAG, "BQ25186 setup failed");
    /* Start at the USB 2.0 safe profile; power_esp.c (F1) raises it after the CC check. */
    return charger_set_current(MOTE_CHG_NORMAL_MA, MOTE_CHG_NORMAL_ILIM, false) && e == ESP_OK;
}
bool charger_set_current(int ichg_ma, int ilim_ma, bool fast) {
    if (!s_chg) return false;
    esp_err_t e = ESP_OK;
    /* Lower the input limit first, raise it last: never more input current than the source allows. */
    uint8_t ilim = 0x48 | mote_bq_ilim_bits(ilim_ma);       /* bits 7:3 = reset value (0x4D) */
    if (!fast) e |= i2cd_wr8(s_chg, BQ_TMR_ILIM, ilim);
    e |= i2cd_wr8(s_chg, BQ_ICHG_CTRL, mote_bq_ichg_code(ichg_ma));   /* bit 7 = 0: charge on */
    /* ITERM 5 % at fast (50 mA) or 10 % (55 mA): both near the gauge ICHGTERM 55 mA.
     * VINDPM 4.5 V. TREG 80 C (F1: less heat next to the cell; was 100 C). */
    e |= i2cd_wr8(s_chg, BQ_CHGCTRL0, fast ? 0x15 : 0x25);
    if (fast) e |= i2cd_wr8(s_chg, BQ_TMR_ILIM, ilim);
    if (e != ESP_OK) ESP_LOGE(TAG, "BQ25186 current set failed");
    else ESP_LOGI(TAG, "charge %d mA, input %d mA%s", ichg_ma, ilim_ma, fast ? " (fast)" : "");
    return e == ESP_OK;
}
bool charger_vin_good(void) {
    uint8_t v;
    if (!s_chg) return true;
    return i2cd_rd(s_chg, BQ_STAT0, &v, 1) == ESP_OK && (v & 0x01);
}
int charger_state(void) {
    uint8_t v;
    if (!s_chg || i2cd_rd(s_chg, BQ_STAT0, &v, 1) != ESP_OK) return -1;
    return (v >> 5) & 3;
}
void charger_ship_mode(void) {
    if (s_chg) i2cd_wr8(s_chg, BQ_SHIP_RST, 0x51);   /* EN_RST_SHIP = 10 (ship), PB default, EN_PUSH */
}

/* ---- DRV2605L + LRA: 0x01 mode, 0x03 library, 0x04 sequence, 0x0C GO, 0x1A feedback ---- */
bool haptic_init(void) {
    if (PIN_HAPTIC_EN >= 0) {
        gpio_set_direction(PIN_HAPTIC_EN, GPIO_MODE_OUTPUT);
        gpio_set_level(PIN_HAPTIC_EN, 1);
        vTaskDelay(pdMS_TO_TICKS(2));
    }
    if (i2cd_add(I2C_ADDR_DRV2605L, &s_hap) != ESP_OK) return false;
    i2cd_wr8(s_hap, 0x01, 0x00);    /* out of standby, internal trigger */
    i2cd_wr8(s_hap, 0x1A, 0xB6);    /* LRA mode (bit 7). Auto-calibration: TODO at bring-up */
    i2cd_wr8(s_hap, 0x03, 6);       /* LRA library */
    if (PIN_HAPTIC_EN >= 0) gpio_set_level(PIN_HAPTIC_EN, 0);
    return true;
}
void haptic_play(uint8_t effect) {
    if (!s_hap) return;
    if (PIN_HAPTIC_EN >= 0) gpio_set_level(PIN_HAPTIC_EN, 1);
    i2cd_wr8(s_hap, 0x01, 0x00);
    i2cd_wr8(s_hap, 0x04, effect);
    i2cd_wr8(s_hap, 0x05, 0);
    i2cd_wr8(s_hap, 0x0C, 1);
    /* EN goes low again in power_esp after the effect (about 100 ms) */
}
