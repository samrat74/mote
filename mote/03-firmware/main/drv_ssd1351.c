#include "drv_ssd1351.h"
#include "board.h"
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "oled";
static spi_device_handle_t s_spi;
static bool s_on;

static void cmd(uint8_t c, const uint8_t *d, int n) {
    spi_transaction_t t = {.length = 8, .tx_buffer = &c};
    gpio_set_level(PIN_OLED_DC, 0);
    spi_device_polling_transmit(s_spi, &t);
    if (n) {
        spi_transaction_t u = {.length = 8 * n, .tx_buffer = d};
        gpio_set_level(PIN_OLED_DC, 1);
        spi_device_polling_transmit(s_spi, &u);
    }
}
#define CMD(c, ...) do { const uint8_t _d[] = {__VA_ARGS__}; cmd(c, _d, sizeof _d); } while (0)

esp_err_t ssd1351_init(void) {
    spi_bus_config_t bus = {.sclk_io_num = PIN_OLED_SCLK, .mosi_io_num = PIN_OLED_MOSI, .miso_io_num = -1,
                            .quadwp_io_num = -1, .quadhd_io_num = -1, .max_transfer_sz = 128 * 128 * 2};
    ESP_ERROR_CHECK(spi_bus_initialize(SPI2_HOST, &bus, SPI_DMA_CH_AUTO));
    spi_device_interface_config_t dev = {.clock_speed_hz = 20 * 1000 * 1000, .mode = 0,
                                         .spics_io_num = PIN_OLED_CS, .queue_size = 2};
    ESP_ERROR_CHECK(spi_bus_add_device(SPI2_HOST, &dev, &s_spi));
    gpio_set_direction(PIN_OLED_DC, GPIO_MODE_OUTPUT);
    gpio_set_direction(PIN_OLED_RES, GPIO_MODE_OUTPUT);
    if (PIN_OLED_BOOST_EN >= 0) { gpio_set_direction(PIN_OLED_BOOST_EN, GPIO_MODE_OUTPUT); gpio_set_level(PIN_OLED_BOOST_EN, 0); }
    gpio_set_level(PIN_OLED_RES, 0); vTaskDelay(pdMS_TO_TICKS(2));
    gpio_set_level(PIN_OLED_RES, 1); vTaskDelay(pdMS_TO_TICKS(2));
    /* Init sequence: SSD1351 data sheet section 10 (command table). Not checked on the panel. */
    CMD(0xFD, 0x12); CMD(0xFD, 0xB1);          /* unlock */
    cmd(0xAE, NULL, 0);                         /* display off */
    CMD(0xB3, 0xF1);                            /* clock */
    CMD(0xCA, 127);                             /* mux 128 */
    CMD(0xA0, 0x74);                            /* RGB565, COM split, scan direction */
    CMD(0x15, 0, 127); CMD(0x75, 0, 127);
    CMD(0xA1, 0); CMD(0xA2, 0);
    CMD(0xB5, 0x00);                            /* GPIO off */
    CMD(0xAB, 0x01);                            /* internal VDD regulator */
    CMD(0xB1, 0x32); CMD(0xBE, 0x05); cmd(0xA6, NULL, 0);
    CMD(0xC1, 0xC8, 0xC8, 0xC8);                /* contrast A,B,C (black pixels draw no current) */
    CMD(0xC7, 0x0A);
    CMD(0xB4, 0xA0, 0xB5, 0x55); CMD(0xB6, 0x01);
    ssd1351_power(true);
    ESP_LOGI(TAG, "SSD1351 init done");
    return ESP_OK;
}

void ssd1351_power(bool on) {
    if (!s_spi || on == s_on) return;
    if (on) {
        if (PIN_OLED_BOOST_EN >= 0) { gpio_set_level(PIN_OLED_BOOST_EN, 1); vTaskDelay(pdMS_TO_TICKS(1)); }
        cmd(0xAF, NULL, 0);
    } else {
        cmd(0xAE, NULL, 0);
        if (PIN_OLED_BOOST_EN >= 0) gpio_set_level(PIN_OLED_BOOST_EN, 0);  /* true disconnect */
    }
    s_on = on;
}

void ssd1351_brightness(uint8_t master, uint8_t cg) {
    if (!s_spi) return;
    CMD(0xC7, master & 0x0F);
    CMD(0xC1, cg, cg, cg);       /* same on all channels so amber alerts keep their colour */
}

void ssd1351_draw(int x1, int y1, int x2, int y2, const uint16_t *px) {
    if (!s_spi) return;
    CMD(0x15, x1, x2); CMD(0x75, y1, y2);
    cmd(0x5C, NULL, 0);
    size_t n = (size_t)(x2 - x1 + 1) * (y2 - y1 + 1);
    uint16_t *p = (uint16_t *)px;
    for (size_t i = 0; i < n; i++) p[i] = (uint16_t)(p[i] << 8 | p[i] >> 8);  /* SPI sends MSB first */
    gpio_set_level(PIN_OLED_DC, 1);
    spi_transaction_t t = {.length = 16 * n, .tx_buffer = p};
    spi_device_polling_transmit(s_spi, &t);
}
bool ssd1351_present(void) { return s_spi != NULL; }
