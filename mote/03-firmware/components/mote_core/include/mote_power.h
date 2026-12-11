/* Power manager state machine (R1, R3.4, R6.1). Pure logic: the platform feeds events
 * and applies the policy. Planned software. Not yet built on hardware. */
#ifndef MOTE_POWER_H
#define MOTE_POWER_H
#include <stdbool.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef enum {
    MOTE_PWR_ACTIVE,      /* screen on */
    MOTE_PWR_SCREEN_OFF,  /* screen off, audio plays */
    MOTE_PWR_STANDBY,     /* screen off, no audio: light sleep, wake on wheel/keys */
    MOTE_PWR_OFF          /* trip mode or empty battery: deep sleep / charger ship mode */
} mote_pwr_state_t;

typedef enum { MOTE_APP_MENU, MOTE_APP_MUSIC, MOTE_APP_FLASHCARDS, MOTE_APP_FOCUS, MOTE_APP_SETTINGS } mote_app_t;
typedef enum { MOTE_SRC_CARD, MOTE_SRC_SPOTIFY, MOTE_SRC_PHONE } mote_src_t; /* PHONE = BLE remote */

typedef enum {
    MOTE_EV_INPUT,        /* any key or wheel touch */
    MOTE_EV_TICK,         /* call often (each UI loop); uses now_ms */
    MOTE_EV_APP,          /* arg = mote_app_t */
    MOTE_EV_SOURCE,       /* arg = mote_src_t */
    MOTE_EV_AUDIO,        /* arg = 1 playing, 0 stopped */
    MOTE_EV_USB,          /* arg = 1 power present, 0 removed */
    MOTE_EV_BATTERY,      /* arg = state of charge, % */
    MOTE_EV_OFF_KEY,      /* long press: trip mode off; from OFF a key press wakes (reset) */
    MOTE_EV_USB_DRIVE     /* arg = 1 USB drive mode on (E28), 0 off */
} mote_pwr_ev_t;

typedef struct {
    bool screen_on;       /* panel on; 13 V boost follows this (R3.1) */
    bool wifi_on;         /* only for the Spotify source (R6.1) */
    bool ble_on;          /* only for the phone-remote source (R6.2) */
    bool card_power;      /* microSD power switch, GPIO45 (E25) */
    bool light_sleep_ok;  /* CPU may light-sleep when idle */
    bool low_batt_alert;  /* amber alert */
    bool deep_off;        /* platform must enter OFF now */
    uint16_t cpu_max_mhz;
} mote_pwr_policy_t;

typedef struct {
    uint32_t screen_timeout_ms;    /* 10 s (R3.4) */
    uint32_t music_timeout_ms;     /* 5 s in the music screen */
    uint8_t  low_alert_pct;        /* 15 */
    uint8_t  shutdown_pct;         /* 3 */
    uint32_t card_off_ms;          /* standby time before the microSD power is cut: 60 s */
} mote_pwr_cfg_t;

typedef struct {
    mote_pwr_cfg_t cfg;
    mote_pwr_state_t state;
    mote_app_t app;
    mote_src_t src;
    bool audio, usb, usb_drive;
    uint32_t standby_since_ms;
    uint8_t soc;
    uint32_t last_input_ms, now_ms;
    mote_pwr_policy_t pol;
} mote_pwr_t;

void mote_pwr_init(mote_pwr_t *p, const mote_pwr_cfg_t *cfg, uint32_t now_ms); /* cfg NULL = defaults */
/* Returns true if the policy changed (the platform then applies p->pol). */
bool mote_pwr_event(mote_pwr_t *p, mote_pwr_ev_t ev, int32_t arg, uint32_t now_ms);
const char *mote_pwr_state_str(mote_pwr_state_t s);
#ifdef __cplusplus
}
#endif
#endif
