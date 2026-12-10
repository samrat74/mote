/* Ogg Opus file check (R7.3). Reads only the first Ogg page.
 * Checks: "OggS", version 0, BOS flag, page CRC, "OpusHead", Opus version 1, channels 1-2. */
#ifndef MOTE_OGGCHECK_H
#define MOTE_OGGCHECK_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef enum {
    MOTE_OGG_OK = 0, MOTE_OGG_SHORT, MOTE_OGG_NO_CAPTURE, MOTE_OGG_BAD_VERSION, MOTE_OGG_NOT_BOS,
    MOTE_OGG_BAD_CRC, MOTE_OGG_NOT_OPUS, MOTE_OGG_BAD_OPUS_VERSION, MOTE_OGG_BAD_CHANNELS
} mote_ogg_result_t;
typedef struct { uint8_t channels; uint16_t pre_skip; uint32_t input_rate; int16_t gain_q8; uint32_t serial; } mote_opus_info_t;
/* buf = start of file; give at least 27 + 255 + 19 bytes when the file has them (512 is safe). */
mote_ogg_result_t mote_ogg_check(const uint8_t *buf, size_t len, mote_opus_info_t *info);
uint32_t mote_ogg_crc(const uint8_t *p, size_t n, uint32_t crc);
const char *mote_ogg_result_str(mote_ogg_result_t r);
#ifdef __cplusplus
}
#endif
#endif
