#include "mtest.h"
#include "mote_sm2.h"
int main(void) {
    mote_sm2_card_t c;
    mote_sm2_init(&c, 1, 100);
    CHECK(mote_sm2_is_due(&c, 100));
    mote_sm2_review(&c, 4, 100);           /* Good: EF stays 2.5 */
    CHECK_EQ(c.ef_milli, 2500); CHECK_EQ(c.interval, 1); CHECK_EQ(c.due_day, 101);
    mote_sm2_review(&c, 4, 101);
    CHECK_EQ(c.interval, 6); CHECK_EQ(c.due_day, 107);
    mote_sm2_review(&c, 5, 107);           /* Easy: EF 2.6, I = round(6 * 2.6) = 16 */
    CHECK_EQ(c.ef_milli, 2600); CHECK_EQ(c.interval, 16); CHECK_EQ(c.reps, 3);
    mote_sm2_review(&c, 3, 123);           /* Hard: EF 2.6 - 0.14 = 2.46 */
    CHECK_EQ(c.ef_milli, 2460); CHECK_EQ(c.interval, 39);
    mote_sm2_review(&c, 1, 162);           /* Again: reset reps, interval 1, EF -0.54 */
    CHECK_EQ(c.reps, 0); CHECK_EQ(c.interval, 1); CHECK_EQ(c.ef_milli, 1920); CHECK(!mote_sm2_is_due(&c, 162));
    for (int i = 0; i < 10; i++) mote_sm2_review(&c, 0, 200);
    CHECK_EQ(c.ef_milli, 1300);            /* floor */
    for (int i = 0; i < 40; i++) mote_sm2_review(&c, 5, 300);
    CHECK(c.interval <= 3650);             /* cap */
    mote_sm2_review(&c, 9, 300); CHECK(c.reps > 0);  /* q clamps to 5 */
    CHECK_EQ(mote_fnv1a("", -1), 2166136261u);
    CHECK_EQ(mote_fnv1a("a", -1), 0xe40c292cu);
    CHECK_EQ(mote_fnv1a("abc", 1), mote_fnv1a("a", -1));
    DONE();
}
