/* mote_ui: all Mote screens (LVGL 9, 128 x 128). No ESP-IDF calls: platform access only via
 * mote_hal.h. The platform creates the LVGL display, then calls mote_ui_init() and
 * mote_ui_tick() in its UI loop. Compatible with the P5 simulator (mote_ui_show/name). */
#ifndef MOTE_UI_H
#define MOTE_UI_H
#include <stdbool.h>
#include <stdint.h>
#include "mote_config.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef enum { SCR_HOME, SCR_PLAYER, SCR_CARD_FRONT, SCR_CARD_BACK, SCR_SETTINGS, SCR_LOWBATT,
               SCR_FOCUS, SCR_MUSIC_LIST, SCR_DECK_LIST, SCR_USB, SCR_PAIR, SCR_COUNT } mote_screen_t;

typedef struct {               /* the platform pushes this; demo values until the first push */
    uint8_t battery_pct; bool charging, low_batt;
    bool playing; char title[64], artist[48], album[48];
    uint32_t pos_s, dur_s;
    uint8_t source;            /* 0 card, 1 Spotify (cspot), 2 phone remote (BLE) */
    bool remote_connected;     /* phone remote link up */
    bool headphones;           /* jack detect */
} mote_ui_status_t;

void mote_ui_init(void);
void mote_ui_show(mote_screen_t s);
const char *mote_ui_name(mote_screen_t s);
void mote_ui_tick(void);                       /* poll keys, update, run LVGL timers */
bool mote_ui_handle_key(int key);              /* mote_key_t; true if handled */
void mote_ui_set_status(const mote_ui_status_t *st);
void mote_ui_set_config(const mote_config_t *c);
const mote_config_t *mote_ui_config(void);
mote_screen_t mote_ui_current(void);
/* USB drive mode screen (E28). state = mote_usb_state_t (mote_usbmode.h); OFF leaves the screen. */
void mote_ui_show_usb(int state, bool unsafe_exit);
/* BLE pairing: show the 6-digit code; centre = yes, back = no. code < 0 leaves the screen. */
void mote_ui_show_pair(int32_t code);
#ifdef __cplusplus
}
#endif
#endif
