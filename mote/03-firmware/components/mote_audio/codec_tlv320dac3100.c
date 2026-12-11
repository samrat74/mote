#include "codec_tlv320dac3100.h"
#include "driver/gpio.h"
#include "esp_log.h"
#include "esp_check.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "codec";
static i2c_master_dev_handle_t s_dev;
static codec_cfg_t s_cfg;

static esp_err_t wr(uint8_t reg, uint8_t v) { uint8_t b[2] = {reg, v}; return i2c_master_transmit(s_dev, b, 2, 50); }
static esp_err_t page(uint8_t p) { return wr(0x00, p); }

void codec_power(bool on) {
    if (s_cfg.pwr_en_gpio >= 0) gpio_set_level(s_cfg.pwr_en_gpio, on);
}

esp_err_t codec_init(const codec_cfg_t *c) {
    s_cfg = *c;
    if (c->pwr_en_gpio >= 0) gpio_set_direction(c->pwr_en_gpio, GPIO_MODE_OUTPUT);
    if (c->reset_gpio >= 0) gpio_set_direction(c->reset_gpio, GPIO_MODE_OUTPUT);
    codec_power(true);
    vTaskDelay(pdMS_TO_TICKS(5));                     /* LDOs settle */
    if (c->reset_gpio >= 0) {
        gpio_set_level(c->reset_gpio, 0); vTaskDelay(pdMS_TO_TICKS(1));
        gpio_set_level(c->reset_gpio, 1); vTaskDelay(pdMS_TO_TICKS(1));
    }
    if (!s_dev) {
        i2c_device_config_t d = {.dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = 0x18, .scl_speed_hz = 400000};
        ESP_RETURN_ON_ERROR(i2c_master_bus_add_device(c->bus, &d, &s_dev), TAG, "add");
    }
    esp_err_t e = ESP_OK;
    e |= page(0); e |= wr(0x01, 0x01);               /* software reset */
    vTaskDelay(pdMS_TO_TICKS(2));
    /* clocks: PLL_CLKIN = BCLK (bits 3:2 = 01), CODEC_CLKIN = PLL (bits 1:0 = 11) */
    e |= wr(0x04, 0x07);
    e |= wr(0x05, 0x91);                              /* PLL on, P = 1, R = 1 */
    e |= wr(0x06, 32);                                /* J = 32 */
    e |= wr(0x07, 0); e |= wr(0x08, 0);               /* D = 0 */
    vTaskDelay(pdMS_TO_TICKS(10));                    /* PLL lock */
    e |= wr(0x0B, 0x88);                              /* NDAC = 8, on */
    e |= wr(0x0C, 0x82);                              /* MDAC = 2, on */
    e |= wr(0x0D, 0x00); e |= wr(0x0E, 0x80);         /* DOSR = 128 */
    e |= wr(0x1B, 0x00);                              /* I2S, 16-bit, BCLK and WCLK are inputs */
    e |= wr(0x3C, 0x01);                              /* processing block PRB_P1 */
    e |= wr(0x33, 0x04);                              /* GPIO1 = general-purpose input (reg 51 bits 5:2 = 0001), CR-P4-6 */
    /* analog: page 1 */
    e |= page(1);
    e |= wr(0x1F, 0x04);                              /* HP drivers off for now, common mode (check) */
    e |= wr(0x23, 0x44);                              /* DAC L -> mixer L, DAC R -> mixer R */
    e |= wr(0x28, 0x06); e |= wr(0x29, 0x06);         /* HPL/HPR 0 dB, unmuted */
    e |= wr(0x2A, 0x04);                              /* class-D 6 dB, unmuted */
    e |= wr(0x24, 0x92); e |= wr(0x25, 0x92);         /* analog volume to HP (check) */
    e |= wr(0x26, 0x92);                              /* analog volume to speaker (check) */
    e |= page(0);
    e |= wr(0x3F, 0xD4);                              /* DAC L and R on, L<-left, R<-right */
    e |= wr(0x40, 0x00);                              /* unmute */
    codec_route(true);                                /* speaker until the jack is read */
    if (e != ESP_OK) ESP_LOGE(TAG, "codec init: I2C error");
    return e == ESP_OK ? ESP_OK : ESP_FAIL;
}

void codec_volume(int v) {
    if (!s_dev) return;
    if (v < 0) v = 0;
    if (v > 30) v = 30;
    /* 0..30 -> -63.5 dB .. 0 dB in 0.5 dB steps (reg 0x41/0x42, signed). 2 dB per step at the top. */
    int half_db = v == 0 ? -127 : -(30 - v) * 4;
    page(0);
    wr(0x41, (uint8_t)(int8_t)half_db);
    wr(0x42, (uint8_t)(int8_t)half_db);
}

bool codec_jack_plugged(bool *ok) {
    uint8_t reg = 0x33, v = 0;
    *ok = false;
    if (!s_dev) return false;
    if (page(0) != ESP_OK) return false;
    if (i2c_master_transmit_receive(s_dev, &reg, 1, &v, 1, 50) != ESP_OK) return false;
    *ok = true;
    return (v & 0x02) == 0;                           /* bit 1 = GPIO1 input value; LOW = plug in (check DS) */
}

void codec_route(bool speaker) {
    if (!s_dev) return;
    page(1);
    wr(0x1F, speaker ? 0x04 : 0xC4);                  /* HP drivers on (bits 7:6) when not speaker */
    wr(0x20, speaker ? 0x86 : 0x06);                  /* class-D on (bit 7) for speaker */
    page(0);
}
