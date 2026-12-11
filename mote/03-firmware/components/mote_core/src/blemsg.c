#include "mote_blemsg.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void copy_utf8(char *dst, size_t cap, const uint8_t *s, size_t n) {
    if (n > cap - 1) {
        n = cap - 1;
        while (n > 0 && (s[n] & 0xC0) == 0x80) n--;   /* do not cut inside a UTF-8 character */
    }
    memcpy(dst, s, n);
    dst[n] = 0;
}

static uint32_t num(const uint8_t *s, size_t n) {
    uint32_t v = 0;
    for (size_t i = 0; i < n && s[i] >= '0' && s[i] <= '9'; i++) v = v * 10 + (s[i] - '0');
    return v;
}

int mote_ble_np_parse(const uint8_t *b, size_t n, mote_ble_np_t *o) {
    if (!b || !o || n > MOTE_BLE_NP_MAX) return -1;
    memset(o, 0, sizeof *o);
    size_t start = 0;
    int field = 0;
    for (size_t i = 0; i <= n; i++) {
        if (i < n && b[i] != MOTE_BLE_SEP) continue;
        const uint8_t *s = b + start;
        size_t l = i - start;
        switch (field) {
        case 0: copy_utf8(o->title, sizeof o->title, s, l); break;
        case 1: copy_utf8(o->artist, sizeof o->artist, s, l); break;
        case 2: copy_utf8(o->album, sizeof o->album, s, l); break;
        case 3: o->dur_s = num(s, l); break;
        case 4: o->pos_s = num(s, l); break;
        case 5: o->playing = l > 0 && s[0] == '1'; break;
        default: break;   /* newer phone app: extra fields are ignored */
        }
        field++;
        start = i + 1;
    }
    return 0;
}

int mote_ble_np_build(const mote_ble_np_t *np, uint8_t *b, size_t cap) {
    int n = snprintf((char *)b, cap, "%s\x1f%s\x1f%s\x1f%u\x1f%u\x1f%d", np->title, np->artist, np->album,
                     (unsigned)np->dur_s, (unsigned)np->pos_s, np->playing ? 1 : 0);
    if (n < 0 || (size_t)n >= cap || n > MOTE_BLE_NP_MAX) return -1;
    return n;
}

int mote_ble_clock_parse(const uint8_t *b, size_t n, int64_t *t, int16_t *tz) {
    if (!b || n < 10) return -1;
    uint64_t v = 0;
    for (int i = 7; i >= 0; i--) v = v << 8 | b[i];
    *t = (int64_t)v;
    *tz = (int16_t)(b[8] | b[9] << 8);
    if (*t < 1700000000LL || *t > 4102444800LL) return -1;   /* 2023 .. 2100: else reject */
    if (*tz < -14 * 60 || *tz > 14 * 60) return -1;
    return 0;
}
