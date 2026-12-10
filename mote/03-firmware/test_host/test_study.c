#include "mtest.h"
#include "mote_study.h"
int main(void) {
    const char deck[] = "a\t1\nb\t2\nc\t3\nd\t4\n";
    mote_study_t *s = mote_study_open(deck, sizeof deck - 1, NULL, 0, 100, 3);   /* 3 new a day */
    CHECK(s != NULL); CHECK_EQ(mote_study_total(s), 4); CHECK_EQ(mote_study_left(s), 3);
    int i = mote_study_next(s); CHECK_EQ(i, 0); CHECK(!memcmp(mote_study_card(s, i)->back.s, "1", 1));
    mote_study_grade(s, 0, 4);
    mote_study_grade(s, 1, 1);                    /* Again: back to the end */
    CHECK_EQ(mote_study_next(s), 2); mote_study_grade(s, 2, 5);
    CHECK_EQ(mote_study_next(s), 1); mote_study_grade(s, 1, 4);
    CHECK_EQ(mote_study_next(s), -1);
    char buf[512]; int n = mote_study_save(s, buf, sizeof buf); CHECK(n > 0);
    mote_study_close(s);
    /* next day: a (interval 1) and b (interval 1) are due; c (5 -> interval 1) is due; d is new */
    s = mote_study_open(deck, sizeof deck - 1, buf, (size_t)n, 101, 0);
    CHECK_EQ(mote_study_left(s), 3);
    mote_study_close(s);
    s = mote_study_open(deck, sizeof deck - 1, buf, (size_t)n, 101, 5);
    CHECK_EQ(mote_study_left(s), 4);               /* + d */
    mote_study_close(s);
    s = mote_study_open(deck, sizeof deck - 1, buf, (size_t)n, 100, 0);
    CHECK_EQ(mote_study_left(s), 0);               /* same day: nothing due */
    mote_study_grade(s, 0, 4);                     /* grade a card not at the head: ignored */
    mote_study_close(s);
    /* deck edit: a card moved and one added; state follows the front text */
    const char deck2[] = "new\tx\nc\t3\na\t1\n";
    s = mote_study_open(deck2, sizeof deck2 - 1, buf, (size_t)n, 101, 0);
    CHECK_EQ(mote_study_left(s), 2); CHECK_EQ(mote_study_next(s), 1);
    mote_study_close(s);
    CHECK(mote_study_open("# only comment\n", 15, NULL, 0, 1, 5) == NULL);
    /* many Again presses do not overflow the queue */
    s = mote_study_open(deck, sizeof deck - 1, NULL, 0, 100, 4);
    for (int k = 0; k < 1000; k++) { int j = mote_study_next(s); mote_study_grade(s, j, 0); }
    CHECK_EQ(mote_study_left(s), 4);
    mote_study_close(s);
    DONE();
}
