/* mote_ui.c: Mote screens. LVGL 9, 128 x 128, green on black.
 * Planned software. Not yet built on hardware. Design ideas (not code) from Tangara:
 * one small "screen" per state, wheel moves a selection, centre selects, a back key pops. */
#include "mote_ui.h"
#include "mote_hal.h"
#include "mote_power.h"
#include "mote_study.h"
#include "mote_usbmode.h"
#include "theme.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>

#define ROWS_VISIBLE 6
#define ROW_H 17
#define LIST_MAX 32
#define UI_NAME_MAX 40

static struct {
    mote_screen_t scr, prev_menu;
    int sel;                                  /* selection in the current list */
    mote_ui_status_t st;
    mote_config_t cfg;
    /* lists (playlists or decks) */
    char items[LIST_MAX][UI_NAME_MAX];
    int nitems;
    /* flashcards */
    mote_study_t *study;
    char deck_name[UI_NAME_MAX];
    int card, grade_sel;
    /* focus timer */
    bool focus_run;
    uint32_t focus_end_ms, focus_left_s;
    uint32_t last_redraw_ms;
    lv_obj_t *root;
    mote_screen_t before_overlay;
    int usb_state; bool usb_unsafe;
    int32_t pair_code;
} ui;

static const char *k_names[SCR_COUNT] = {"home", "player", "card_front", "card_back", "settings",
                                         "lowbatt", "focus", "music_list", "deck_list", "usb", "pair"};
const char *mote_ui_name(mote_screen_t s) { return (unsigned)s < SCR_COUNT ? k_names[s] : "?"; }
mote_screen_t mote_ui_current(void) { return ui.scr; }
const mote_config_t *mote_ui_config(void) { return &ui.cfg; }

/* ---------- drawing helpers ---------- */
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
static lv_obj_t *label_n(lv_obj_t *p, const char *t, int len, lv_color_t c, int x, int y, int w) {
    char b[160];
    if (len > (int)sizeof b - 1) len = sizeof b - 1;
    memcpy(b, t, (size_t)len); b[len] = 0;
    return label(p, b, c, x, y, w);
}
static void rect(lv_obj_t *p, int x, int y, int w, int h, lv_color_t c) {
    lv_obj_t *r = lv_obj_create(p);
    lv_obj_set_size(r, w, h); lv_obj_set_pos(r, x, y);
    lv_obj_set_style_bg_color(r, c, 0); lv_obj_set_style_border_width(r, 0, 0);
    lv_obj_set_style_radius(r, 0, 0); lv_obj_set_style_pad_all(r, 0, 0);
    lv_obj_remove_flag(r, LV_OBJ_FLAG_SCROLLABLE);
}
static void status_bar(lv_obj_t *s, const char *title) {
    char b[16];
    lv_color_t bc = ui.st.low_batt ? TH_AMBER : TH_DIM;
    label(s, title, TH_DIM, 2, 1, 0);
    snprintf(b, sizeof b, "%s%u%%", ui.st.charging ? "+" : "", ui.st.battery_pct);
    lv_obj_t *l = label(s, b, bc, 0, 1, 0);
    lv_obj_align(l, LV_ALIGN_TOP_RIGHT, -2, 1);
    rect(s, 2, 16, 124, 1, TH_FAINT);
}
static void bar(lv_obj_t *s, int x, int y, int w, int pct, lv_color_t c) {
    if (pct < 0) pct = 0;
    if (pct > 100) pct = 100;
    rect(s, x, y, w, 4, TH_FAINT);
    if (pct) rect(s, x, y, w * pct / 100 ? w * pct / 100 : 1, 4, c);
}
static void list_rows(lv_obj_t *s, const char *const *rows, int n, int sel) {
    int first = sel >= ROWS_VISIBLE ? sel - ROWS_VISIBLE + 1 : 0;
    for (int i = first; i < n && i < first + ROWS_VISIBLE; i++) {
        int y = 21 + (i - first) * ROW_H;
        if (i == sel) rect(s, 2, y - 1, 124, ROW_H - 1, TH_MAIN);
        lv_obj_t *l = label(s, rows[i], i == sel ? TH_BG : TH_MAIN, 6, y, 116);
        lv_label_set_long_mode(l, LV_LABEL_LONG_DOT);
        lv_obj_set_height(l, 14);
    }
    if (n == 0) label(s, "Nothing on the card", TH_DIM, 6, 40, 116);
}
static void fmt_time(char *b, size_t n, uint32_t s) { snprintf(b, n, "%u:%02u", (unsigned)(s / 60), (unsigned)(s % 60)); }

/* ---------- demo data (used until the platform pushes real data; the simulator shows it) ---------- */
static const char k_demo_deck[] =
    "# demo deck\nH2O\tWater\tchem\nPowerhouse of the cell?\tMitochondria\tbio\n"
    "Speed of light\t3.0 x 10^8 m/s\tphys\n";

static void demo_status(void) {
    memset(&ui.st, 0, sizeof ui.st);
    ui.st.battery_pct = 78; ui.st.playing = true;
    strcpy(ui.st.title, "Weightless"); strcpy(ui.st.artist, "Marconi Union"); strcpy(ui.st.album, "Ambient 1");
    ui.st.pos_s = 112; ui.st.dur_s = 295;
}

/* ---------- list loading ---------- */
static void add_item(const char *name, bool is_dir, void *ctx) {
    const char *ext = ctx;
    size_t n = strlen(name), e = strlen(ext);
    if (is_dir || ui.nitems >= LIST_MAX || n < e || n - e >= UI_NAME_MAX) return;
    if (strcasecmp(name + n - e, ext) != 0) return;
    memcpy(ui.items[ui.nitems], name, n - e); ui.items[ui.nitems][n - e] = 0;  /* name without extension */
    ui.nitems++;
}
static void load_list(const char *dir, const char *ext, const char *demo) {
    ui.nitems = 0;
    if (mote_hal_list_dir(dir, add_item, (void *)ext) < 0 && demo) {
        strcpy(ui.items[0], demo); ui.nitems = 1;     /* no card (simulator): one demo entry */
    }
}

/* ---------- flashcards ---------- */
static void study_save(void) {
    if (!ui.study) return;
    size_t cap = mote_study_save_size(ui.study);
    char *b = malloc(cap);
    if (!b) return;
    int n = mote_study_save(ui.study, b, cap);
    char path[96];
    snprintf(path, sizeof path, "/MOTE/state/%s.srs", ui.deck_name);
    if (n > 0) mote_hal_write_file(path, b, (size_t)n);
    free(b);
}
static bool study_open(const char *deck) {
    enum { DECK_MAX = 128 * 1024, SRS_MAX = 96 * 1024 };
    char path[96];
    mote_study_close(ui.study); ui.study = NULL;
    snprintf(ui.deck_name, sizeof ui.deck_name, "%s", deck);
    char *d = malloc(DECK_MAX), *s = malloc(SRS_MAX);
    if (!d || !s) { free(d); free(s); return false; }
    snprintf(path, sizeof path, "/DECKS/%s.tsv", deck);
    int dl = mote_hal_read_file(path, d, DECK_MAX);
    if (dl < 0) { dl = (int)strlen(k_demo_deck); memcpy(d, k_demo_deck, (size_t)dl); }
    snprintf(path, sizeof path, "/MOTE/state/%s.srs", deck);
    int sl = mote_hal_read_file(path, s, SRS_MAX);
    ui.study = mote_study_open(d, (size_t)dl, s, sl > 0 ? (size_t)sl : 0, mote_hal_today(), 20);
    free(d); free(s);
    ui.card = ui.study ? mote_study_next(ui.study) : -1;
    return ui.study != NULL;
}

/* ---------- screens ---------- */
static const char *const k_home[] = {"Music", "Flashcards", "Focus timer", "Settings"};
static const char *const k_grades[] = {"Again", "Hard", "Good", "Easy"};
static const int k_grade_q[] = {MOTE_GRADE_AGAIN, MOTE_GRADE_HARD, MOTE_GRADE_GOOD, MOTE_GRADE_EASY};
#define N_SETTINGS 7
static const char *const k_src[] = {"Card", "Spotify", "Phone"};

static void settings_rows(char rows[N_SETTINGS][UI_NAME_MAX]) {
    snprintf(rows[0], UI_NAME_MAX, "Brightness  %+d", ui.cfg.bright_offset);
    snprintf(rows[1], UI_NAME_MAX, "Crossfeed   %s", ui.cfg.crossfeed ? "on" : "off");
    snprintf(rows[2], UI_NAME_MAX, "Virtual room %s", ui.cfg.hrtf ? "on" : "off");
    snprintf(rows[3], UI_NAME_MAX, "Source  %s", k_src[ui.cfg.source < 3 ? ui.cfg.source : 0]);
    snprintf(rows[4], UI_NAME_MAX, "Focus  %u min", ui.cfg.focus_min);
    snprintf(rows[5], UI_NAME_MAX, "Brown noise %s", ui.cfg.brown_noise ? "on" : "off");
    snprintf(rows[6], UI_NAME_MAX, "USB drive");
}

static void build(void) {
    lv_obj_t *s = base();
    char b[64], c[16];
    switch (ui.scr) {
    case SCR_HOME:
        status_bar(s, "MOTE");
        list_rows(s, k_home, 4, ui.sel);
        break;
    case SCR_MUSIC_LIST:
    case SCR_DECK_LIST: {
        const char *rows[LIST_MAX];
        for (int i = 0; i < ui.nitems; i++) rows[i] = ui.items[i];
        status_bar(s, ui.scr == SCR_MUSIC_LIST ? "PLAYLISTS" : "DECKS");
        list_rows(s, rows, ui.nitems, ui.sel);
        break;
    }
    case SCR_PLAYER: {
        status_bar(s, ui.st.source == 1 ? "SPOTIFY" : ui.st.source == 2 ? (ui.st.remote_connected ? "PHONE" : "NO PHONE")
                                                       : (ui.st.playing ? "PLAYING" : "PAUSED"));
        lv_obj_t *t = label(s, ui.st.title, TH_MAIN, 4, 24, 120);
        lv_label_set_long_mode(t, LV_LABEL_LONG_SCROLL_CIRCULAR);
        label(s, ui.st.artist, TH_DIM, 4, 42, 120);
        label(s, ui.st.album, TH_DIM, 4, 57, 120);
        bar(s, 4, 84, 120, ui.st.dur_s ? (int)(ui.st.pos_s * 100 / ui.st.dur_s) : 0, TH_MAIN);
        fmt_time(c, sizeof c, ui.st.pos_s); label(s, c, TH_DIM, 4, 92, 0);
        fmt_time(b + 1, sizeof b - 1, ui.st.dur_s > ui.st.pos_s ? ui.st.dur_s - ui.st.pos_s : 0); b[0] = '-';
        lv_obj_align(label(s, b, TH_DIM, 0, 92, 0), LV_ALIGN_TOP_RIGHT, -4, 92);
        snprintf(b, sizeof b, "%s %u%s%s", ui.st.headphones ? "HP" : "Vol", ui.cfg.volume, ui.cfg.crossfeed ? "  XF" : "", ui.cfg.hrtf ? "  ROOM" : "");
        label(s, b, TH_DIM, 4, 112, 0);
        break;
    }
    case SCR_CARD_FRONT:
    case SCR_CARD_BACK: {
        snprintf(b, sizeof b, "%s", ui.deck_name);
        status_bar(s, b);
        const mote_card_t *cd = ui.study ? mote_study_card(ui.study, ui.card) : NULL;
        if (!cd) {
            label(s, "Done for today.", TH_MAIN, 6, 40, 116);
            label(s, "Back: menu", TH_DIM, 6, 60, 116);
            break;
        }
        snprintf(c, sizeof c, "%d left", mote_study_left(ui.study));
        lv_obj_align(label(s, c, TH_DIM, 0, 0, 0), LV_ALIGN_TOP_RIGHT, -40, 1);
        label_n(s, cd->front.s, cd->front.len, TH_MAIN, 4, 22, 120);
        if (ui.scr == SCR_CARD_FRONT) {
            label(s, "Centre: show answer", TH_DIM, 4, 112, 0);
        } else {
            rect(s, 2, 56, 124, 1, TH_FAINT);
            label_n(s, cd->back.s, cd->back.len, TH_MAIN, 4, 60, 120);
            /* one grade at a time: "< Good >", wheel changes it, four dots show where */
            snprintf(b, sizeof b, "<  %s  >", k_grades[ui.grade_sel]);
            rect(s, 24, 98, 80, 16, TH_MAIN);
            lv_obj_t *g = label(s, b, TH_BG, 24, 99, 80);
            lv_obj_set_style_text_align(g, LV_TEXT_ALIGN_CENTER, 0);
            for (int i = 0; i < 4; i++) rect(s, 52 + i * 7, 119, 4, 4, i == ui.grade_sel ? TH_MAIN : TH_FAINT);
        }
        break;
    }
    case SCR_SETTINGS: {
        char rows[N_SETTINGS][UI_NAME_MAX];
        const char *rp[N_SETTINGS];
        settings_rows(rows);
        for (int i = 0; i < N_SETTINGS; i++) rp[i] = rows[i];
        status_bar(s, "SETTINGS");
        list_rows(s, rp, N_SETTINGS, ui.sel);
        break;
    }
    case SCR_FOCUS: {
        status_bar(s, "FOCUS");
        uint32_t left = ui.focus_run ? ui.focus_left_s : (uint32_t)ui.cfg.focus_min * 60;
        fmt_time(b, sizeof b, left);
        lv_obj_t *t = label(s, b, TH_MAIN, 0, 40, 0);
        lv_obj_set_style_text_font(t, &lv_font_montserrat_12, 0);
        lv_obj_align(t, LV_ALIGN_TOP_MID, 0, 40);
        lv_obj_set_style_transform_pivot_x(t, lv_pct(50), 0);
        lv_obj_set_style_transform_pivot_y(t, lv_pct(50), 0);
        lv_obj_set_style_transform_scale(t, 512, 0);  /* 2x, about the centre */
        bar(s, 4, 84, 120, (int)(100 - left * 100 / ((uint32_t)ui.cfg.focus_min * 60)), TH_MAIN);
        label(s, ui.focus_run ? "Centre: pause" : "Centre: start", TH_DIM, 4, 96, 0);
        label(s, ui.cfg.brown_noise ? "Brown noise on" : "Brown noise off", TH_DIM, 4, 112, 0);
        break;
    }
    case SCR_USB: {
        status_bar(s, "USB DRIVE");
        const char *l1 = "", *l2 = "", *l3 = "";
        lv_color_t c1 = TH_MAIN;
        switch (ui.usb_state) {
        case MOTE_USB_CONFIRM: l1 = "Use the card as a"; l2 = "USB drive on the PC?"; l3 = "Centre=yes Back=no"; break;
        case MOTE_USB_NO_CABLE: l1 = "Connect the USB-C"; l2 = "cable to the PC."; l3 = "Back: cancel"; break;
        case MOTE_USB_STARTING: l1 = "Starting..."; break;
        case MOTE_USB_ACTIVE: l1 = "PC has the card."; l2 = "Music is off."; l3 = "Eject on the PC."; break;
        case MOTE_USB_FORCE_ASK: c1 = TH_AMBER; l1 = "Eject on the PC first."; l2 = "Files can be lost."; l3 = "Centre: exit anyway"; break;
        case MOTE_USB_EJECTED: l1 = "Safe to unplug."; l2 = ""; l3 = "Centre: back to music"; break;
        case MOTE_USB_FAILED: c1 = TH_AMBER; l1 = "No card or USB error."; l3 = "Restarting..."; break;
        default: l1 = "Restarting..."; break;
        }
        label(s, l1, c1, 4, 24, 120);
        label(s, l2, TH_MAIN, 4, 58, 120);
        label(s, l3, TH_DIM, 4, 104, 120);
        break;
    }
    case SCR_PAIR:
        status_bar(s, "PAIR PHONE");
        label(s, "Same code on the phone?", TH_MAIN, 4, 24, 120);
        snprintf(b, sizeof b, "%06ld", (long)ui.pair_code);
        {
            lv_obj_t *t = label(s, b, TH_MAIN, 0, 0, 0);
            lv_obj_align(t, LV_ALIGN_TOP_MID, 0, 58);
            lv_obj_set_style_transform_pivot_x(t, lv_pct(50), 0);
            lv_obj_set_style_transform_pivot_y(t, lv_pct(50), 0);
            lv_obj_set_style_transform_scale(t, 448, 0);
        }
        label(s, "Centre=yes Back=no", TH_DIM, 4, 108, 0);
        break;
    case SCR_LOWBATT:
        lv_obj_align(label(s, "LOW BATTERY", TH_AMBER, 0, 0, 0), LV_ALIGN_TOP_MID, 0, 40);
        snprintf(b, sizeof b, "%u%%", ui.st.battery_pct);
        lv_obj_align(label(s, b, TH_AMBER, 0, 0, 0), LV_ALIGN_TOP_MID, 0, 60);
        lv_obj_align(label(s, "Connect USB-C", TH_AMBER, 0, 0, 0), LV_ALIGN_TOP_MID, 0, 78);
        break;
    default:
        break;
    }
    lv_screen_load(s);
    if (ui.root) lv_obj_delete(ui.root);
    ui.root = s;
}

/* ---------- navigation ---------- */
static void go(mote_screen_t s, int sel) {
    ui.scr = s; ui.sel = sel;
    mote_app_t app = MOTE_APP_MENU;
    if (s == SCR_PLAYER || s == SCR_MUSIC_LIST) app = MOTE_APP_MUSIC;
    else if (s == SCR_CARD_FRONT || s == SCR_CARD_BACK || s == SCR_DECK_LIST) app = MOTE_APP_FLASHCARDS;
    else if (s == SCR_FOCUS) app = MOTE_APP_FOCUS;
    else if (s == SCR_SETTINGS) app = MOTE_APP_SETTINGS;
    mote_hal_action(MOTE_ACT_APP, app, NULL);
    build();
}

static void config_changed(void) { mote_hal_action(MOTE_ACT_CONFIG, 0, NULL); }

static int wheel_dir(int key) { return key == MOTE_WHEEL_CW ? 1 : key == MOTE_WHEEL_CCW ? -1 : 0; }
static int clampi(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }

bool mote_ui_handle_key(int key) {
    if (key == MOTE_KEY_NONE) return false;
    mote_hal_action(MOTE_ACT_ACTIVITY, key, NULL);
    int w = wheel_dir(key);
    if (ui.scr == SCR_USB || ui.scr == SCR_PAIR) {           /* overlays take all keys */
        bool centre = key == MOTE_KEY_CENTRE, back = key == MOTE_KEY_SIDE1;
        if (!centre && !back) return true;
        if (ui.scr == SCR_USB) mote_hal_action(MOTE_ACT_USB_KEY, back, NULL);
        else { mote_hal_action(MOTE_ACT_PAIR_ANSWER, centre, NULL); mote_ui_show_pair(-1); }
        return true;
    }
    /* global media keys */
    if (key == MOTE_KEY_SIDE2) { mote_hal_action(MOTE_ACT_PLAY_PAUSE, 0, NULL); ui.st.playing = !ui.st.playing; build(); return true; }
    if (key == MOTE_KEY_SIDE3) { mote_hal_action(MOTE_ACT_NEXT, 0, NULL); return true; }
    if (key == MOTE_KEY_SIDE1) {               /* back */
        if (ui.scr == SCR_HOME) go(SCR_PLAYER, 0);
        else if (ui.scr == SCR_CARD_FRONT || ui.scr == SCR_CARD_BACK) { study_save(); go(SCR_DECK_LIST, 0); }
        else go(SCR_HOME, 0);
        return true;
    }
    switch (ui.scr) {
    case SCR_HOME:
        if (w) { ui.sel = clampi(ui.sel + w, 0, 3); build(); }
        else if (key == MOTE_KEY_CENTRE) {
            if (ui.sel == 0) { load_list("/PLAYLISTS", ".m3u8", "bus"); go(SCR_MUSIC_LIST, 0); }
            else if (ui.sel == 1) { load_list("/DECKS", ".tsv", "demo"); go(SCR_DECK_LIST, 0); }
            else if (ui.sel == 2) go(SCR_FOCUS, 0);
            else go(SCR_SETTINGS, 0);
        }
        break;
    case SCR_MUSIC_LIST:
        if (w) { ui.sel = clampi(ui.sel + w, 0, ui.nitems ? ui.nitems - 1 : 0); build(); }
        else if (key == MOTE_KEY_CENTRE && ui.nitems) {
            char path[96];
            snprintf(path, sizeof path, "/PLAYLISTS/%s.m3u8", ui.items[ui.sel]);
            mote_hal_action(MOTE_ACT_PLAY_PLAYLIST, 0, path);
            go(SCR_PLAYER, 0);
        }
        break;
    case SCR_DECK_LIST:
        if (w) { ui.sel = clampi(ui.sel + w, 0, ui.nitems ? ui.nitems - 1 : 0); build(); }
        else if (key == MOTE_KEY_CENTRE && ui.nitems) { study_open(ui.items[ui.sel]); go(SCR_CARD_FRONT, 0); }
        break;
    case SCR_PLAYER:
        if (w) { ui.cfg.volume = (uint8_t)clampi(ui.cfg.volume + w, 0, 30); mote_hal_action(MOTE_ACT_VOLUME, ui.cfg.volume, NULL); build(); }
        else if (key == MOTE_KEY_CENTRE) { mote_hal_action(MOTE_ACT_PLAY_PAUSE, 0, NULL); ui.st.playing = !ui.st.playing; build(); }
        break;
    case SCR_CARD_FRONT:
        if (key == MOTE_KEY_CENTRE && ui.card >= 0) { ui.grade_sel = 2; go(SCR_CARD_BACK, 0); }
        break;
    case SCR_CARD_BACK:
        if (w) { ui.grade_sel = clampi(ui.grade_sel + w, 0, 3); build(); }
        else if (key == MOTE_KEY_CENTRE && ui.study) {
            mote_study_grade(ui.study, ui.card, k_grade_q[ui.grade_sel]);
            mote_hal_action(MOTE_ACT_HAPTIC, ui.grade_sel == 0 ? 47 : 1, NULL);
            study_save();
            ui.card = mote_study_next(ui.study);
            go(SCR_CARD_FRONT, 0);
        }
        break;
    case SCR_SETTINGS:
        if (w) { ui.sel = clampi(ui.sel + w, 0, N_SETTINGS - 1); build(); break; }
        if (key != MOTE_KEY_CENTRE) break;
        switch (ui.sel) {   /* centre steps or toggles the value */
        case 0: ui.cfg.bright_offset = (int8_t)(ui.cfg.bright_offset >= 3 ? -3 : ui.cfg.bright_offset + 1); break;
        case 1: ui.cfg.crossfeed ^= 1; break;
        case 2: ui.cfg.hrtf ^= 1; break;
        case 3: ui.cfg.source = (uint8_t)((ui.cfg.source + 1) % 3); break;
        case 4: ui.cfg.focus_min = (uint8_t)(ui.cfg.focus_min >= 60 ? 5 : ui.cfg.focus_min + 5); break;
        case 5: ui.cfg.brown_noise ^= 1; break;
        case 6: mote_hal_action(MOTE_ACT_USB_DRIVE, 0, NULL); return true;   /* app shows the USB screen */
        }
        config_changed(); build();
        break;
    case SCR_FOCUS:
        if (w && !ui.focus_run) { ui.cfg.focus_min = (uint8_t)clampi(ui.cfg.focus_min + 5 * w, 5, 90); config_changed(); build(); }
        else if (key == MOTE_KEY_CENTRE) {
            if (!ui.focus_run) {
                ui.focus_run = true;
                uint32_t left = ui.focus_left_s ? ui.focus_left_s : (uint32_t)ui.cfg.focus_min * 60;
                ui.focus_end_ms = mote_hal_ms() + left * 1000;
                ui.focus_left_s = left;
                if (ui.cfg.brown_noise) mote_hal_action(MOTE_ACT_BROWN_NOISE, 1, NULL);
            } else {
                ui.focus_run = false;
                mote_hal_action(MOTE_ACT_BROWN_NOISE, 0, NULL);
            }
            build();
        }
        break;
    default:
        go(SCR_HOME, 0);
        break;
    }
    return true;
}

/* ---------- public ---------- */
void mote_ui_init(void) {
    memset(&ui, 0, sizeof ui);
    mote_config_defaults(&ui.cfg);
    demo_status();
    ui.card = -1;
    ui.scr = SCR_HOME;
    build();
}

void mote_ui_set_status(const mote_ui_status_t *st) {
    bool was_low = ui.st.low_batt;
    ui.st = *st;
    if (st->low_batt && !was_low) { go(SCR_LOWBATT, 0); return; }
    if (ui.scr == SCR_PLAYER || ui.scr == SCR_HOME) build();
}

void mote_ui_set_config(const mote_config_t *c) { ui.cfg = *c; build(); }

static void overlay(mote_screen_t s) {
    if (ui.scr != SCR_USB && ui.scr != SCR_PAIR) ui.before_overlay = ui.scr;
    ui.scr = s;
    build();
}
static void overlay_leave(void) {
    if (ui.scr == SCR_USB || ui.scr == SCR_PAIR) { ui.scr = ui.before_overlay; build(); }
}

void mote_ui_show_usb(int state, bool unsafe) {
    ui.usb_state = state; ui.usb_unsafe = unsafe;
    if (state == MOTE_USB_OFF) overlay_leave(); else overlay(SCR_USB);
}

void mote_ui_show_pair(int32_t code) {
    if (code < 0) { overlay_leave(); return; }
    ui.pair_code = code;
    overlay(SCR_PAIR);
}

/* Simulator and tests: show a screen with the current (demo) data. */
void mote_ui_show(mote_screen_t s) {
    if (s == SCR_CARD_FRONT || s == SCR_CARD_BACK) {
        if (!ui.study) study_open("demo");
        ui.grade_sel = 2;
    }
    if (s == SCR_MUSIC_LIST) load_list("/PLAYLISTS", ".m3u8", "bus");
    if (s == SCR_DECK_LIST) load_list("/DECKS", ".tsv", "demo");
    if (s == SCR_USB) ui.usb_state = MOTE_USB_ACTIVE;       /* demo */
    if (s == SCR_PAIR) ui.pair_code = 482193;                /* demo */
    ui.scr = s; ui.sel = 0;
    build();
}

void mote_ui_tick(void) {
    mote_key_t k;
    int guard = 16;
    while (guard-- && (k = mote_hal_poll_key()) != MOTE_KEY_NONE) mote_ui_handle_key(k);
    uint32_t now = mote_hal_ms();
    if (ui.focus_run && now - ui.last_redraw_ms >= 1000) {   /* counts on every screen */
        int32_t left = (int32_t)(ui.focus_end_ms - now);
        ui.focus_left_s = left > 0 ? (uint32_t)(left + 999) / 1000 : 0;
        if (left <= 0) {
            ui.focus_run = false; ui.focus_left_s = 0;
            mote_hal_action(MOTE_ACT_BROWN_NOISE, 0, NULL);
            mote_hal_action(MOTE_ACT_HAPTIC, 14, NULL);  /* "done" buzz */
        }
        ui.last_redraw_ms = now;
        if (ui.scr == SCR_FOCUS) build();
    }
    lv_timer_handler();
}
