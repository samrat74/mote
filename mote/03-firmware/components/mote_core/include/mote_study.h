/* Flashcard study session (R5.1): deck + SM-2 state -> queue of cards due today.
 * New cards (no state yet) are added up to new_per_day. A card graded below 3 comes back
 * at the end of the same session (as in Anki "learning" steps, simplified). */
#ifndef MOTE_STUDY_H
#define MOTE_STUDY_H
#include <stddef.h>
#include "mote_deck.h"
#include "mote_sm2.h"
#ifdef __cplusplus
extern "C" {
#endif
#define MOTE_STUDY_MAX_CARDS 2000
typedef struct mote_study mote_study_t;
/* Copies both buffers. srs may be NULL. Returns NULL on no memory or empty deck. */
mote_study_t *mote_study_open(const char *deck, size_t deck_len, const char *srs, size_t srs_len,
                              int32_t today, int new_per_day);
int  mote_study_next(mote_study_t *s);                 /* card index, or -1 when done */
const mote_card_t *mote_study_card(const mote_study_t *s, int idx);
void mote_study_grade(mote_study_t *s, int idx, int q);
int  mote_study_left(const mote_study_t *s);           /* cards still in the queue */
int  mote_study_total(const mote_study_t *s);          /* cards in the deck */
int  mote_study_save(const mote_study_t *s, char *buf, size_t cap); /* .srs text, or -1 */
size_t mote_study_save_size(const mote_study_t *s);    /* buffer size that is always enough */
void mote_study_close(mote_study_t *s);
#ifdef __cplusplus
}
#endif
#endif
