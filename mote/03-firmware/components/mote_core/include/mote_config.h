/* Settings file /MOTE/config.json (P3 owns the format). Flat JSON object of integers only:
 * {"version":1,"bright_offset":0,"crossfeed":1,"hrtf":0,"volume":12,"focus_min":25,"brown_noise":0,"source":0}
 * The reader takes any order, skips unknown keys and keeps defaults for missing keys. */
#ifndef MOTE_CONFIG_H
#define MOTE_CONFIG_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    int8_t bright_offset;  /* -3..3 */
    uint8_t crossfeed, hrtf, brown_noise, source; /* source: 0 card, 1 Spotify (cspot), 2 phone remote (BLE) */
    uint8_t volume;        /* 0..30 */
    uint8_t focus_min;     /* 5..90 */
} mote_config_t;
void mote_config_defaults(mote_config_t *c);
void mote_config_parse(const char *buf, size_t len, mote_config_t *c); /* c holds defaults first */
int  mote_config_write(const mote_config_t *c, char *buf, size_t cap); /* bytes, or -1 */
#ifdef __cplusplus
}
#endif
#endif
