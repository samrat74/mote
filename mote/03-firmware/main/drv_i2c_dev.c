#include "drv_i2c_dev.h"
#include "board.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "mote_bright.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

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

/* ---- MAX17260: RepSOC register 0x06, 1/256 % per bit. EZ config (cell 1,200 mAh): TODO ---- */
bool gauge_init(void) { return i2cd_add(I2C_ADDR_MAX17260, &s_gauge) == ESP_OK; }
int gauge_soc(void) {
    uint8_t b[2];
    if (!s_gauge || i2cd_rd(s_gauge, 0x06, b, 2) != ESP_OK) return -1;
    return (b[0] | b[1] << 8) >> 8;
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
