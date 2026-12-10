#include "mtest.h"
#include "mote_srs.h"
int main(void) {
    mote_sm2_card_t a[3] = {{0xdeadbeef, 2500, 0, 0, 20000}, {1, 1300, 5, 120, 20100}, {0xffffffff, 2860, 2, 6, -3}};
    char buf[256];
    int w = mote_srs_write(a, 3, buf, sizeof buf);
    CHECK(w > 0);
    mote_sm2_card_t b[4];
    CHECK_EQ(mote_srs_parse(buf, (size_t)w, b, 4), 3);
    CHECK(!memcmp(a, b, sizeof a));
    CHECK_EQ(mote_srs_find(b, 3, 1), 1); CHECK_EQ(mote_srs_find(b, 3, 7), -1);
    CHECK_EQ(mote_srs_write(a, 3, buf, 20), -1);             /* too small */
    CHECK_EQ(mote_srs_parse("BAD", 3, b, 4), -1);
    const char bad[] = "MOTESRS 1\nzz\n00000002 1000 1 1 5\n00000003 2500 1 1 5\n";  /* EF < 1.3 skipped */
    CHECK_EQ(mote_srs_parse(bad, sizeof bad - 1, b, 4), 1); CHECK_EQ(b[0].id, 3);
    DONE();
}
