#include "mote_oggcheck.h"
#include <string.h>

/* Ogg CRC-32: polynomial 0x04C11DB7, no reflection, init 0, no final XOR (RFC 3533). */
uint32_t mote_ogg_crc(const uint8_t *p, size_t n, uint32_t crc) {
    for (size_t i = 0; i < n; i++) {
        crc ^= (uint32_t)p[i] << 24;
        for (int b = 0; b < 8; b++) crc = (crc & 0x80000000u) ? (crc << 1) ^ 0x04C11DB7u : crc << 1;
    }
    return crc;
}

static uint32_t rd32(const uint8_t *p) { return p[0] | p[1] << 8 | p[2] << 16 | (uint32_t)p[3] << 24; }

mote_ogg_result_t mote_ogg_check(const uint8_t *b, size_t len, mote_opus_info_t *info) {
    if (len < 27) return MOTE_OGG_SHORT;
    if (memcmp(b, "OggS", 4) != 0) return MOTE_OGG_NO_CAPTURE;
    if (b[4] != 0) return MOTE_OGG_BAD_VERSION;
    if (!(b[5] & 0x02)) return MOTE_OGG_NOT_BOS;
    size_t nseg = b[26];
    if (len < 27 + nseg) return MOTE_OGG_SHORT;
    size_t body = 0;
    for (size_t i = 0; i < nseg; i++) body += b[27 + i];
    size_t page = 27 + nseg + body;
    if (len < page) return MOTE_OGG_SHORT;
    static const uint8_t zero4[4] = {0};
    uint32_t crc = mote_ogg_crc(b, 22, 0);
    crc = mote_ogg_crc(zero4, 4, crc);
    crc = mote_ogg_crc(b + 26, page - 26, crc);
    if (crc != rd32(b + 22)) return MOTE_OGG_BAD_CRC;
    const uint8_t *h = b + 27 + nseg;
    if (body < 19 || memcmp(h, "OpusHead", 8) != 0) return MOTE_OGG_NOT_OPUS;
    if ((h[8] & 0xF0) != 0) return MOTE_OGG_BAD_OPUS_VERSION; /* major version 0 = "version 1.x" */
    if (h[9] < 1 || h[9] > 2) return MOTE_OGG_BAD_CHANNELS;   /* Mote plays mono or stereo */
    if (info) {
        info->channels = h[9];
        info->pre_skip = (uint16_t)(h[10] | h[11] << 8);
        info->input_rate = rd32(h + 12);
        info->gain_q8 = (int16_t)(h[16] | h[17] << 8);
        info->serial = rd32(b + 14);
    }
    return MOTE_OGG_OK;
}

const char *mote_ogg_result_str(mote_ogg_result_t r) {
    static const char *s[] = {"ok", "file too short", "no OggS", "bad Ogg version", "first page not BOS",
                              "bad page CRC", "not Opus", "bad Opus version", "not mono/stereo"};
    return (unsigned)r < sizeof s / sizeof s[0] ? s[r] : "?";
}
