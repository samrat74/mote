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
               SCR_FOCUS, SCR_MUSIC_LIST, SCR_DECK_LIST, SCR_COUNT } mote_screen_t;

typedef struct {               /* the platform pushes this; demo values until the first push */
    uint8_t battery_pct; bool charging, low_batt;
    bool playing; char title[64], artist[48], album[48];
    uint32_t pos_s, dur_s;
    bool spotify;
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
#ifdef __cplusplus
}
#endif
#endif
