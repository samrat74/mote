#include "mote_deck.h"
#include <string.h>

int mote_deck_parse(const char *buf, size_t len, mote_card_cb cb, void *ctx) {
    if (!buf) return -1;
    size_t i = 0;
    int n = 0, line = 0;
    if (len >= 3 && (unsigned char)buf[0] == 0xEF && (unsigned char)buf[1] == 0xBB && (unsigned char)buf[2] == 0xBF) i = 3;
    while (i < len) {
        size_t start = i;
        while (i < len && buf[i] != '\n') i++;
        size_t end = i;
        if (i < len) i++; /* skip \n */
        line++;
        if (end > start && buf[end - 1] == '\r') end--;
        if (end == start || buf[start] == '#') continue;
        mote_card_t c = {{0}, {0}, {0}, line};
        mote_str_t *f[3] = {&c.front, &c.back, &c.tags};
        size_t p = start;
        for (int k = 0; k < 3 && p <= end; k++) {
            size_t q = p;
            while (q < end && buf[q] != '\t') q++;
            f[k]->s = buf + p; f[k]->len = (int)(q - p);
            p = q + 1;
            if (q == end) break;
        }
        if (c.front.len == 0 || c.back.s == NULL) continue; /* no TAB or no front: not a card */
        n++;
        if (cb && cb(&c, ctx)) break;
    }
    return n;
}
