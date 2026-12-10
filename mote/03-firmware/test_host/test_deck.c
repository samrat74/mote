#include "mtest.h"
#include "mote_deck.h"
static mote_card_t got[8]; static int ng;
static int cb(const mote_card_t *c, void *x) { (void)x; got[ng++] = *c; return ng >= 8; }
int main(void) {
    const char d[] = "\xEF\xBB\xBF# comment\r\nH2O\twater\tchem\r\n\nno tab line\nmitochondria\tpowerhouse\n\tempty front\nlast\tno newline";
    int n = mote_deck_parse(d, sizeof d - 1, cb, NULL);
    CHECK_EQ(n, 3); CHECK_EQ(ng, 3);
    CHECK_EQ(got[0].front.len, 3); CHECK(!memcmp(got[0].front.s, "H2O", 3));
    CHECK(!memcmp(got[0].back.s, "water", 5)); CHECK_EQ(got[0].back.len, 5);
    CHECK_EQ(got[0].tags.len, 4); CHECK_EQ(got[0].line, 2);
    CHECK_EQ(got[1].tags.len, 0); CHECK_EQ(got[1].back.len, 10);
    CHECK_EQ(got[2].back.len, 10); CHECK(!memcmp(got[2].back.s, "no newline", 10));
    CHECK_EQ(mote_deck_parse(NULL, 0, cb, NULL), -1);
    CHECK_EQ(mote_deck_parse("", 0, cb, NULL), 0);
    DONE();
}
