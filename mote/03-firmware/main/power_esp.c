/* Applies the mote_power policy to the chip: DFS + light sleep, panel + 13 V boost, Wi-Fi
 * (Spotify only), deep sleep for trip mode. Planned software. Not yet built on hardware. */
#include "power_esp.h"
#include "board.h"
#include "drv_input.h"
#include "drv_sd.h"
#include "drv_ssd1351.h"
#include "esp_log.h"
#include "esp_pm.h"
#include "esp_sleep.h"
#include "mote_spotify.h"
#include "ble_remote.h"
#include "drv_i2c_dev.h"
#include "driver/rtc_io.h"

static const char *TAG = "power";

void power_esp_init(void) {
    input_sleep_wake_enable();
}

static void set_pm(int max_mhz, bool light_sleep) {
    esp_pm_config_t c = {.max_freq_mhz = max_mhz, .min_freq_mhz = 40, .light_sleep_enable = light_sleep};
    esp_err_t e = esp_pm_configure(&c);
    if (e != ESP_OK) ESP_LOGW(TAG, "pm: %s", esp_err_to_name(e));
}

void power_esp_apply(const mote_pwr_policy_t *p, const mote_pwr_policy_t *old) {
    if (!old || p->cpu_max_mhz != old->cpu_max_mhz || p->light_sleep_ok != old->light_sleep_ok)
        set_pm(p->cpu_max_mhz, p->light_sleep_ok);
    if (!old || p->screen_on != old->screen_on) ssd1351_power(p->screen_on);
    if (!old || p->wifi_on != old->wifi_on) {
        if (p->wifi_on) mote_spotify_start(); else mote_spotify_stop();
    }
    if (!old || p->ble_on != old->ble_on) {
        if (p->ble_on) ble_remote_start(); else ble_remote_stop();
    }
    /* E25: cut card power after 60 s standby; the next file access mounts it again */
    if (old && p->card_power != old->card_power && !p->card_power) sd_power(false);
    if (p->deep_off) {
        ESP_LOGI(TAG, "off: deep sleep, wake on centre key");
        ssd1351_power(false);
        sd_unmount();
        int soc = gauge_soc();
        if (soc >= 0 && soc <= 3 && !charger_vin_good()) {
            ESP_LOGI(TAG, "empty cell: charger ship mode (wakes on USB power)");
            charger_ship_mode();                  /* SYS goes off here */
        }
        if (PIN_KEY_CENTRE >= 0 && rtc_gpio_is_valid_gpio(PIN_KEY_CENTRE)) {
            esp_sleep_enable_ext0_wakeup(PIN_KEY_CENTRE, 0);
            rtc_gpio_pullup_en(PIN_KEY_CENTRE);
        }
        esp_deep_sleep_start();
    }
}
