/* Card music player (R4.1, R4.2): relative .m3u8 -> Ogg Opus decode (micro-opus) -> DSP ->
 * I2S -> TLV320DAC3100. Runs in its own task. Also makes brown noise for the focus timer.
 * Planned software. Not yet built on hardware. */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "driver/i2c_master.h"
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
    int bclk, ws, dout;              /* I2S pins */
    int pwr_en, reset;               /* codec pins */
    i2c_master_bus_handle_t i2c;
    const char *mount;               /* "/sdcard" */
    bool (*card_ensure)(void);       /* mounts the card if needed (E25 power switch); false = no card */
} mote_player_cfg_t;
typedef struct {
    bool playing, active;            /* active: a queue is loaded */
    char title[64];
    uint32_t pos_s, dur_s;
    int track, ntracks;
    bool headphones;                 /* jack detect (codec GPIO1, CR-P4-6) */
} mote_player_status_t;
bool mote_player_init(const mote_player_cfg_t *c);
void mote_player_play_playlist(const char *card_path);
void mote_player_toggle(void);
void mote_player_stop(void);                          /* stop and close the file (USB drive mode) */
void mote_player_next(void);
void mote_player_prev(void);
void mote_player_volume(int v);                       /* 0..30 */
void mote_player_dsp(bool crossfeed, bool hrtf);
void mote_player_brown_noise(bool on);
void mote_player_status(mote_player_status_t *out);
#ifdef __cplusplus
}
#endif
