# Mote firmware (P3)

ESP-IDF 5.5 project for the ESP32-S3-WROOM-1-N16R8. MIT licence. **Planned software. Not yet built on hardware.**
Cloud builds pass (11 Dec 2026): Mote V1 board, DevKitC current-test build, and the security build.

## Folders
| Path | What |
|---|---|
| `components/mote_core/` | Pure C logic, no ESP-IDF: SM-2, study queue, deck `.tsv`, `.srs` state, `.m3u8` parser, Ogg Opus check, power state machine, brightness curve, crossfeed, HRTF stub, brown noise, settings file |
| `components/mote_ui/` | LVGL 9 screens + `mote_hal.h` (adopted from P5) + `theme.h` (palette) |
| `components/mote_audio/` | Opus player (micro-opus) + TLV320DAC3100 setup (BCLK PLL, CR-2) |
| `components/mote_spotify/` | cspot stub behind `CONFIG_MOTE_CSPOT` |
| `main/` | `app_main.c`, board pins (`board.h`), drivers: SSD1351, keys + wheel, I2C chips (charger, gauge, light, wheel, haptic), microSD with power switch, power, USB drive mode (`usb_drive.c`), BLE phone remote (`ble_remote.c`) |
| `test_host/` | PC unit tests (R7.3) |
| `test_sim/` | Builds `mote_ui` inside the P5 headless simulator; screenshots in `docs/screens/` |
| `docs/` | `ble-remote.md` (GATT service), `design-notes.md` (ideas, licences, file formats) |

## Build (Linux, macOS or Git Bash on Windows)
```
sh tools/fetch_deps.sh                       # LVGL 9.2.2, micro-opus 0.4.1, esp_tinyusb 3.0.1 into ext/
idf.py build                                  # Mote V1 board
idf.py -B build_devkitc -D SDKCONFIG=build_devkitc/sdkconfig \
       -D SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.devkitc" build   # DevKitC test
```
Cloud note: dl.espressif.com and the component registry are blocked here. Install with
`python tools/idf_tools.py install-python-env --no-constraints` and set
`IDF_PYTHON_CHECK_CONSTRAINTS=no IDF_COMPONENT_MANAGER=0` before `export.sh`.

## Host tests
```
cmake -S test_host -B build_host && cmake --build build_host && ctest --test-dir build_host
```

## DevKitC current test (R1.7, week of 16 Jan)
1. Build with `sdkconfig.devkitc`. It presses "centre" every 4 s (flashcard loop with no person).
2. Power the board from the 3V3 pin through the meter. Do not power from USB (USB keeps the chip awake).
3. Read the average current over 5 minutes. Limit: 70 mA. Log line "wake to drawn: N ms" checks R1.4 (< 300 ms).

## Security build (do NOT use before bring-up is done)
`sdkconfig.security` turns on secure boot V2 and flash encryption. They burn eFuses on first
boot. That cannot be undone. Keep the signing key off the device and out of the repo.

## USB drive mode (E28)
Settings > USB drive. Connect the cable first. Centre = yes. The PC then sees the microSD card.
Music stops while the PC has the card. Eject on the PC, then press centre: Mote restarts and plays again.
If you pull the cable without an eject, Mote restarts too, but check the card on the PC.
