# Mote BLE phone remote: GATT service (P3 device side, P7 phone side)

Status: device side written and built (11 Dec 2026, `main/ble_remote.c`, message format in
`components/mote_core/src/blemsg.c` with host tests). **Not yet tested with a phone.** Requirement R6.2 (Should). Decision E7 (2).

## Roles
- Mote is the **GATT server** and the BLE **peripheral**. The phone app (P7) is the central.
- The phone plays Spotify. Mote shows the song and sends control commands. Mote plays no
  audio in this mode, so Wi-Fi stays off (R6.1).
- Stack: ESP-IDF NimBLE (Apache-2.0, fits the MIT firmware).

## Service
Base UUID: `4d4f5445-xxxx-4b8c-8c3b-602e6e0a0ef2` ("MOTE" in the first 4 bytes).

| Item | UUID (xxxx) | Properties | Format |
|---|---|---|---|
| Service "Mote Remote" | `0001` | primary | |
| Now Playing | `0002` | write, write without response | UTF-8 fields joined by 0x1F: `title`, `artist`, `album`, `duration_s`, `position_s`, `playing` (0/1). Max 244 bytes; the phone cuts long text. |
| Command | `0003` | notify | 1 byte: 1 play/pause, 2 next, 3 previous, 4 volume up, 5 volume down, 6 like (later). |
| Volume | `0004` | read, write, notify | 1 byte, 0-100 (phone media volume). |
| Clock | `0005` | write | 8 bytes: int64 little-endian Unix time (s), then int16 LE time-zone offset (minutes). Sets the device clock, so SM-2 day numbers are correct after a full power loss. |
| Protocol version | `0006` | read | 1 byte, now 1. The phone checks it first. |

## Flow
1. User sets Settings > Source = Phone. Mote starts NimBLE and advertises as "Mote" with the
   service UUID (connectable, 1 s interval; stops after 60 s with no connection; set Source
   again to restart). Source = Card or Spotify turns BLE fully off.
2. First time: pairing with LE Secure Connections, **numeric comparison** (Mote shows 6 digits,
   centre key = yes). Mote stores the bond in NVS. Later connections need no user action.
3. The phone subscribes to Command and Volume, writes Clock once, then writes Now Playing on
   every song or play-state change, and position every 10 s while the Mote screen is on.
4. Mote wheel on the player screen sends Command 4/5 (volume up/down), one per wheel step;
   centre and side key 2 send 1 (play/pause); side key 3 sends 2 (next).
5. Mote asks for encryption at connect. Characteristics 0002-0005 need an encrypted link
   (NimBLE answers "insufficient authentication" before pairing). 0006 is open, so the phone
   can check the version first.
6. If the phone forgot the bond, Mote deletes its old bond and pairs again.

## Power (est)
- Connection interval 500-1,000 ms, peripheral latency 4: radio duty below 1 %.
- Only the Now Playing write wakes the CPU. Expect about 1-3 mA extra (est, measure on DevKitC).

## Security
- Bonded, encrypted link only. All characteristics need encryption (no open writes).
- No account data passes over the link: the phone keeps the Spotify login (R7.2).

## Not in scope now
- Audio over BLE (V1 has no Bluetooth headphones).
- Spotify Web API remote (R6.4, weakest). Note checked on 10 Dec 2026: the Spotify
  "February 2026 migration guide" lists the player endpoints (play/resume, pause, next,
  previous, set volume, currently playing) under "Endpoints still available". A development-mode
  client ID needs Premium and allows only 5 users (Spotify blog, 6 Feb 2026).
