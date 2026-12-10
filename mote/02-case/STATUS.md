# P2 case CAD: status (10 Dec 2026, about 23:30 GMT)

Concept render. Designed for IP67, not yet tested. All sizes are estimates (est).

## Done
- `layout.py`: shared parameters, part layout, board outline, packer check. Run `python layout.py .`
- `board_outline.json` and `board_outline.dxf` for P4 (origin board lower-left, seen from the front; layers Edge.Cuts, KEEPOUT_BACK, KEEPOUT_FRONT, SCREWS). Board 46.6 x 72.0 mm, 1.0 mm, 4 layers.
- `case.py`: parametric CadQuery model. Parts: front tub, back lid, microSD hatch. Three variants.
- `render.py`: PNG views. `png/board_layout.png` shows the parts plan.
- `step/` (parts + assembly per variant), `stl/`, `png/`. `packer-report.txt`.

| Variant | Outer W x L x T (mm) | Walls | Seal |
|---|---|---|---|
| A1_PETG | 54.2 x 79.6 x 16.1 | side 3.6, front 1.2, back 1.6 | 1.5 mm cord |
| SLA_sealed | 52.0 x 77.4 x 15.3 | side 2.5, front 1.0, back 1.0 | 1.0 mm cord |
| CNC_final | 52.0 x 77.4 x 15.3 | as SLA | 1.0 mm cord |

## Design (CR-4 cell 603450, 6.0 x 34 x 50 mm)
- Stack (back to front): lid, cell 6.5 mm slot on the lid, 0.2 gap, 3.6 mm parts zone, board 1.0, OLED 1.95, front wall.
- Small board-back parts (module, chips, LRA, connectors) sit over the cell. Speaker and microSD hatch sit in the bottom band (y < 18 mm), where there is no cell.
- USB-C and jack on the right wall. 3 side keys on the left wall. Mic port on the bottom wall. Speaker grille (7 holes) on the lid.
- 4 x M1.4 screws from the back into corner bosses, inside the seal. 0.5 mm recessed polycarbonate covers (4.0 mm) close the screw holes.
- O-ring cord groove in the tub rim face. The hatch has its own 1.0 mm cord groove, 1 screw and 1 hook tab.
- Wheel: solid 3.0 mm wall (CNC/SLA) over the electrodes, 0.8 mm flex skin and a nub over the centre-key dome, 0.3 mm finger ring.
- OLED: 28 x 28 window, 31 x 31 lens recess (0.5 mm PC lens). Light sensor under a 0.4 mm skin.

## Open faults
1. Antenna is only 1.5 mm (side) from the cell edge. R2.6 wants 15 mm. P4/P6 must judge. Fix options: smaller cell (503450) or +4-6 mm width.
2. A1 wheel wall is 3.2 mm (limit 3 mm). The breadboard touch test must prove it.
3. Case is 2 mm wider than V10 (cavity 47 mm) to give the antenna a strip beside the cell.
4. microSD sits 8 mm below the hatch. Use tweezers or a fingernail. Check at the A1 fit test.
5. Part envelopes not from final drawings: DM3CS socket, speaker height 3.5, jack body 14 x 6. P4 must check.
6. STEP is a concept. No draft angles, no tolerancing study, no FEA.

## Not done
- No physical test. No PCB 3D check (P4 does it with `board_outline.json`).
