#include "mtest.h"
#include "mote_charge.h"
static int at(int cc_mv) { return cc_mv * MOTE_CC_K_NUM / MOTE_CC_K_DEN; }   /* CC volts -> CC_SENSE */
int main(void) {
    /* spec vRd bands (mid and edges) */
    CHECK_EQ(mote_cc_classify(at(0), MOTE_CC_NONE), MOTE_CC_NONE);
    CHECK_EQ(mote_cc_classify(at(420), MOTE_CC_NONE), MOTE_CC_DEFAULT);   /* 56k legacy A-to-C cable */
    CHECK_EQ(mote_cc_classify(at(610), MOTE_CC_NONE), MOTE_CC_DEFAULT);
    CHECK_EQ(mote_cc_classify(at(700), MOTE_CC_NONE), MOTE_CC_1A5);
    CHECK_EQ(mote_cc_classify(at(1160), MOTE_CC_NONE), MOTE_CC_1A5);
    CHECK_EQ(mote_cc_classify(at(1310), MOTE_CC_NONE), MOTE_CC_3A0);
    CHECK_EQ(mote_cc_classify(at(2040), MOTE_CC_NONE), MOTE_CC_3A0);
    /* hysteresis at the 0.66 V boundary */
    CHECK_EQ(mote_cc_classify(at(660) + 5, MOTE_CC_DEFAULT), MOTE_CC_DEFAULT);
    CHECK_EQ(mote_cc_classify(at(660) - 5, MOTE_CC_1A5), MOTE_CC_1A5);
    CHECK_EQ(mote_cc_classify(at(660) + 20, MOTE_CC_DEFAULT), MOTE_CC_1A5);
    /* register codes (DS SLUSF69A) */
    CHECK_EQ(mote_bq_ichg_code(550), 0x52); CHECK_EQ(mote_bq_ichg_code(1000), 0x7F);
    CHECK_EQ(mote_bq_ichg_code(5000), 0x7F); CHECK_EQ(mote_bq_ichg_code(20), 15);
    CHECK_EQ(mote_bq_ilim_bits(500), 5); CHECK_EQ(mote_bq_ilim_bits(1050), 7);
    CHECK_EQ(mote_bq_ilim_bits(1000), 6); CHECK_EQ(mote_bq_ilim_bits(10), 0);
    /* policy */
    mote_chg_state_t s = {0};
    mote_chg_set_t r = mote_chg_pick(&s, at(420), 250, 1000);
    CHECK(!r.fast); CHECK_EQ(r.ichg_ma, 550); CHECK_EQ(r.ilim_ma, 500);
    r = mote_chg_pick(&s, at(900), 250, 1000);
    CHECK(r.fast); CHECK_EQ(r.ichg_ma, 1000); CHECK_EQ(r.ilim_ma, 1050);
    r = mote_chg_pick(&s, at(900), 250, 5000); CHECK_EQ(r.ichg_ma, 1000);       /* clamp */
    r = mote_chg_pick(&s, at(900), 250, 700); CHECK_EQ(r.ichg_ma, 700);
    r = mote_chg_pick(&s, at(900), 400, 1000); CHECK(!r.fast);                 /* hot */
    r = mote_chg_pick(&s, at(900), 380, 1000); CHECK(!r.fast);                 /* still hot (hysteresis) */
    r = mote_chg_pick(&s, at(900), 360, 1000); CHECK(r.fast);
    r = mote_chg_pick(&s, at(900), 90, 1000); CHECK(!r.fast);                  /* cold */
    r = mote_chg_pick(&s, at(900), MOTE_TEMP_UNKNOWN, 1000); CHECK(!r.fast);   /* no sensor */
    r = mote_chg_pick(&s, at(900), 250, 1000); CHECK(r.fast);
    r = mote_chg_pick(&s, at(1500), 250, 1000); CHECK(r.fast);                 /* 3 A source */
    r = mote_chg_pick(&s, at(0), 250, 1000); CHECK(!r.fast);                   /* cable out */
    DONE();
}
