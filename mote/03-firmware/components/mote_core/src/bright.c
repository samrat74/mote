#include "mote_bright.h"
#include <math.h>

int mote_bright_curve(float lux) {
    if (lux < 0) lux = 0;
    float l = 8.0f + 23.0f * log10f(1.0f + lux);
    if (l > 100) l = 100;
    return (int)(l + 0.5f);
}

void mote_bright_init(mote_bright_t *b, int8_t off) {
    b->smooth = -1; b->out = -1;
    b->user_offset = off < -3 ? -3 : off > 3 ? 3 : off;
}

int mote_bright_update(mote_bright_t *b, float lux) {
    float t = (float)mote_bright_curve(lux);
    b->smooth = b->smooth < 0 ? t : b->smooth + 0.3f * (t - b->smooth); /* EMA, about 1.5 s */
    int lvl = (int)(b->smooth + 0.5f) + 10 * b->user_offset;
    if (lvl < 1) lvl = 1;   /* never fully dark while the screen is on */
    if (lvl > 100) lvl = 100;
    if (b->out < 0 || lvl >= b->out + 3 || lvl <= b->out - 3 || lvl == 1 || lvl == 100) b->out = lvl;
    return b->out;
}

void mote_bright_to_ssd1351(int level, uint8_t *master, uint8_t *cg) {
    if (level < 0) level = 0;
    if (level > 100) level = 100;
    *master = (uint8_t)(1 + (level * 14 + 50) / 100);   /* 1..15 */
    *cg = (uint8_t)(60 + (level * 195 + 50) / 100);      /* 60..255 */
}

float mote_ltr303_lux(uint16_t ch0, uint16_t ch1, int gain, float itime) {
    if (gain <= 0 || itime <= 0 || (ch0 + ch1) == 0) return 0;
    float ratio = (float)ch1 / (float)(ch0 + ch1);
    float pf = 1.0f, k = itime / 100.0f * (float)gain;
    float lux;
    if (ratio < 0.45f) lux = (1.7743f * ch0 + 1.1059f * ch1) / k / pf;
    else if (ratio < 0.64f) lux = (4.2785f * ch0 - 1.9548f * ch1) / k / pf;
    else if (ratio < 0.85f) lux = (0.5926f * ch0 + 0.1185f * ch1) / k / pf;
    else lux = 0;
    return lux < 0 ? 0 : lux;
}
