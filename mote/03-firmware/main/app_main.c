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
#include "ble_remote.h"
#include "esp_system.h"
#include "mote_usbmode.h"
#include "nvs_flash.h"
#include "usb_drive.h"

static const char *TAG = "mote";
static mote_pwr_t s_pwr;
static mote_bright_t s_bright;
static bool s_cfg_dirty;
static int64_t s_wake_irq_us = -1;
static mote_usb_t s_usb;
static bool s_pair_shown;

static bool phone_source(void) { return mote_ui_config()->source == MOTE_SRC_PHONE; }

/* USB drive mode (E28): run the platform side of each state change. */
static void usb_apply(void) {
    mote_ui_show_usb(s_usb.state, s_usb.unsafe_exit);
    switch (s_usb.state) {
    case MOTE_USB_STARTING:
        mote_player_stop();                                /* close the open track file */
        mote_pwr_event(&s_pwr, MOTE_EV_USB_DRIVE, 1, mote_hal_ms());
        lv_timer_handler();                                /* draw "Starting..." */
        vTaskDelay(pdMS_TO_TICKS(300));
        mote_usb_event(&s_usb, usb_drive_start() ? MOTE_USBEV_STARTED : MOTE_USBEV_START_FAIL, 0, mote_hal_ms());
        mote_ui_show_usb(s_usb.state, s_usb.unsafe_exit);
        break;
    case MOTE_USB_RESTART:
        lv_timer_handler();
        ESP_LOGI(TAG, "USB drive mode ends: restart%s", s_usb.unsafe_exit ? " (no eject: check the card on the PC)" : "");
        vTaskDelay(pdMS_TO_TICKS(1500));
        esp_restart();
        break;
    default:
        break;
    }
}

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
    mote_pwr_event(&s_pwr, MOTE_EV_SOURCE, (mote_src_t)c.source, mote_hal_ms());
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
    case MOTE_ACT_PLAY_PAUSE: if (phone_source()) ble_remote_send_cmd(MOTE_BLECMD_PLAY_PAUSE); else mote_player_toggle(); break;
    case MOTE_ACT_NEXT: if (phone_source()) ble_remote_send_cmd(MOTE_BLECMD_NEXT); else mote_player_next(); break;
    case MOTE_ACT_PREV: if (phone_source()) ble_remote_send_cmd(MOTE_BLECMD_PREV); else mote_player_prev(); break;
    case MOTE_ACT_VOLUME: {
        static int last = -1;
        if (phone_source() && last >= 0) ble_remote_send_cmd(arg > last ? MOTE_BLECMD_VOL_UP : MOTE_BLECMD_VOL_DOWN);
        else mote_player_volume(arg);
        last = arg;
        s_cfg_dirty = true;
        break;
    }
    case MOTE_ACT_USB_DRIVE:
        if (mote_usb_event(&s_usb, MOTE_USBEV_REQUEST, 0, now)) usb_apply();
        break;
    case MOTE_ACT_USB_KEY:
        if (mote_usb_event(&s_usb, arg ? MOTE_USBEV_BACK : MOTE_USBEV_CENTRE, 0, now)) usb_apply();
        break;
    case MOTE_ACT_PAIR_ANSWER:
        ble_remote_pair_answer(arg != 0);
        s_pair_shown = false;
        break;
    case MOTE_ACT_CONFIG: {
        const mote_config_t *c = mote_ui_config();
        mote_player_dsp(c->crossfeed, c->hrtf);
        s_bright.user_offset = c->bright_offset;
        mote_pwr_event(&s_pwr, MOTE_EV_SOURCE, (mote_src_t)c->source, now);
        s_cfg_dirty = true;
        break;
    }
    case MOTE_ACT_BROWN_NOISE: mote_player_brown_noise(arg); break;
    case MOTE_ACT_HAPTIC: haptic_play((uint8_t)arg); break;
    }
}

void app_main(void) {
    ESP_LOGI(TAG, "Mote firmware, board %s", BOARD_NAME);
    if (nvs_flash_init() != ESP_OK) { nvs_flash_erase(); nvs_flash_init(); }   /* BLE bonds */
    i2cd_init();
    if (BOARD_HAS_I2C) { charger_init(); gauge_init(); wheel_init(); light_init(); haptic_init(); }
    ssd1351_init();
    input_init();
    bool card = sd_mount();
    if (card) clock_restore();

    mote_player_cfg_t pc = {PIN_I2S_BCLK, PIN_I2S_WS, PIN_I2S_DOUT, PIN_AUDIO_PWR_EN, PIN_CODEC_RESET, i2cd_bus(), SD_MOUNT, sd_ensure};
    if (BOARD_HAS_AUDIO) mote_player_init(&pc);

    lv_init();
    lv_tick_set_cb(tick_cb);
    lv_display_t *disp = lv_display_create(MOTE_W, MOTE_H);
    static uint16_t buf[MOTE_W * 32];                      /* 1/4 screen partial buffer, internal RAM */
    lv_display_set_buffers(disp, buf, NULL, sizeof buf, LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_color_format(disp, LV_COLOR_FORMAT_RGB565);
    lv_display_set_flush_cb(disp, flush_cb);

    mote_pwr_init(&s_pwr, NULL, mote_hal_ms());
    mote_usb_init(&s_usb, usb_vbus_present(), mote_hal_ms());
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
            bool vbus = usb_vbus_present();
            mote_pwr_event(&s_pwr, MOTE_EV_USB, vbus, now);
            bool uch = mote_usb_event(&s_usb, MOTE_USBEV_VBUS, vbus, now);
            if (usb_drive_ejected()) uch |= mote_usb_event(&s_usb, MOTE_USBEV_EJECT, 0, now);
            uch |= mote_usb_event(&s_usb, MOTE_USBEV_TICK, 0, now);
            if (uch) { mote_pwr_event(&s_pwr, MOTE_EV_INPUT, 0, now); usb_apply(); }
            uint32_t code;                                  /* BLE pairing code on screen */
            if (ble_remote_pair_pending(&code) && !s_pair_shown) {
                mote_pwr_event(&s_pwr, MOTE_EV_INPUT, 0, now);
                mote_ui_show_pair((int32_t)code);
                s_pair_shown = true;
            }
            mote_ble_np_t np;
            bool phone = phone_source();
            if (phone) {                                     /* phone remote: show the phone's song */
                ble_remote_now_playing(&np);
                ps.playing = np.playing; ps.pos_s = np.pos_s; ps.dur_s = np.dur_s;
                snprintf(ps.title, sizeof ps.title, "%s", np.title);
            }
            int soc = gauge_soc();
            if (soc >= 0) mote_pwr_event(&s_pwr, MOTE_EV_BATTERY, soc, now);
            if (s_pwr.pol.screen_on && mote_ui_current() == SCR_PLAYER) {
                mote_ui_status_t u = {0};
                u.battery_pct = soc >= 0 ? (uint8_t)soc : 100;
                u.low_batt = s_pwr.pol.low_batt_alert;
                u.playing = ps.playing; u.pos_s = ps.pos_s; u.dur_s = ps.dur_s;
                strncpy(u.title, ps.title, sizeof u.title - 1);
                u.source = mote_ui_config()->source;
                u.remote_connected = ble_remote_connected();
                u.headphones = ps.headphones;
                u.charging = charger_state() == 1 || charger_state() == 2;
                if (phone) { snprintf(u.artist, sizeof u.artist, "%s", np.artist); snprintf(u.album, sizeof u.album, "%s", np.album); }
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
