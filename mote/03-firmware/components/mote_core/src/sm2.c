#include "mote_sm2.h"

uint32_t mote_fnv1a(const char *s, int len) {
    uint32_t h = 2166136261u;
    for (int i = 0; len < 0 ? s[i] != 0 : i < len; i++) { h ^= (uint8_t)s[i]; h *= 16777619u; }
    return h;
}

void mote_sm2_init(mote_sm2_card_t *c, uint32_t id, int32_t today) {
    c->id = id; c->ef_milli = 2500; c->reps = 0; c->interval = 0; c->due_day = today;
}

void mote_sm2_review(mote_sm2_card_t *c, int q, int32_t today) {
    if (q < 0) q = 0;
    if (q > 5) q = 5;
    /* EF' = EF + (0.1 - (5-q) * (0.08 + (5-q) * 0.02)), in milli units */
    int d = 5 - q;
    int ef = (int)c->ef_milli + (100 - d * (80 + d * 20));
    if (ef < 1300) ef = 1300;
    c->ef_milli = (uint16_t)ef;
    if (q < 3) {
        c->reps = 0;
        c->interval = 1;
    } else {
        c->reps++;
        if (c->reps == 1) c->interval = 1;
        else if (c->reps == 2) c->interval = 6;
        else {
            uint32_t n = ((uint32_t)c->interval * c->ef_milli + 500) / 1000; /* round */
            if (n > 3650) n = 3650; /* cap at 10 years */
            c->interval = (uint16_t)n;
        }
    }
    c->due_day = today + c->interval;
}
