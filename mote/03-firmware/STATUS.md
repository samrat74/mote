# F1 fast charge (11 Dec 2026, afternoon, Samrat 16:24)
- New pure module `mote_charge` (host test `test_charge`, 13 of 13 test programs pass with ASan/UBSan): reads the USB-C source level from CC_SENSE (GPIO3, ADC1, 2.5 dB, curve-fit calibration) with 12 mV hysteresis, and picks the BQ25186 setting.
- Policy: source Rp 1.5 A or 3 A **and** gauge temperature 10.0-40.0 C (back on below 37.0 C) -> ICHG `CONFIG_MOTE_CHG_FAST_MA` (default 1000 mA, BQ25186 max) with input limit 1050 mA, ITERM 5 %. Else 550 mA / 500 mA input, ITERM 10 %. No temperature reading -> no fast charge. Thermal regulation TREG now 80 C (was 100 C).
- `main/power_esp.c`: task "charge" checks CC every 50 ms on USB power (Type-C tSinkAdj 60 ms), checks USB power every 2 s on battery. Input limit is lowered before ICHG and raised after it.
- `gauge_temp_c10()` now returns the MAX17260 die temperature (Config.TSel = 0 default) until D9 turns on the cell NTC.
- Cloud builds pass (ESP-IDF 5.5.1, 11 Dec 17:00 UK): Mote V1 (1.08 MB, 64 % free), DevKitC. No new warnings.
- Check at bring-up: CC_SENSE mV on a PC port (expect about 210 mV), a 1.5 A source (about 470 mV), a 3 A charger (about 840 mV); U3 and cell temperature at 1 A in the closed case.
- Never burn EFUSE_STRAP_JTAG_SEL: GPIO3 would then be read as a JTAG strap at reset.

# P3 / A3 status (11 Dec 2026, overnight)

## Done
- Cloud builds pass (ESP-IDF 5.5.1): Mote V1 (1.07 MB, 64 % of the 3 MB slot free), DevKitC (0.92 MB), security fragment (built with a throw-away key, then deleted).
- Host tests (overnight): 12 of 12 programs pass (address + UB sanitizers): sm2, deck, srs, playlist, oggcheck, power, bright, dsp, config, study, **usbmode**, **blemsg**.
- **E28 USB drive mode**: `mote_usbmode` state machine (host-tested), `main/usb_drive.c` (TinyUSB MSC on the card), screen "USB DRIVE", playback blocked, card blocked for the UI and player, safe eject -> restart -> player.
- **E25 / CR-9 microSD power**: GPIO45 (high = on, 10 ms wait), lines floated before power off, cut after 60 s standby and in OFF, mounted again on the next file access. **CR-P4-6**: card detect GPIO48 LOW = card in (fixed 11 Dec from the Hirose drawing; was HIGH).
- **CR-P4-6 jack detect**: codec GPIO1 input, LOW = plug in -> headphones, else speaker.
- **CR-7 / CR-8**: BQ25186 setup and MAX17260 EZ config (values in `docs/design-notes.md`). Ship mode when the cell is empty.
- **BLE phone remote** (device side): NimBLE GATT service as in `docs/ble-remote.md`, numeric-comparison pairing screen, Settings > Source = Phone routes the keys to the phone and shows the phone's song.
- UI: 11 screens (new: USB drive, pair phone). Settings has 7 rows (new: Source Card/Spotify/Phone, USB drive). Screens in `docs/screens/`.
- Earlier (10 Dec): core logic, Opus player, codec BCLK PLL (CR-2), power manager, cspot stub, DevKitC target, sdkconfig.security.

## Decisions made overnight (Claude, easy to change; review on 16 Jan)
| # | Decision | Why | How to change |
|---|---|---|---|
| D1 | Leaving USB drive mode restarts the chip | One USB PHY: restart is the simple, sure way to give USB back to logs/flashing and remount the card | `usb_apply()` in `app_main.c` |
| D2 | USB drive mode needs USB power present and a centre "yes" | Stops a mode with no PC; one press is easy to undo | `mote_usbmode.c` |
| D3 | Back while the PC has the card asks first; centre = exit anyway (marked unsafe) | Prevents lost files; still lets the user out | `mote_usbmode.c` |
| D4 | Card power off after 60 s of standby (not at once) | Fewer re-mounts when the user wakes the screen often | `card_off_ms` in `mote_power.c` |
| D5 | **Superseded by F1 (11 Dec):** 1000 mA / 1050 mA input on a USB-C 1.5 A+ source at 10-40 C; else 550 mA / 500 mA | Samrat 16:24; CC detect R42/R43 on GPIO3 | `mote_charge.c`, `CONFIG_MOTE_CHG_FAST_MA` |
| D6 | JEITA: stop below 0 C and above 45 C; 0.5x current below 10 C | R1.6 | `BQ_TS_CTRL` value |
| D7 | Charger watchdog off | Its default resets ICHG to 10 mA after 160 s | `BQ_IC_CTRL` |
| D8 | Gauge VEmpty 3.10 V | Gauge shows 0 % before the charger cuts off at 3.0 V | `MAX_VEMPTY_VAL` |
| D9 | Cell NTC on the gauge TH is not read yet (`MAX17260_USE_TH_NTC 0`) | The Config bits and NTC constants need a data-sheet check first; the charger NTC still protects charging | set to 1 after the check |
| D10 | Phone remote is a third "Source" (Card / Spotify / Phone), BLE off for the other two | One setting, no radio when not used | `k_src` in `mote_ui.c` |
| D11 | BLE pairing: numeric comparison on the Mote screen, bonds kept in NVS | Mote has a screen and keys; stops strangers | `ble_remote.c` |

## Not done
- Nothing is tested on hardware or with a phone. All register values (codec, charger, gauge, wheel, light, haptic, OLED) come from data sheets: check them at bring-up.
- HRTF filter (stub), PDM mic, "set date" settings row, index.bin, cspot itself (stub; licence not checked).
- USB drive mode was not tested with a PC (no board). The esp_tinyusb remount-on-eject event is how Mote sees "eject": check it on the DevKitC with an SD breakout.

## Open risks
- BLE + Wi-Fi + PSRAM: NimBLE memory is in PSRAM (`MEM_ALLOC_MODE_EXTERNAL`). Watch internal RAM when Spotify (cspot) arrives.
- For P5: point `05-tools/sim/CMakeLists.txt` at `03-firmware/components/mote_ui` + `mote_core` (see `test_sim/`).
