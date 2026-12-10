# P3 status (10 Dec 2026)

Done:
- ESP-IDF 5.5 project. Cloud builds pass: Mote V1 (770 KB, 76 % of the 3 MB slot free), DevKitC (568 KB), security fragment (signed bootloader built with a throw-away key, then deleted).
- mote_core + 10 host test programs, all pass (with address and UB sanitizers). Ogg check tested on real ffmpeg Opus and Vorbis files.
- mote_ui: 9 screens (home, playlists, player, decks, card front/back with grades, focus timer, settings, low battery). Adopts the P5 `mote_hal.h` (same 4 functions; new ones have weak defaults). Builds and draws in the P5 simulator unchanged: `docs/screens/`.
- Opus player (micro-opus), codec setup for CR-2 (no MCLK, BCLK PLL, GPIO39 = AUDIO_PWR_EN), crossfeed, HRTF stub, brown noise, brightness, 10 s / 5 s screen timeout, power manager (Wi-Fi only for Spotify, light sleep when no audio, deep sleep for trip mode / empty cell).
- cspot stub (build flag), sdkconfig.security, DevKitC target with auto key press, docs/ble-remote.md, docs/design-notes.md.

Not done:
- Nothing tested on hardware. Register values for TLV320DAC3100, AT42QT2120, LTR-303ALS, DRV2605L, SSD1351 are from data sheets and memory: check at bring-up.
- BQ25186 setup (ICHG 500-600 mA, input limit, JEITA; CR-7, CR-8) and MAX17260 EZ config: TODO.
- Headphone jack detect (speaker/headphone switch), PDM mic, BLE remote code, HRTF filter (stub), "set date" settings row, index.bin.
- cspot itself (stub only). Its licence is not checked (file not readable from the cloud).

Open faults / risks:
- microSD VDD is always on (P1 note). The firmware unmounts the card only in OFF. Measure standby; fallback switch on GPIO45.
- Light sleep with the screen on is not used (30 ms LVGL loop). Measure on DevKitC first.
- For P5: point `05-tools/sim/CMakeLists.txt` at `03-firmware/components/mote_ui` + `mote_core` (see `test_sim/CMakeLists.txt`); then `05-tools/sim/ui/` can be deleted.
- Tangara licence not confirmed (codeberg.org blocked). Only ideas were used.
