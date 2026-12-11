/* BLE phone-remote message formats (docs/ble-remote.md). Pure C so the P7 app tests and the
 * firmware agree. Planned software. Not yet built on hardware. */
#ifndef MOTE_BLEMSG_H
#define MOTE_BLEMSG_H
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
#define MOTE_BLE_PROTO_VERSION 1
#define MOTE_BLE_SEP 0x1F
#define MOTE_BLE_NP_MAX 244
typedef enum { MOTE_BLECMD_PLAY_PAUSE = 1, MOTE_BLECMD_NEXT = 2, MOTE_BLECMD_PREV = 3,
               MOTE_BLECMD_VOL_UP = 4, MOTE_BLECMD_VOL_DOWN = 5, MOTE_BLECMD_LIKE = 6 } mote_blecmd_t;
typedef struct {
    char title[64], artist[48], album[48];
    uint32_t dur_s, pos_s;
    bool playing;
} mote_ble_np_t;
/* Now Playing: UTF-8 fields joined by 0x1F: title, artist, album, duration_s, position_s, playing.
 * Missing trailing fields keep 0 / empty. Long text is cut on a UTF-8 boundary. Returns 0 or -1. */
int mote_ble_np_parse(const uint8_t *b, size_t n, mote_ble_np_t *out);
int mote_ble_np_build(const mote_ble_np_t *np, uint8_t *b, size_t cap);   /* bytes, or -1 */
/* Clock: int64 LE Unix seconds + int16 LE time-zone offset in minutes (10 bytes). */
int mote_ble_clock_parse(const uint8_t *b, size_t n, int64_t *unix_s, int16_t *tz_min);
#ifdef __cplusplus
}
#endif
#endif
