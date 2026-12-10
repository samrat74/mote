# P5: PC library tool and UI simulator

## Library tool ("Copy to Mote")
Needs Python 3 and Pillow (`pip install pillow`). Works on Windows.
```
python -m mote_tool check  <BWE output folder>
python -m mote_tool copy   <BWE output folder> E:\  [--dry-run]
```
- Checks each `.opus` file: "OggS" page and "OpusHead" packet. Other files are skipped and listed.
- Writes the card layout from `00-requirements/interfaces.md` section 1: `MUSIC/<artist>/<album>/<nn> <title>.opus`, `cover.png` (128 x 128), `PLAYLISTS/<artist> - <album>.m3u8` (relative paths, "/" only), empty `DECKS/` and `MOTE/state/`.
- Never deletes. Skips files that are already on the card (same size).
- Not done: `index.bin` (P3 owns the format; the device can rebuild it). Tags are read from folder and file names only.
- Tests: `python -m pytest tests` (5 pass).

## UI simulator
`sh sim/run_sim.sh` builds LVGL 9.2.2 (software draw, 128 x 128 RGB565) and saves PNG screenshots to `screenshots/`. Needs gcc, cmake, git, Pillow.
- `sim/mote_hal.h`: STUB of the HAL. P3 may adopt it.
- `sim/ui/`: DEMO screens with fixed demo data (home, player, flashcard front/back, settings, low battery). When P3 has `components/mote_ui/`, point `CMakeLists.txt` at that folder and delete `sim/ui/`.
- Live SDL window: not built (no SDL2 in the cloud computer). The headless build uses the same flush path. Add an SDL driver in `main_headless.c` on a PC.
- Screenshots are of a PC render. Planned software. Not yet built on the device. Colours are on-screen RGB, not the real OLED.
