#include "drv_sd.h"
#include "board.h"
#include "driver/gpio.h"
#include "driver/sdmmc_host.h"
#include "esp_log.h"
#include "esp_vfs_fat.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include <stdlib.h>

static const char *TAG = "sd";
static sdmmc_card_t *s_card;        /* mounted with FAT */
static sdmmc_card_t *s_raw;         /* raw, for USB drive mode */
static bool s_powered, s_blocked;
static SemaphoreHandle_t s_mx;   /* UI task and player task both mount on demand */
static void lock(void) { if (!s_mx) s_mx = xSemaphoreCreateRecursiveMutex(); xSemaphoreTakeRecursive(s_mx, portMAX_DELAY); }
static void unlock(void) { xSemaphoreGiveRecursive(s_mx); }

static sdmmc_host_t host_cfg(void) {
    sdmmc_host_t h = SDMMC_HOST_DEFAULT();
    h.max_freq_khz = SDMMC_FREQ_HIGHSPEED;
    return h;
}
static sdmmc_slot_config_t slot_cfg(void) {
    sdmmc_slot_config_t s = SDMMC_SLOT_CONFIG_DEFAULT();
    s.width = 1;
    s.clk = PIN_SD_CLK; s.cmd = PIN_SD_CMD; s.d0 = PIN_SD_D0;
    s.cd = SDMMC_SLOT_NO_CD;      /* detect is LOW = card in (CR-P4-6 rev 11 Dec): read by sd_card_present() */
    s.wp = SDMMC_SLOT_NO_WP;
    s.flags |= SDMMC_SLOT_FLAG_INTERNAL_PULLUP;
    return s;
}

bool sd_card_present(void) {
    if (PIN_SD_DET < 0) return true;
    static bool init;
    if (!init) {
        gpio_config_t c = {.pin_bit_mask = 1ULL << PIN_SD_DET, .mode = GPIO_MODE_INPUT, .pull_up_en = GPIO_PULLUP_ENABLE};
        gpio_config(&c);
        init = true;
    }
    return gpio_get_level(PIN_SD_DET) == 0;   /* Hirose CL0609-0032-3-00: switch closes to GND with a card */
}

static void lines_float(void) {
    /* With the card unpowered, no line may drive it (back-powering through the I/O diodes). */
    const int pins[] = {PIN_SD_CLK, PIN_SD_CMD, PIN_SD_D0};
    for (int i = 0; i < 3; i++) {
        if (pins[i] < 0) continue;
        gpio_reset_pin(pins[i]);
        gpio_set_direction(pins[i], GPIO_MODE_INPUT);
        gpio_set_pull_mode(pins[i], GPIO_FLOATING);
    }
}

void sd_power(bool on) {
    if (PIN_SD_PWR_EN < 0) { s_powered = true; return; }
    lock();
    if (on == s_powered) { unlock(); return; }
    if (!on) { sd_unmount(); lines_float(); }
    gpio_set_direction(PIN_SD_PWR_EN, GPIO_MODE_OUTPUT);
    gpio_set_level(PIN_SD_PWR_EN, on);
    if (on) vTaskDelay(pdMS_TO_TICKS(10));   /* CR-9: TPS22917 on, wait >= 5 ms, then init the card */
    s_powered = on;
    unlock();
    ESP_LOGI(TAG, "card power %s", on ? "on" : "off");
}

bool sd_mount(void) {
    if (s_card) return true;
    if (PIN_SD_CLK < 0 || s_blocked) return false;
    if (!sd_card_present()) { ESP_LOGW(TAG, "no card"); return false; }
    sd_power(true);
    sdmmc_host_t host = host_cfg();
    sdmmc_slot_config_t slot = slot_cfg();
    esp_vfs_fat_sdmmc_mount_config_t mc = {.format_if_mount_failed = false, .max_files = 4,
                                           .allocation_unit_size = 16 * 1024};
    esp_err_t e = esp_vfs_fat_sdmmc_mount(SD_MOUNT, &host, &slot, &mc, &s_card);
    if (e != ESP_OK) { ESP_LOGW(TAG, "mount failed: %s", esp_err_to_name(e)); s_card = NULL; return false; }
    ESP_LOGI(TAG, "card %s, %llu MB", s_card->cid.name,
             (unsigned long long)s_card->csd.capacity * s_card->csd.sector_size >> 20);
    return true;
}

void sd_unmount(void) { lock(); if (s_card) { esp_vfs_fat_sdcard_unmount(SD_MOUNT, s_card); s_card = NULL; } unlock(); }
bool sd_ok(void) { return s_card != NULL && !s_blocked; }
void sd_block(bool b) { s_blocked = b; }
bool sd_ensure(void) { lock(); bool r = s_blocked ? false : (s_card ? true : sd_mount()); unlock(); return r; }

sdmmc_card_t *sd_card_raw(void) {
    if (s_raw) return s_raw;
    if (PIN_SD_CLK < 0 || !sd_card_present()) return NULL;
    sd_unmount();
    sd_power(true);
    sdmmc_host_t host = host_cfg();
    sdmmc_slot_config_t slot = slot_cfg();
    if (sdmmc_host_init() != ESP_OK) return NULL;
    if (sdmmc_host_init_slot(host.slot, &slot) != ESP_OK) { sdmmc_host_deinit(); return NULL; }
    sdmmc_card_t *c = calloc(1, sizeof *c);
    if (!c || sdmmc_card_init(&host, c) != ESP_OK) { free(c); sdmmc_host_deinit(); return NULL; }
    s_raw = c;
    return c;
}
