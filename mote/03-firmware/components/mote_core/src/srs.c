#include "mote_srs.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SRS_HDR "MOTESRS 1"

int mote_srs_parse(const char *buf, size_t len, mote_sm2_card_t *out, int n) {
    size_t hl = strlen(SRS_HDR);
    if (!buf || len < hl || memcmp(buf, SRS_HDR, hl) != 0) return -1;
    int k = 0;
    size_t i = hl;
    char line[64];
    while (i < len && k < n) {
        size_t s = i;
        while (i < len && buf[i] != '\n') i++;
        size_t l = i - s;
        if (i < len) i++;
        if (l == 0 || l >= sizeof line) continue;
        memcpy(line, buf + s, l); line[l] = 0;
        unsigned id, ef, reps, iv; long due;
        if (sscanf(line, "%8x %u %u %u %ld", &id, &ef, &reps, &iv, &due) != 5) continue;
        if (ef < 1300 || ef > 9999 || reps > 65535 || iv > 65535) continue;
        out[k].id = id; out[k].ef_milli = (uint16_t)ef; out[k].reps = (uint16_t)reps;
        out[k].interval = (uint16_t)iv; out[k].due_day = (int32_t)due;
        k++;
    }
    return k;
}

int mote_srs_write(const mote_sm2_card_t *c, int n, char *buf, size_t cap) {
    int w = snprintf(buf, cap, SRS_HDR "\n");
    if (w < 0 || (size_t)w >= cap) return -1;
    size_t used = (size_t)w;
    for (int i = 0; i < n; i++) {
        w = snprintf(buf + used, cap - used, "%08x %u %u %u %ld\n", (unsigned)c[i].id, c[i].ef_milli,
                     c[i].reps, c[i].interval, (long)c[i].due_day);
        if (w < 0 || (size_t)w >= cap - used) return -1;
        used += (size_t)w;
    }
    return (int)used;
}

int mote_srs_find(const mote_sm2_card_t *c, int n, uint32_t id) {
    for (int i = 0; i < n; i++) if (c[i].id == id) return i;
    return -1;
}
