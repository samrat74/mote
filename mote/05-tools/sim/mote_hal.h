/* mote_hal.h  STUB written by P5 (10 Dec 2026). P3 may adopt or replace it.
 * The ONLY interface between mote_ui and the platform. No ESP-IDF calls in mote_ui. */
#ifndef MOTE_HAL_H
#define MOTE_HAL_H
#include <stdint.h>
#include <stddef.h>
#include <stdbool.h>
#ifdef __cplusplus
extern "C" {
#endif
#define MOTE_W 128
#define MOTE_H 128

typedef enum { MOTE_KEY_NONE, MOTE_KEY_CENTRE, MOTE_KEY_SIDE1, MOTE_KEY_SIDE2, MOTE_KEY_SIDE3,
               MOTE_WHEEL_CW, MOTE_WHEEL_CCW } mote_key_t;

/* Draw: push an RGB565 area to the panel. */
void mote_hal_flush(int x1, int y1, int x2, int y2, const uint16_t *px);
/* Input: return next event, or MOTE_KEY_NONE. */
mote_key_t mote_hal_poll_key(void);
/* Time in ms. */
uint32_t mote_hal_ms(void);
/* File read: returns bytes read, or -1. Path is on the card, like "/MUSIC/a.opus". */
int mote_hal_read_file(const char *path, void *buf, size_t max);
#ifdef __cplusplus
}
#endif
#endif
