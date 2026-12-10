#include "mote_spotify.h"
#include "sdkconfig.h"
#include "esp_log.h"

/* Burst-streaming plan (processor notes, lever 3, unproved): fetch about 30 s of audio
 * (1.2 MB at 320 kbps) in one burst, then let Wi-Fi modem-sleep. Needs a cspot buffer change. */
bool mote_spotify_available(void) { return false; }

esp_err_t mote_spotify_start(void) {
#if CONFIG_MOTE_CSPOT
    ESP_LOGW("spotify", "cspot flag is on, but cspot is not linked yet (stub)");
#endif
    return ESP_ERR_NOT_SUPPORTED;
}

void mote_spotify_stop(void) {}
