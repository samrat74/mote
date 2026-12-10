/* Audio DSP: crossfeed and HRTF "virtual room" (R4.5). Each is a toggle. Interleaved int16 stereo.
 * Crossfeed: simple Bauer-style (low-passed opposite channel, about 700 Hz, -8 dB) with a
 * matched level drop so loudness stays the same. HRTF: STUB (pass-through) until a
 * licence-free impulse set is chosen; buffers go in PSRAM (state allocated by the caller). */
#ifndef MOTE_DSP_H
#define MOTE_DSP_H
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct { int32_t lp_l, lp_r; int32_t a_q15, feed_q15, direct_q15; uint32_t rate; } mote_xfeed_t;
void mote_xfeed_init(mote_xfeed_t *x, uint32_t sample_rate, float cutoff_hz, float feed_db);
void mote_xfeed_run(mote_xfeed_t *x, int16_t *lr, size_t frames);

typedef struct { bool ready; uint32_t rate; void *psram_buf; size_t buf_len; } mote_hrtf_t;
int  mote_hrtf_init(mote_hrtf_t *h, uint32_t sample_rate, void *psram_buf, size_t buf_len); /* 0 ok */
void mote_hrtf_run(mote_hrtf_t *h, int16_t *lr, size_t frames); /* STUB: pass-through */

typedef struct { bool crossfeed, hrtf; mote_xfeed_t xf; mote_hrtf_t hr; } mote_dsp_t;
void mote_dsp_run(mote_dsp_t *d, int16_t *lr, size_t frames);
#ifdef __cplusplus
}
#endif
#endif

/* Brown noise for the focus timer (R5.3): leaky integrated white noise, stereo int16. */
#ifndef MOTE_BROWN_H
#define MOTE_BROWN_H
#ifdef __cplusplus
extern "C" {
#endif
typedef struct { uint32_t rng; int32_t acc_l, acc_r; } mote_brown_t;
void mote_brown_init(mote_brown_t *b, uint32_t seed);
void mote_brown_fill(mote_brown_t *b, int16_t *lr, size_t frames, int gain_q8); /* 256 = unity */
#ifdef __cplusplus
}
#endif
#endif
