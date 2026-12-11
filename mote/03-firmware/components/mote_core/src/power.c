#include "mote_power.h"
#include <string.h>

static const mote_pwr_cfg_t k_default = {10000, 5000, 15, 3, 60000};

static void compute(mote_pwr_t *p) {
    mote_pwr_policy_t q = {0};
    q.screen_on = p->state == MOTE_PWR_ACTIVE;
    q.wifi_on = p->state != MOTE_PWR_OFF && p->src == MOTE_SRC_SPOTIFY && !p->usb_drive;
    q.ble_on = p->state != MOTE_PWR_OFF && p->src == MOTE_SRC_PHONE && !p->usb_drive;
    /* Card power: on, except in OFF and after card_off_ms of standby (E25). In USB drive mode
     * the PC owns the card, so it stays powered. */
    q.card_power = p->state != MOTE_PWR_OFF &&
        (p->usb_drive || p->state != MOTE_PWR_STANDBY || p->now_ms - p->standby_since_ms < p->cfg.card_off_ms);
    q.low_batt_alert = !p->usb && p->soc <= p->cfg.low_alert_pct;
    q.deep_off = p->state == MOTE_PWR_OFF;
    /* Clock plan (est, from the processor notes): flashcards and menus run at 80 MHz with light
     * sleep; card music at 160 MHz (Opus about 38 MHz + DSP); Spotify at 240 MHz. An active I2S
     * channel holds a power lock, so light sleep only happens when no audio plays. */
    if (p->audio) q.cpu_max_mhz = p->src == MOTE_SRC_SPOTIFY ? 240 : 160;
    else q.cpu_max_mhz = 80;
    q.light_sleep_ok = !p->audio && !q.wifi_on && !p->usb_drive;   /* USB drive: on USB power, stay awake */
    if (p->usb_drive) q.cpu_max_mhz = 160;
    if (q.deep_off) { q.cpu_max_mhz = 80; q.light_sleep_ok = true; q.card_power = false; }
    p->pol = q;
}

void mote_pwr_init(mote_pwr_t *p, const mote_pwr_cfg_t *cfg, uint32_t now) {
    memset(p, 0, sizeof *p);
    p->cfg = cfg ? *cfg : k_default;
    p->state = MOTE_PWR_ACTIVE;
    p->app = MOTE_APP_MENU;
    p->src = MOTE_SRC_CARD;
    p->soc = 100;
    p->last_input_ms = p->now_ms = now;
    compute(p);
}

static uint32_t timeout_of(const mote_pwr_t *p) {
    return p->app == MOTE_APP_MUSIC ? p->cfg.music_timeout_ms : p->cfg.screen_timeout_ms;
}

bool mote_pwr_event(mote_pwr_t *p, mote_pwr_ev_t ev, int32_t arg, uint32_t now) {
    mote_pwr_policy_t old = p->pol;
    mote_pwr_state_t old_state = p->state;
    p->now_ms = now;
    if (p->state == MOTE_PWR_OFF) {
        /* Only USB power or a key changes OFF. The platform resets on wake. */
        if (ev == MOTE_EV_USB) p->usb = arg != 0;
        compute(p);
        return memcmp(&old, &p->pol, sizeof old) != 0;
    }
    switch (ev) {
    case MOTE_EV_INPUT:
        p->last_input_ms = now;
        p->state = MOTE_PWR_ACTIVE;
        break;
    case MOTE_EV_TICK:
        if (p->state == MOTE_PWR_ACTIVE && now - p->last_input_ms >= timeout_of(p))
            p->state = p->audio ? MOTE_PWR_SCREEN_OFF : MOTE_PWR_STANDBY;
        break;
    case MOTE_EV_APP:
        p->app = (mote_app_t)arg;
        break;
    case MOTE_EV_SOURCE:
        p->src = (mote_src_t)arg;
        break;
    case MOTE_EV_AUDIO:
        p->audio = arg != 0;
        if (!p->audio && p->state == MOTE_PWR_SCREEN_OFF) p->state = MOTE_PWR_STANDBY;
        if (p->audio && p->state == MOTE_PWR_STANDBY) p->state = MOTE_PWR_SCREEN_OFF;
        break;
    case MOTE_EV_USB:
        p->usb = arg != 0;
        break;
    case MOTE_EV_BATTERY:
        p->soc = (uint8_t)(arg < 0 ? 0 : arg > 100 ? 100 : arg);
        if (!p->usb && p->soc <= p->cfg.shutdown_pct) p->state = MOTE_PWR_OFF;
        break;
    case MOTE_EV_OFF_KEY:
        p->state = MOTE_PWR_OFF;
        break;
    case MOTE_EV_USB_DRIVE:
        p->usb_drive = arg != 0;
        if (p->usb_drive) p->audio = false;
        break;
    }
    if (p->state == MOTE_PWR_STANDBY && old_state != MOTE_PWR_STANDBY) p->standby_since_ms = now;
    if (p->state == MOTE_PWR_OFF) p->audio = false;
    compute(p);
    return old_state != p->state || memcmp(&old, &p->pol, sizeof old) != 0;
}

const char *mote_pwr_state_str(mote_pwr_state_t s) {
    static const char *n[] = {"active", "screen-off", "standby", "off"};
    return (unsigned)s < 4 ? n[s] : "?";
}
