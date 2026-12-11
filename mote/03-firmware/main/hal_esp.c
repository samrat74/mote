/* mote_hal.h on the ESP32-S3: SSD1351, keys/wheel, FAT on microSD, actions -> player/power. */
#include "mote_hal.h"
#include "app.h"
#include "drv_input.h"
#include "drv_sd.h"
#include "drv_ssd1351.h"
#include "esp_timer.h"
#include "mote_player.h"
#include <dirent.h>
#include <stdio.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <string.h>

static void full(char *out, size_t n, const char *p) { snprintf(out, n, "%s%s", SD_MOUNT, p); }

void mote_hal_flush(int x1, int y1, int x2, int y2, const uint16_t *px) { ssd1351_draw(x1, y1, x2, y2, px); }
mote_key_t mote_hal_poll_key(void) { return input_get(); }
uint32_t mote_hal_ms(void) { return (uint32_t)(esp_timer_get_time() / 1000); }

int mote_hal_read_file(const char *path, void *buf, size_t max) {
    if (!sd_ensure()) return -1;
    char p[300]; full(p, sizeof p, path);
    FILE *f = fopen(p, "rb");
    if (!f) return -1;
    size_t n = fread(buf, 1, max, f);
    fclose(f);
    return (int)n;
}

static void mkdirs(const char *p) {       /* make parent folders of a file path */
    char t[300]; strncpy(t, p, sizeof t - 1); t[sizeof t - 1] = 0;
    for (char *s = t + strlen(SD_MOUNT) + 1; *s; s++)
        if (*s == '/') { *s = 0; mkdir(t, 0775); *s = '/'; }
}

int mote_hal_write_file(const char *path, const void *buf, size_t len) {
    if (!sd_ensure()) return -1;
    char p[300], tmp[310];
    full(p, sizeof p, path);
    snprintf(tmp, sizeof tmp, "%s.tmp", p);
    mkdirs(p);
    FILE *f = fopen(tmp, "wb");             /* write new file, then rename: no half-written state */
    if (!f) return -1;
    bool ok = fwrite(buf, 1, len, f) == len;
    ok &= fclose(f) == 0;
    if (!ok) { remove(tmp); return -1; }
    remove(p);
    return rename(tmp, p) == 0 ? 0 : -1;
}

int mote_hal_list_dir(const char *dir, void (*cb)(const char *, bool, void *), void *ctx) {
    if (!sd_ensure()) return -1;
    char p[300]; full(p, sizeof p, dir);
    DIR *d = opendir(p);
    if (!d) return -1;
    int n = 0;
    struct dirent *e;
    while ((e = readdir(d))) { cb(e->d_name, e->d_type == DT_DIR, ctx); n++; }
    closedir(d);
    return n;
}

/* Day number for SM-2. Library mode has no network time. The RTC keeps time through light and
 * deep sleep; after a full power loss the clock restarts from the last saved time in
 * /MOTE/clock (app.c). The BLE phone remote will set the time (docs/ble-remote.md). */
int32_t mote_hal_today(void) {
    struct timeval tv; gettimeofday(&tv, NULL);
    return (int32_t)(tv.tv_sec / 86400);
}

void mote_hal_action(mote_action_t a, int32_t arg, const char *s) { app_action(a, arg, s); }
