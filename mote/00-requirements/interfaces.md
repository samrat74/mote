# Mote: interfaces between packages (P0, 10 Dec 2026)

These are the contracts that let P1, P2, P3 and P5 run at the same time.

## 1. microSD card layout (P3 reads, P5 writes)
```
/MUSIC/<artist>/<album>/<nn> <title>.opus   Ogg Opus, 48 kHz, from BWE Studio
/MUSIC/<artist>/<album>/cover.png           128 x 128, 8-bit grey or RGB565-safe
/PLAYLISTS/<name>.m3u8                       UTF-8, paths RELATIVE to the playlist file, "/" separators
/DECKS/<deck>.tsv                            UTF-8: front<TAB>back<TAB>tags (optional). One card per line. "#" line = comment
/MOTE/state/<deck>.srs                        SM-2 state, written by the device (P3 owns the format)
/MOTE/config.json                            settings (P3 owns the format)
/MOTE/index.bin                              track index, rebuilt by the device or by P5 (P3 owns the format; P5 may skip it)
```
Files that are not Ogg Opus are ignored by the device. P5 checks with the Ogg page header ("OggS") and the "OpusHead" packet.

## 2. UI code shared by firmware and simulator (P3 owns, P5 uses)
- UI library: LVGL 9 (C), 128 x 128, RGB565 frame for the SSD1351.
- P3 puts all screens in an ESP-IDF component `components/mote_ui/` with no ESP-IDF calls inside it (only a small `mote_hal.h` interface: draw flush, input events, time, file read).
- P5 builds the same `mote_ui` with LVGL's SDL back end on the PC. Until P3 has code, P5 builds against a stub of `mote_hal.h` that P5 writes and P3 then adopts.
- Palette (from decisions): green on black. Main text #00FF00-class pure green, minor text dimmer green, amber alerts only. P3 defines exact RGB565 values in `mote_ui/theme.h`.

## 3. Board outline (P2 writes, P4 reads)
- P2 writes `02-case/board_outline.dxf` and `02-case/board_outline.json` (polygon in mm, origin at board lower-left, plus keep-outs: antenna, screw bosses, USB-C, jack, microSD hatch, cell area, wheel centre).
- Board: 4 layers, 1.0 mm FR-4 (needed for the mid-mount USB-C).

## 4. Netlist (P1 writes, P4 reads)
- P1 writes a SKiDL Python netlist and the KiCad netlist file `01-schematic/mote.net`, plus footprints that exist in the standard KiCad 9 libraries or in `01-schematic/lib/`.
- P1 writes `01-schematic/bom.csv`: ref, value, footprint, maker part, LCSC part, JLCPCB class (Basic/Extended/Standard-only), stock and date, price, consign (yes/no).

## 5. BLE phone remote (P3 device side, P7 phone side)
- One custom GATT service. P3 defines UUIDs and characteristics in `03-firmware/docs/ble-remote.md` (now playing text, play/pause/next/prev commands, volume). "Planned software. Not yet built."
