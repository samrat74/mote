/* Spotify Connect (cspot) behind CONFIG_MOTE_CSPOT (R6.3, decision E7). STUB.
 * Planned software. Not yet built. Enable only if the PC cspot test (week of 16 Jan) plays a
 * full album with the family account. Risks: Spotify stopped audio keys for newer accounts
 * (librespot README) and closed private endpoints in 2026. cspot decodes Vorbis at 44.1 kHz:
 * the codec handles it by the BCLK change only (see codec_tlv320dac3100.h).
 * Licence: check the cspot licence before linking it into the MIT firmware (R7.4). */
#pragma once
#include <stdbool.h>
#include "esp_err.h"
#ifdef __cplusplus
extern "C" {
#endif
bool mote_spotify_available(void);           /* false in this build */
esp_err_t mote_spotify_start(void);          /* Wi-Fi on + cspot; ESP_ERR_NOT_SUPPORTED now */
void mote_spotify_stop(void);                /* cspot off + Wi-Fi off (R6.1) */
#ifdef __cplusplus
}
#endif
