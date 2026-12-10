#include "mtest.h"
#include "mote_dsp.h"
#include <math.h>
int main(void) {
    mote_xfeed_t x; static int16_t s[2 * 4800];
    mote_xfeed_init(&x, 48000, 700, -8);
    /* left-only low tone (100 Hz): some must leak to the right; level must not clip */
    for (int i = 0; i < 4800; i++) { s[2 * i] = (int16_t)(30000 * sin(2 * M_PI * 100 * i / 48000.0)); s[2 * i + 1] = 0; }
    mote_xfeed_run(&x, s, 4800);
    int pk_l = 0, pk_r = 0;
    for (int i = 2400; i < 4800; i++) { if (abs(s[2 * i]) > pk_l) pk_l = abs(s[2 * i]); if (abs(s[2 * i + 1]) > pk_r) pk_r = abs(s[2 * i + 1]); }
    double db = 20 * log10((double)pk_r / pk_l);
    printf("crossfeed 100 Hz: L %d R %d (%.1f dB)\n", pk_l, pk_r, db);
    CHECK(db > -10 && db < -6);
    /* high tone (8 kHz) leaks much less */
    mote_xfeed_init(&x, 48000, 700, -8);
    for (int i = 0; i < 4800; i++) { s[2 * i] = (int16_t)(30000 * sin(2 * M_PI * 8000 * i / 48000.0)); s[2 * i + 1] = 0; }
    mote_xfeed_run(&x, s, 4800); pk_l = pk_r = 0;
    for (int i = 2400; i < 4800; i++) { if (abs(s[2 * i]) > pk_l) pk_l = abs(s[2 * i]); if (abs(s[2 * i + 1]) > pk_r) pk_r = abs(s[2 * i + 1]); }
    CHECK(20 * log10((double)pk_r / pk_l) < -25);
    /* full-scale mono in: no wrap-around */
    for (int i = 0; i < 4800; i++) s[2 * i] = s[2 * i + 1] = (i & 64) ? 32767 : -32768;
    mote_xfeed_run(&x, s, 4800);
    for (int i = 100; i < 4800; i++) CHECK(((i & 64) ? s[2 * i] > 0 : s[2 * i] < 0) || abs(s[2 * i]) < 20000);
    /* HRTF stub passes audio through */
    mote_dsp_t d = {0}; d.hrtf = true; mote_hrtf_init(&d.hr, 48000, NULL, 0);
    int16_t t[4] = {1, 2, 3, 4}; mote_dsp_run(&d, t, 2); CHECK(t[0] == 1 && t[3] == 4);
    DONE();
}
