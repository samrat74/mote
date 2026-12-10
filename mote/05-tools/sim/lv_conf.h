/* Minimal LVGL 9 config for the PC simulator (P5). */
#ifndef LV_CONF_H
#define LV_CONF_H
#define LV_COLOR_DEPTH 16
#define LV_USE_STDLIB_MALLOC LV_STDLIB_BUILTIN
#define LV_MEM_SIZE (96 * 1024)
#define LV_USE_OS LV_OS_NONE
#define LV_FONT_MONTSERRAT_12 1
#define LV_FONT_DEFAULT &lv_font_montserrat_12
#define LV_USE_LOG 0
#define LV_USE_BAR 1
#define LV_USE_LABEL 1
#define LV_DRAW_SW_COMPLEX 1
#endif
