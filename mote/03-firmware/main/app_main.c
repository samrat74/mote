/* Mote firmware entry. UI loop on core 0, player on core 1.
 * Planned software. Not yet built on hardware. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include "app.h"
#include "board.h"
#include "drv_i2c_dev.h"
#include "drv_input.h"
#include "drv_sd.h"
#include "drv_ssd1351.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "lvgl.h"
#include "mote_bright.h"
#include "mote_config.h"
#include "mote_player.h"
#include "mote_power.h"
#include "mote_ui.h"
#include "power_esp.h"

static const char *TAG = "mote";
static mote_pwr_t s_pwr;
static mote_bright_t s_bright;
static bool s_cfg_dirty;
static int64_t s_wake_irq_us = -1;

/* ---- LVGL glue ---- */
static uint32_t tick_cb(void) { return (uint32_t)(esp_timer_get_time() / 1000); }
static void flush_cb(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    mote_hal_flush(a->x1, a->y1, a->x2, a->y2, (const uint16_t *)px);
    lv_display_flush_ready(d);
    if (s_wake_irq_us >= 0) {   /* R1.4: wake-to-drawn-screen time */
        ESP_LOGI(TAG, "wake to drawn: %lld ms", (esp_timer_get_time() - s_wake_irq_us) / 1000);
        s_wake_irq_us = -1;
    }
}

/* ---- settings and clock files ---- */
static void load_config(void) {
    mote_config_t c; mote_config_defaults(&c);
    char b[512];
    int n = mote_hal_read_file("/MOTE/config.json", b, sizeof b);
    if (n > 0) mote_config_parse(b, (size_t)n, &c);
    mote_ui_set_config(&c);
    mote_player_volume(c.volume);
    mote_player_dsp(c.crossfeed, c.hrtf);
    mote_bright_init(&s_bright, c.bright_offset);
    mote_pwr_event(&s_pwr, MOTE_EV_SOURCE, c.source ? MOTE_SRC_SPOTIFY : MOTE_SRC_CARD, mote_hal_ms());
}
static void save_config(void) {
    char b[512];
    int n = mote_config_write(mote_ui_config(), b, sizeof b);
    if (n > 0) mote_hal_write_file("/MOTE/config.json", b, (size_t)n);
    s_cfg_dirty = false;
}
static void clock_restore(void) {          /* keep the day count after power loss */
    char b[24]; int n = mote_hal_read_file("/MOTE/clock", b, sizeof b - 1);
    if (n <= 0) return;
    b[n] = 0;
    long long saved = atoll(b);
    struct timeval tv; gettimeofday(&tv, NULL);
    if (tv.tv_sec < saved) { tv.tv_sec = saved; tv.tv_usec = 0; settimeofday(&tv, NULL); }
}
static void clock_save(void) {
    struct timeval tv; gettimeofday(&tv, NULL);
    char b[24]; int n = snprintf(b, sizeof b, "%lld\n", (long long)tv.tv_sec);
    mote_hal_write_file("/MOTE/clock", b, (size_t)n);
}

/* ---- actions from the UI ---- */
void app_action(mote_action_t a, int32_t arg, const char *s) {
    uint32_t now = mote_hal_ms();
    switch (a) {
    case MOTE_ACT_ACTIVITY: mote_pwr_event(&s_pwr, MOTE_EV_INPUT, 0, now); break;
    case MOTE_ACT_APP: mote_pwr_event(&s_pwr, MOTE_EV_APP, arg, now); break;
    case MOTE_ACT_PLAY_PLAYLIST: mote_player_play_playlist(s); break;
    case MOTE_ACT_PLAY_PAUSE: mote_player_toggle(); break;
    case MOTE_ACT_NEXT: mote_player_next(); break;
    case MOTE_ACT_PREV: mote_player_prev(); break;
    case MOTE_ACT_VOLUME: mote_player_volume(arg); s_cfg_dirty = true; break;
    case MOTE_ACT_CONFIG: {
        const mote_config_t *c = mote_ui_config();
        mote_player_dsp(c->crossfeed, c->hrtf);
        s_bright.user_offset = c->bright_offset;
        mote_pwr_event(&s_pwr, MOTE_EV_SOURCE, c->source ? MOTE_SRC_SPOTIFY : MOTE_SRC_CARD, now);
        s_cfg_dirty = true;
        break;
    }
    case MOTE_ACT_BROWN_NOISE: mote_player_brown_noise(arg); break;
    case MOTE_ACT_HAPTIC: haptic_play((uint8_t)arg); break;
    }
}

void app_main(void) {
    ESP_LOGI(TAG, "Mote firmware, board %s", BOARD_NAME);
    i2cd_init();
    if (BOARD_HAS_I2C) { wheel_init(); light_init(); gauge_init(); haptic_init(); }
    ssd1351_init();
    input_init();
    bool card = sd_mount();
    if (card) clock_restore();

    mote_player_cfg_t pc = {PIN_I2S_BCLK, PIN_I2S_WS, PIN_I2S_DOUT, PIN_AUDIO_PWR_EN, PIN_CODEC_RESET, i2cd_bus(), SD_MOUNT};
    if (BOARD_HAS_AUDIO) mote_player_init(&pc);

    lv_init();
    lv_tick_set_cb(tick_cb);
    lv_display_t *disp = lv_display_create(MOTE_W, MOTE_H);
    static uint16_t buf[MOTE_W * 32];                      /* 1/4 screen partial buffer, internal RAM */
    lv_display_set_buffers(disp, buf, NULL, sizeof buf, LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_color_format(disp, LV_COLOR_FORMAT_RGB565);
    lv_display_set_flush_cb(disp, flush_cb);

    mote_pwr_init(&s_pwr, NULL, mote_hal_ms());
    mote_ui_init();
    load_config();
    power_esp_init();
    mote_pwr_policy_t applied = s_pwr.pol;
    power_esp_apply(&applied, NULL);

    uint32_t last_slow = 0, last_auto = 0;
    (void)last_auto;
    for (;;) {
        uint32_t now = mote_hal_ms();
#if CONFIG_MOTE_AUTOPRESS_MS > 0
        if (now - last_auto >= CONFIG_MOTE_AUTOPRESS_MS) { input_inject(MOTE_KEY_CENTRE); last_auto = now; }
#endif
        if (!s_pwr.pol.screen_on) {
            /* Screen off: wheel or centre only wakes the screen (no action). Side keys
             * (back, play/pause, next) still work with the screen off. */
            mote_key_t k = input_get();
            if (k == MOTE_KEY_SIDE2 || k == MOTE_KEY_SIDE3) mote_ui_handle_key(k);
            else if (k != MOTE_KEY_NONE) {
                mote_pwr_event(&s_pwr, MOTE_EV_INPUT, 0, now);
                s_wake_irq_us = input_last_irq_us();
                lv_obj_invalidate(lv_screen_active());     /* redraw at once */
            }
        }
        mote_ui_tick();                                    /* keys -> UI -> app_action */

        if (now - last_slow >= 500) {                     /* 2 Hz: light, battery, player, timeout */
            last_slow = now;
            float lux = light_read_lux();
            if (lux >= 0 && s_pwr.pol.screen_on) {
                uint8_t m, c;
                mote_bright_to_ssd1351(mote_bright_update(&s_bright, lux), &m, &c);
                ssd1351_brightness(m, c);
            }
            mote_player_status_t ps; mote_player_status(&ps);
            mote_pwr_event(&s_pwr, MOTE_EV_AUDIO, ps.playing, now);
            int soc = gauge_soc();
            if (soc >= 0) mote_pwr_event(&s_pwr, MOTE_EV_BATTERY, soc, now);
            if (s_pwr.pol.screen_on && mote_ui_current() == SCR_PLAYER) {
                mote_ui_status_t u = {0};
                u.battery_pct = soc >= 0 ? (uint8_t)soc : 100;
                u.low_batt = s_pwr.pol.low_batt_alert;
                u.playing = ps.playing; u.pos_s = ps.pos_s; u.dur_s = ps.dur_s;
                strncpy(u.title, ps.title, sizeof u.title - 1);
                mote_ui_set_status(&u);
            }
            if (s_cfg_dirty) save_config();
        }
        mote_pwr_event(&s_pwr, MOTE_EV_TICK, 0, now);
        if (memcmp(&applied, &s_pwr.pol, sizeof applied) != 0) {
            mote_pwr_policy_t old = applied;
            applied = s_pwr.pol;
            if (!applied.screen_on && card) clock_save();
            power_esp_apply(&applied, &old);
        }
        /* Screen on: 30 ms loop for LVGL. Screen off: block on input so the chip light-sleeps. */
        if (s_pwr.pol.screen_on) vTaskDelay(pdMS_TO_TICKS(30));
        else input_wait(1000);
    }
}
