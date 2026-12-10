#include "mote_dsp.h"
#include <math.h>

static int16_t sat16(int32_t v) { return v > 32767 ? 32767 : v < -32768 ? -32768 : (int16_t)v; }

void mote_xfeed_init(mote_xfeed_t *x, uint32_t rate, float fc, float feed_db) {
    float a = 1.0f - expf(-2.0f * 3.14159265f * fc / (float)rate);  /* one-pole low-pass */
    float feed = powf(10.0f, feed_db / 20.0f);
    x->a_q15 = (int32_t)(a * 32768.0f + 0.5f);
    x->direct_q15 = (int32_t)(32768.0f / (1.0f + feed) + 0.5f); /* keep the sum <= full scale */
    x->feed_q15 = (int32_t)(feed / (1.0f + feed) * 32768.0f + 0.5f);
    x->lp_l = x->lp_r = 0;
    x->rate = rate;
}

void mote_xfeed_run(mote_xfeed_t *x, int16_t *s, size_t n) {
    for (size_t i = 0; i < n; i++) {
        int32_t l = s[2 * i], r = s[2 * i + 1];
        /* state in Q8 sample units; 64-bit product, no overflow */
        x->lp_l += (int32_t)(((int64_t)(l * 256 - x->lp_l) * x->a_q15) >> 15);
        x->lp_r += (int32_t)(((int64_t)(r * 256 - x->lp_r) * x->a_q15) >> 15);
        int32_t ol = (l * x->direct_q15 + (x->lp_r >> 8) * x->feed_q15) >> 15;
        int32_t orr = (r * x->direct_q15 + (x->lp_l >> 8) * x->feed_q15) >> 15;
        s[2 * i] = sat16(ol);
        s[2 * i + 1] = sat16(orr);
    }
}

int mote_hrtf_init(mote_hrtf_t *h, uint32_t rate, void *buf, size_t len) {
    h->rate = rate; h->psram_buf = buf; h->buf_len = len; h->ready = true;
    return 0;
}

void mote_hrtf_run(mote_hrtf_t *h, int16_t *lr, size_t frames) {
    (void)h; (void)lr; (void)frames; /* STUB: pass-through. Planned software. Not yet built. */
}

void mote_dsp_run(mote_dsp_t *d, int16_t *lr, size_t frames) {
    if (d->hrtf && d->hr.ready) mote_hrtf_run(&d->hr, lr, frames);
    if (d->crossfeed) mote_xfeed_run(&d->xf, lr, frames);
}

void mote_brown_init(mote_brown_t *b, uint32_t seed) { b->rng = seed ? seed : 0x2545F491u; b->acc_l = b->acc_r = 0; }

static int32_t white(mote_brown_t *b) {   /* xorshift32 -> -2048..2047 */
    uint32_t x = b->rng; x ^= x << 13; x ^= x >> 17; x ^= x << 5; b->rng = x;
    return (int32_t)(x >> 20) - 2048;
}

void mote_brown_fill(mote_brown_t *b, int16_t *s, size_t n, int gain_q8) {
    for (size_t i = 0; i < n; i++) {
        b->acc_l += white(b) - (b->acc_l >> 6);   /* leak keeps it bounded, about 2^17 peak */
        b->acc_r += white(b) - (b->acc_r >> 6);
        s[2 * i] = sat16((b->acc_l >> 2) * gain_q8 >> 8);
        s[2 * i + 1] = sat16((b->acc_r >> 2) * gain_q8 >> 8);
    }
}
