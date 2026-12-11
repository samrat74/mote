/* BLE phone remote, device side (docs/ble-remote.md). On only when Settings > Source = Phone. */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "mote_blemsg.h"
bool ble_remote_start(void);                     /* NimBLE on, advertise 60 s */
void ble_remote_stop(void);                      /* NimBLE off (no radio current) */
bool ble_remote_connected(void);
void ble_remote_send_cmd(mote_blecmd_t c);       /* notify Command */
bool ble_remote_now_playing(mote_ble_np_t *out); /* true if new data since last call */
bool ble_remote_pair_pending(uint32_t *code);    /* numeric comparison waiting */
void ble_remote_pair_answer(bool yes);
