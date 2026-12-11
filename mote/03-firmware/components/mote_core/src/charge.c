#include "mote_charge.h"
#include <stdlib.h>

static int sense(int cc_mv) { return cc_mv * MOTE_CC_K_NUM / MOTE_CC_K_DEN; }

mote_cc_t mote_cc_classify(int mv, mote_cc_t prev) {
    const int thr[3] = {sense(200), sense(660), sense(1230)};
    for (int i = 0; i < 3; i++)        /* near a boundary next to the last level: keep it */
        if (abs(mv - thr[i]) < MOTE_CC_HYST_MV && ((int)prev == i || (int)prev == i + 1)) return prev;
    int lvl = 0;
    while (lvl < 3 && mv >= thr[lvl]) lvl++;
    return (mote_cc_t)lvl;
}

mote_chg_set_t mote_chg_pick(mote_chg_state_t *s, int mv, int32_t t, int fast_ma) {
    s->cc = mote_cc_classify(mv, s->cc);
    if (t == MOTE_TEMP_UNKNOWN) s->hot = true;              /* no temperature: no fast charge */
    else if (t >= MOTE_CHG_T_HIGH_C10) s->hot = true;
    else if (t < MOTE_CHG_T_BACK_C10) s->hot = false;
    bool cold = t != MOTE_TEMP_UNKNOWN && t < MOTE_CHG_T_LOW_C10;
    if (fast_ma > MOTE_CHG_FAST_MAX_MA) fast_ma = MOTE_CHG_FAST_MAX_MA;
    if (fast_ma < MOTE_CHG_NORMAL_MA) fast_ma = MOTE_CHG_NORMAL_MA;
    mote_chg_set_t r = {MOTE_CHG_NORMAL_MA, MOTE_CHG_NORMAL_ILIM, false};
    if (s->cc >= MOTE_CC_1A5 && !s->hot && !cold) {
        r.ichg_ma = (uint16_t)fast_ma; r.ilim_ma = MOTE_CHG_FAST_ILIM; r.fast = true;
    }
    return r;
}

uint8_t mote_bq_ichg_code(int ma) {
    if (ma < 5) ma = 5;
    if (ma > MOTE_CHG_FAST_MAX_MA) ma = MOTE_CHG_FAST_MAX_MA;
    return (uint8_t)(ma <= 35 ? ma - 5 : 31 + (ma - 40) / 10);
}

uint8_t mote_bq_ilim_bits(int ma) {
    static const int step[8] = {50, 100, 200, 300, 400, 500, 665, 1050};
    uint8_t b = 0;
    for (uint8_t i = 0; i < 8; i++) if (step[i] <= ma) b = i;
    return b;
}
