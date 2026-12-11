#include "mote_config.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void mote_config_defaults(mote_config_t *c) {
    memset(c, 0, sizeof *c);
    c->crossfeed = 1; c->volume = 12; c->focus_min = 25;
}

static int clampi(long v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : (int)v; }

void mote_config_parse(const char *b, size_t len, mote_config_t *c) {
    size_t i = 0;
    while (i < len) {
        while (i < len && b[i] != '"') i++;
        if (i >= len) break;
        size_t ks = ++i;
        while (i < len && b[i] != '"') i++;
        if (i >= len) break;
        size_t kl = i - ks;
        char key[24];
        if (kl >= sizeof key) { i++; continue; }
        memcpy(key, b + ks, kl); key[kl] = 0;
        i++;
        while (i < len && (b[i] == ' ' || b[i] == ':' || b[i] == '\t')) i++;
        char num[16]; size_t nl = 0;
        while (i < len && nl < sizeof num - 1 && (b[i] == '-' || (b[i] >= '0' && b[i] <= '9'))) num[nl++] = b[i++];
        num[nl] = 0;
        if (nl == 0) continue;
        long v = strtol(num, NULL, 10);
        if (!strcmp(key, "bright_offset")) c->bright_offset = (int8_t)clampi(v, -3, 3);
        else if (!strcmp(key, "crossfeed")) c->crossfeed = v != 0;
        else if (!strcmp(key, "hrtf")) c->hrtf = v != 0;
        else if (!strcmp(key, "brown_noise")) c->brown_noise = v != 0;
        else if (!strcmp(key, "source")) c->source = (uint8_t)clampi(v, 0, 2);
        else if (!strcmp(key, "volume")) c->volume = (uint8_t)clampi(v, 0, 30);
        else if (!strcmp(key, "focus_min")) c->focus_min = (uint8_t)clampi(v, 5, 90);
    }
}

int mote_config_write(const mote_config_t *c, char *buf, size_t cap) {
    int n = snprintf(buf, cap,
        "{\"version\":1,\"bright_offset\":%d,\"crossfeed\":%u,\"hrtf\":%u,\"volume\":%u,"
        "\"focus_min\":%u,\"brown_noise\":%u,\"source\":%u}\n",
        c->bright_offset, c->crossfeed, c->hrtf, c->volume, c->focus_min, c->brown_noise, c->source);
    return (n < 0 || (size_t)n >= cap) ? -1 : n;
}
