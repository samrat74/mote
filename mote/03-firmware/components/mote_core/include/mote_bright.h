/* Auto brightness (R3.3): lux from LTR-303ALS -> level 0..100, plus a user offset.
 * Curve (est, tune on the board): level = 8 + 23 * log10(1 + lux). 0 lux -> 8, 10 -> 32,
 * 100 -> 54, 1000 -> 77, 10000 -> 100. Smoothing + hysteresis stop flicker. */
#ifndef MOTE_BRIGHT_H
#define MOTE_BRIGHT_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct { float smooth; int out; int8_t user_offset; /* -3..+3 steps of 10 */ } mote_bright_t;
void mote_bright_init(mote_bright_t *b, int8_t user_offset);
int mote_bright_curve(float lux);                 /* raw curve, 0..100 */
int mote_bright_update(mote_bright_t *b, float lux); /* call each 500 ms; returns level 0..100 */
/* SSD1351 values for a level: master current (0..15, cmd 0xC7) and green contrast (0..255, cmd 0xC1 B). */
void mote_bright_to_ssd1351(int level, uint8_t *master, uint8_t *contrast_g);
/* LTR-303ALS lux from CH0/CH1 with gain and integration time (Lite-On appendix A formula). */
float mote_ltr303_lux(uint16_t ch0, uint16_t ch1, int gain, float int_time_ms);
#ifdef __cplusplus
}
#endif
#endif
