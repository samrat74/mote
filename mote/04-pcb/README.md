# 04-pcb: Mote main board (P4)

Status: first-pass placement only. Not routed. Planned hardware. Not yet built.

- `lib/Mote.pretty/`: the 13 custom footprints (`Mote:*`). Made by `scripts/gen_footprints.py`.
- `scripts/place.py`: builds `out/mote.kicad_pcb` from `../01-schematic/mote.net` and `../02-case/board_outline.json`.
- `out/place.png`: placement view from the front (back-side parts are mirrored).
- `out/drc_place.txt`: KiCad DRC report of the placement (routing not done, so "unconnected" is normal).

Rebuild (Ubuntu 24.04, KiCad 7 from apt, `pip install sexpdata`):

    python3 scripts/gen_footprints.py /usr/share/kicad/footprints lib/Mote.pretty
    python3 scripts/place.py ../01-schematic/mote.net ../02-case/board_outline.json out/mote.kicad_pcb

The board file opens in KiCad 7, 8 and 9. In KiCad, add `lib/Mote.pretty` as library "Mote".
