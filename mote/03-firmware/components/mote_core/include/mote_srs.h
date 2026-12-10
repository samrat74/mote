/* SM-2 state file: /MOTE/state/<deck>.srs (P3 owns the format).
 * Text, one card per line:  MOTESRS 1
 *                           <id 8 hex> <ef_milli> <reps> <interval> <due_day>
 * Unknown or bad lines are skipped, so a damaged file loses only those cards. */
#ifndef MOTE_SRS_H
#define MOTE_SRS_H
#include <stddef.h>
#include "mote_sm2.h"
#ifdef __cplusplus
extern "C" {
#endif
/* Returns cards read into out (max n), or -1 if the header is wrong. */
int mote_srs_parse(const char *buf, size_t len, mote_sm2_card_t *out, int n);
/* Writes text into buf. Returns bytes written, or -1 if buf is too small. */
int mote_srs_write(const mote_sm2_card_t *cards, int n, char *buf, size_t cap);
/* Linear search by id. Returns index or -1. */
int mote_srs_find(const mote_sm2_card_t *cards, int n, uint32_t id);
#ifdef __cplusplus
}
#endif
#endif
