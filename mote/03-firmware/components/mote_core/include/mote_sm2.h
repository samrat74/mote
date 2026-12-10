/* SM-2 spaced repetition (SuperMemo 2, P. Wozniak 1987), integer form.
 * Ease factor is kept as EF x 1000 (2500 = 2.5). Days are whole day numbers. */
#ifndef MOTE_SM2_H
#define MOTE_SM2_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    uint32_t id;        /* FNV-1a hash of the card front: state survives deck edits */
    uint16_t ef_milli;  /* 1300..  default 2500 */
    uint16_t reps;      /* correct answers in a row */
    uint16_t interval;  /* days */
    int32_t  due_day;   /* day number when the card is due */
} mote_sm2_card_t;

/* Wheel UI grades map to SM-2 quality: Again=1, Hard=3, Good=4, Easy=5. */
typedef enum { MOTE_GRADE_AGAIN = 1, MOTE_GRADE_HARD = 3, MOTE_GRADE_GOOD = 4, MOTE_GRADE_EASY = 5 } mote_grade_t;

void mote_sm2_init(mote_sm2_card_t *c, uint32_t id, int32_t today);
/* q = 0..5. Updates EF, reps, interval and due_day. */
void mote_sm2_review(mote_sm2_card_t *c, int q, int32_t today);
static inline int mote_sm2_is_due(const mote_sm2_card_t *c, int32_t today) { return c->due_day <= today; }
uint32_t mote_fnv1a(const char *s, int len); /* len < 0: until NUL */
#ifdef __cplusplus
}
#endif
#endif
