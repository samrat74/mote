/* Demo screens (P5). Planned software. Not yet built on hardware. Static demo data. */
#include "mote_ui.h"
#include "theme.h"
#include "../mote_hal.h"
#include <stdio.h>

static lv_obj_t *base(void) {
    lv_obj_t *s = lv_obj_create(NULL);
    lv_obj_set_style_bg_color(s, TH_BG, 0);
    lv_obj_set_style_bg_opa(s, LV_OPA_COVER, 0);
    lv_obj_set_style_border_width(s, 0, 0);
    lv_obj_set_style_pad_all(s, 0, 0);
    lv_obj_remove_flag(s, LV_OBJ_FLAG_SCROLLABLE);
    return s;
}
static lv_obj_t *label(lv_obj_t *p, const char *t, lv_color_t c, int x, int y, int w) {
    lv_obj_t *l = lv_label_create(p);
    lv_label_set_text(l, t);
    lv_obj_set_style_text_color(l, c, 0);
    lv_obj_set_style_text_font(l, &lv_font_montserrat_12, 0);
    lv_obj_set_pos(l, x, y);
    if (w) { lv_obj_set_width(l, w); lv_label_set_long_mode(l, LV_LABEL_LONG_WRAP); }
    return l;
}
static void status(lv_obj_t *s, const char *title) {
    label(s, title, TH_DIM, 2, 1, 0);
    label(s, "78%", TH_DIM, 100, 1, 0);
    lv_obj_t *ln = lv_obj_create(s);
    lv_obj_set_size(ln, 124, 1); lv_obj_set_pos(ln, 2, 16);
    lv_obj_set_style_bg_color(ln, TH_DIM, 0); lv_obj_set_style_border_width(ln, 0, 0);
}
static lv_obj_t *bar(lv_obj_t *s, int y, int pct, lv_color_t c) {
    lv_obj_t *b = lv_bar_create(s);
    lv_obj_set_size(b, 120, 5); lv_obj_set_pos(b, 4, y);
    lv_bar_set_value(b, pct, LV_ANIM_OFF);
    lv_obj_set_style_bg_color(b, lv_color_make(0, 50, 0), LV_PART_MAIN);
    lv_obj_set_style_bg_color(b, c, LV_PART_INDICATOR);
    lv_obj_set_style_radius(b, 0, LV_PART_MAIN); lv_obj_set_style_radius(b, 0, LV_PART_INDICATOR);
    return b;
}
static void menu_row(lv_obj_t *s, int i, const char *t, bool sel) {
    int y = 22 + i * 17;
    if (sel) {
        lv_obj_t *r = lv_obj_create(s);
        lv_obj_set_size(r, 124, 16); lv_obj_set_pos(r, 2, y - 1);
        lv_obj_set_style_bg_color(r, TH_MAIN, 0); lv_obj_set_style_border_width(r, 0, 0);
        lv_obj_set_style_radius(r, 0, 0);
        lv_obj_remove_flag(r, LV_OBJ_FLAG_SCROLLABLE);
    }
    label(s, t, sel ? TH_BG : TH_MAIN, 6, y, 116);
}

static lv_obj_t *build(mote_screen_t id) {
    lv_obj_t *s = base();
    switch (id) {
    case SCR_HOME:
        status(s, "MOTE");
        menu_row(s, 0, "Music", true);   menu_row(s, 1, "Flashcards", false);
        menu_row(s, 2, "Timer", false);  menu_row(s, 3, "Settings", false);
        break;
    case SCR_PLAYER:
        status(s, "PLAYING");
        label(s, "Weightless", TH_MAIN, 4, 26, 120);
        label(s, "Marconi Union", TH_DIM, 4, 42, 120);
        label(s, "Ambient 1", TH_DIM, 4, 56, 120);
        bar(s, 84, 38, TH_MAIN);
        label(s, "1:52", TH_DIM, 4, 94, 0); label(s, "-3:03", TH_DIM, 88, 94, 0);
        label(s, "Vol 12  Crossfeed on", TH_DIM, 4, 112, 0);
        break;
    case SCR_CARD_FRONT:
        status(s, "BIO  7/20");
        label(s, "Which organelle makes ATP by respiration?", TH_MAIN, 6, 34, 116);
        label(s, "Press centre to flip", TH_DIM, 6, 108, 120);
        break;
    case SCR_CARD_BACK:
        status(s, "BIO  7/20");
        label(s, "Mitochondrion", TH_MAIN, 6, 30, 116);
        label(s, "L Again 1d R Good 6d", TH_DIM, 2, 96, 0);
        label(s, "U Hard 3d  D Easy 9d", TH_DIM, 2, 110, 0);
        break;
    case SCR_SETTINGS:
        status(s, "SETTINGS");
        menu_row(s, 0, "Brightness   60%", true);   menu_row(s, 1, "Timeout      30 s", false);
        menu_row(s, 2, "Crossfeed    On", false);   menu_row(s, 3, "HRTF        Off", false);
        break;
    case SCR_LOWBATT:
        label(s, "LOW BATTERY", TH_AMBER, 18, 40, 0);
        label(s, "Charge with USB-C", TH_AMBER, 10, 62, 0);
        label(s, "5%", TH_AMBER, 50, 84, 0);
        break;
    default: break;
    }
    return s;
}

static const char *names[SCR_COUNT] = {"home", "player", "card_front", "card_back", "settings", "low_battery"};
const char *mote_ui_name(mote_screen_t s) { return names[s]; }

void mote_ui_show(mote_screen_t id) {
    lv_obj_t *prev = lv_screen_active();
    lv_obj_t *s = build(id);
    lv_screen_load(s);
    if (prev) lv_obj_delete(prev);
}

void mote_ui_init(void) { /* theme and fonts are set per object in this demo */ }
