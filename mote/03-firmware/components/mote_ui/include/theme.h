/* Mote palette (R3.2, decision E10): pure green on black, dimmer green for minor text,
 * amber for alerts only. Replaces the P5 demo theme. RGB565 values for the SSD1351. */
#ifndef MOTE_THEME_H
#define MOTE_THEME_H
#include "lvgl.h"
#define TH_RGB565_BG    0x0000  /* black */
#define TH_RGB565_MAIN  0x07E0  /* 0,255,0 */
#define TH_RGB565_DIM   0x0400  /* 0,128,0 */
#define TH_RGB565_FAINT 0x0180  /* 0,48,0: bar track, lines */
#define TH_RGB565_AMBER 0xFD60  /* 255,172,0 */
#define TH_BG    lv_color_make(0, 0, 0)
#define TH_MAIN  lv_color_make(0, 255, 0)
#define TH_DIM   lv_color_make(0, 128, 0)
#define TH_FAINT lv_color_make(0, 48, 0)
#define TH_AMBER lv_color_make(255, 172, 0)
#endif
