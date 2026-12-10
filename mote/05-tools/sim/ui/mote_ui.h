#ifndef MOTE_UI_H
#define MOTE_UI_H
#ifdef __cplusplus
extern "C" {
#endif
typedef enum { SCR_HOME, SCR_PLAYER, SCR_CARD_FRONT, SCR_CARD_BACK, SCR_SETTINGS, SCR_LOWBATT, SCR_COUNT } mote_screen_t;
void mote_ui_init(void);                 /* create the LVGL display */
void mote_ui_show(mote_screen_t s);      /* load a screen (demo data) */
const char *mote_ui_name(mote_screen_t s);
#ifdef __cplusplus
}
#endif
#endif
