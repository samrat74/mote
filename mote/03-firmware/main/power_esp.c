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
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali.h"
#include "esp_adc/adc_cali_scheme.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "mote_charge.h"

static const char *TAG = "power";

/* ---- F1 fast charge: CC_SENSE (GPIO3, ADC1_CH2) + gauge temperature -> BQ25186 currents ----
 * USB power: check every 50 ms (Type-C tSinkAdj 60 ms if the source lowers its Rp).
 * Battery: check USB power every 2 s (one I2C read). */
static adc_oneshot_unit_handle_t s_adc;
static adc_cali_handle_t s_cali;
static adc_channel_t s_ch;

static int cc_sense_mv(void) {
    int raw = 0, mv = 0;
    if (!s_adc || adc_oneshot_read(s_adc, s_ch, &raw) != ESP_OK) return 0;
    if (!s_cali || adc_cali_raw_to_voltage(s_cali, raw, &mv) != ESP_OK) return 0;
    return mv;                                   /* 0 = treat as Default USB (safe) */
}

static void charge_task(void *arg) {
    (void)arg;
    mote_chg_state_t st = {0};
    mote_chg_set_t last = {MOTE_CHG_NORMAL_MA, MOTE_CHG_NORMAL_ILIM, false};   /* charger_init() value */
    int32_t temp = MOTE_TEMP_UNKNOWN;
    for (unsigned n = 0;; n++) {
        if (!charger_vin_good()) {
            st = (mote_chg_state_t){0};
            if (last.fast) {                     /* next cable starts at the safe profile */
                last = (mote_chg_set_t){MOTE_CHG_NORMAL_MA, MOTE_CHG_NORMAL_ILIM, false};
                charger_set_current(last.ichg_ma, last.ilim_ma, false);
            }
            vTaskDelay(pdMS_TO_TICKS(2000));
            continue;
        }
        if (n % 20 == 0) temp = gauge_temp_c10();   /* 1 s */
        mote_chg_set_t r = mote_chg_pick(&st, cc_sense_mv(), temp, CONFIG_MOTE_CHG_FAST_MA);
        if (r.ichg_ma != last.ichg_ma || r.ilim_ma != last.ilim_ma) {
            if (charger_set_current(r.ichg_ma, r.ilim_ma, r.fast)) last = r;
        }
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}

static void charge_init(void) {
    if (!BOARD_HAS_I2C || PIN_CC_SENSE < 0) return;
    adc_unit_t unit;
    if (adc_oneshot_io_to_channel(PIN_CC_SENSE, &unit, &s_ch) != ESP_OK || unit != ADC_UNIT_1) return;
    adc_oneshot_unit_init_cfg_t u = {.unit_id = ADC_UNIT_1};
    adc_oneshot_chan_cfg_t c = {.atten = ADC_ATTEN_DB_2_5, .bitwidth = ADC_BITWIDTH_DEFAULT};  /* 0-1.25 V range */
    adc_cali_curve_fitting_config_t k = {.unit_id = ADC_UNIT_1, .chan = s_ch,
                                         .atten = ADC_ATTEN_DB_2_5, .bitwidth = ADC_BITWIDTH_DEFAULT};
    if (adc_oneshot_new_unit(&u, &s_adc) != ESP_OK ||
        adc_oneshot_config_channel(s_adc, s_ch, &c) != ESP_OK ||
        adc_cali_create_scheme_curve_fitting(&k, &s_cali) != ESP_OK) {
        ESP_LOGW(TAG, "CC_SENSE ADC not ready: charge stays at 550 mA");
        return;
    }
    xTaskCreate(charge_task, "charge", 3072, NULL, 3, NULL);
}

void power_esp_init(void) {
    input_sleep_wake_enable();
    charge_init();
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
