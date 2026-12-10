#include "mote_study.h"
#include "mote_srs.h"
#include <stdlib.h>
#include <string.h>

struct mote_study {
    char *text;
    int n, qhead, qlen, qcap;
    int32_t today;
    mote_card_t *cards;
    mote_sm2_card_t *st;
    int *queue;
};

typedef struct { mote_study_t *s; } addctx_t;
static int add_card(const mote_card_t *c, void *x) {
    mote_study_t *s = ((addctx_t *)x)->s;
    if (s->n >= MOTE_STUDY_MAX_CARDS) return 1;
    s->cards[s->n++] = *c;
    return 0;
}

static void qpush(mote_study_t *s, int idx) {
    if (s->qhead + s->qlen >= s->qcap) {          /* compact */
        memmove(s->queue, s->queue + s->qhead, (size_t)s->qlen * sizeof(int));
        s->qhead = 0;
    }
    if (s->qlen < s->qcap) s->queue[s->qhead + s->qlen++] = idx;
}

mote_study_t *mote_study_open(const char *deck, size_t dl, const char *srs, size_t sl, int32_t today, int new_per_day) {
    mote_study_t *s = calloc(1, sizeof *s);
    if (!s) return NULL;
    s->text = malloc(dl + 1);
    s->cards = malloc(sizeof(mote_card_t) * MOTE_STUDY_MAX_CARDS);
    if (!s->text || !s->cards) { mote_study_close(s); return NULL; }
    memcpy(s->text, deck, dl); s->text[dl] = 0;
    addctx_t ax = {s};
    mote_deck_parse(s->text, dl, add_card, &ax);
    if (s->n == 0) { mote_study_close(s); return NULL; }
    s->st = malloc(sizeof(mote_sm2_card_t) * (size_t)s->n);
    s->qcap = s->n * 4;
    s->queue = malloc(sizeof(int) * (size_t)s->qcap);
    mote_sm2_card_t *old = NULL; int nold = 0;
    if (srs && sl) {
        old = malloc(sizeof(mote_sm2_card_t) * (size_t)s->n);
        if (old) nold = mote_srs_parse(srs, sl, old, s->n);
        if (nold < 0) nold = 0;
    }
    if (!s->st || !s->queue) { free(old); mote_study_close(s); return NULL; }
    s->today = today;
    int added_new = 0;
    for (int i = 0; i < s->n; i++) {
        uint32_t id = mote_fnv1a(s->cards[i].front.s, s->cards[i].front.len);
        int k = old ? mote_srs_find(old, nold, id) : -1;
        if (k >= 0) {
            s->st[i] = old[k];
            if (mote_sm2_is_due(&s->st[i], today)) qpush(s, i);
        } else {
            mote_sm2_init(&s->st[i], id, today);
            s->st[i].due_day = today + 1000000; /* not studied: "new"; due only if picked below */
            if (added_new < new_per_day) { s->st[i].due_day = today; qpush(s, i); added_new++; }
        }
    }
    free(old);
    return s;
}

int mote_study_next(mote_study_t *s) { return s->qlen ? s->queue[s->qhead] : -1; }
const mote_card_t *mote_study_card(const mote_study_t *s, int i) { return (i >= 0 && i < s->n) ? &s->cards[i] : NULL; }
int mote_study_left(const mote_study_t *s) { return s->qlen; }
int mote_study_total(const mote_study_t *s) { return s->n; }

void mote_study_grade(mote_study_t *s, int idx, int q) {
    if (!s->qlen || s->queue[s->qhead] != idx) return;
    s->qhead++; s->qlen--;
    mote_sm2_review(&s->st[idx], q, s->today);
    if (q < 3) qpush(s, idx);  /* again in this session */
}

size_t mote_study_save_size(const mote_study_t *s) { return 16 + (size_t)s->n * 40; }

int mote_study_save(const mote_study_t *s, char *buf, size_t cap) {
    /* Save only cards that have been studied (new cards that were not shown stay "new"). */
    mote_sm2_card_t *tmp = malloc(sizeof(mote_sm2_card_t) * (size_t)s->n);
    if (!tmp) return -1;
    int k = 0;
    for (int i = 0; i < s->n; i++) if (s->st[i].due_day < s->today + 1000000) tmp[k++] = s->st[i];
    int r = mote_srs_write(tmp, k, buf, cap);
    free(tmp);
    return r;
}

void mote_study_close(mote_study_t *s) {
    if (!s) return;
    free(s->text); free(s->cards); free(s->st); free(s->queue); free(s);
}
