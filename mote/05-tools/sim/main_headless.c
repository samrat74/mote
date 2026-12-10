/* Headless simulator: renders every screen with LVGL software draw, writes PPM files.
 * Same mote_ui code as firmware. No SDL needed. Build with SDL: see CMakeLists (MOTE_SDL=ON). */
#include "lvgl.h"
#include "ui/mote_ui.h"
#include "mote_hal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint16_t fb[MOTE_W * MOTE_H];
static uint32_t tick_ms;
static uint32_t tick_cb(void) { return tick_ms; }

void mote_hal_flush(int x1, int y1, int x2, int y2, const uint16_t *px) {
    for (int y = y1; y <= y2; y++)
        memcpy(&fb[y * MOTE_W + x1], px + (y - y1) * (x2 - x1 + 1), (x2 - x1 + 1) * 2);
}
mote_key_t mote_hal_poll_key(void) { return MOTE_KEY_NONE; }
uint32_t mote_hal_ms(void) { return tick_ms; }
int mote_hal_read_file(const char *p, void *b, size_t m) { (void)p; (void)b; (void)m; return -1; }

static void flush_cb(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
    mote_hal_flush(a->x1, a->y1, a->x2, a->y2, (const uint16_t *)px);
    lv_display_flush_ready(d);
}

static void save(const char *dir, const char *name) {
    char path[512]; snprintf(path, sizeof path, "%s/%s.ppm", dir, name);
    FILE *f = fopen(path, "wb"); if (!f) { perror(path); exit(1); }
    fprintf(f, "P6\n%d %d\n255\n", MOTE_W, MOTE_H);
    for (int i = 0; i < MOTE_W * MOTE_H; i++) {   /* RGB565 -> RGB888 */
        uint16_t c = fb[i];
        uint8_t r = (c >> 11) & 31, g = (c >> 5) & 63, b = c & 31;
        fputc(r << 3 | r >> 2, f); fputc(g << 2 | g >> 4, f); fputc(b << 3 | b >> 2, f);
    }
    fclose(f);
}

int main(int argc, char **argv) {
    const char *dir = argc > 1 ? argv[1] : ".";
    lv_init();
    lv_tick_set_cb(tick_cb);
    lv_display_t *d = lv_display_create(MOTE_W, MOTE_H);
    static uint16_t buf[MOTE_W * MOTE_H];
    lv_display_set_buffers(d, buf, NULL, sizeof buf, LV_DISPLAY_RENDER_MODE_FULL);
    lv_display_set_color_format(d, LV_COLOR_FORMAT_RGB565);
    lv_display_set_flush_cb(d, flush_cb);
    mote_ui_init();
    for (int s = 0; s < SCR_COUNT; s++) {
        mote_ui_show((mote_screen_t)s);
        for (int i = 0; i < 3; i++) { tick_ms += 50; lv_timer_handler(); }
        save(dir, mote_ui_name((mote_screen_t)s));
    }
    return 0;
}
