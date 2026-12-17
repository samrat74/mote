# Rev 4 (17 Dec 2026): 3D fit check done, case changed to suit the real connectors

Tool: `06-check/scripts/fit3d.py` (board STEP with parts + case parts + cell + OLED). Rev 4f board: **SLA_sealed PASS, A1_PETG PASS** (0 collisions). Control: with the old OLED gap the same check reports `J3 jack / OLED` 40 mm3, so it does catch the old fault.

| Fault found | Fix (`layout.py`, `case.py`) |
|---|---|
| The jack stands up to 1.28 mm past the board front, under the OLED. The gap was 0.05 mm. | `GAP_OLED` 1.55 mm. Case 1.5 mm thicker: **SLA/CNC 16.8 mm, A1 17.6 mm**. New part `oled_spacer`. |
| A thicker front wall would spoil the touch wheel. | 1.5 mm dish over the wheel. Wall there is still 3.0 mm (A1 3.2 mm, as before). |
| USB-C and jack openings were too small and off-centre. | Bores from the vendor panel drawings, on the real nose axes. |
| The noses stick 1.95 and 3.04 mm past the board, so the board could not go into a closed tub. | New part `connector_saddle`: push it on the noses, lower it in with the board, bond the joint. |
| Hatch hook overlapped the lid. | Hook slot moved to the hook height. |
| Light window was not over U11 (CR-P4-10). | Window at (41.4, 70.2). The OLED edge still covers about half of the sensor opening: expect less light, test it. |

- The board outline polygon did not change. Only the light sensor keep-out moved to where U11 is.
- Not in the check: tolerances, O-ring squeeze, flex bend, coax, glue. The speaker, LRA, keys, USB-C, jack and microSD are simple shapes from data sheet sizes.
- Open: CR-P4-8. The OLED flex path is now 1.5 mm longer (about 8 mm needed, est). The flex length is not checked: the seller page blocks automated reading. Measure the real OLED.
- The saddle joint is a new glued seal line. It needs its own leak test.

# Rev 3c (11 Dec 2026, afternoon): antenna moved away from the microSD socket (Samrat 16:24)

- Antenna now **Molex 206994-0100** (15.4 x 6.4 x 0.15 mm, 2.4/5 GHz monopole, side feed, u.FL, 100 mm cable; Molex PS/AS-2069940100). Pocket in the bottom wall inner face, **x 28.3-43.7, z 2.5-8.9** (cavity frame), feed at the right end.
- Why a new part: the 34.9 mm Molex 146153 fills the bottom wall, so it cannot clear the microSD socket in any position there. Other walls fail the cell rule (left 4 mm, right 8.5 mm, top 0.3 mm from the cell).
- Packer (tool output, all 3 variants): microSD **6.7 mm** (was 2.1), speaker 6.5 mm (same), cell 17.8 mm (> 12 mm), cable route 79 mm (100 mm cable). Antenna fault is gone. R2.6 target (15 mm from all metal) is still not met for microSD and speaker: no position in this case meets it. Test the range on the A1 print.
- Cost: free-space efficiency > 55 % at 2.4 GHz (Molex), smaller than the 146153. Est range loss 1-2 dB vs the big part in free space; the big part lost more (est) at 2.1 mm from a metal shell. Not measured.
- New PCB rule (CR-P2-8): copper keep-out strip at the board bottom edge under the antenna (board frame x 27.1-44.5, y 0-3.0, all layers, no pour). The antenna sits 2.4 mm below the board back face, so a GND pour over it detunes it.
- STEP/STL/PNG regenerated (case.py, render.py). Board outline polygon not changed.

# Rev 3b (11 Dec 2026, about 00:50 GMT): overnight brief A2

## Done in rev 3b
- FPC antenna pocket (E24, Molex 146153: 34.9 x 9.0 x 0.1 mm, Molex page): 0.3 mm pocket in the bottom wall inner face, x 6.5-41.4, z about 1.2-10.2 mm above the back face (below the board). Cell 18 mm away. Cable leaves at the right end and runs up the right strip on the lid (3 clip pairs) to the u.FL.
- CR-P4-2: OLED connector FH12-30S envelope 21.1 x 7.7 x 2.0 mm. LRA body moved to x 5-13, y 19-27 (cavity frame) to clear it.
- CR-P4-3: sealed mic channel. A block in the front zone presses a 0.5 mm die-cut silicone ring on the board front around the mic hole (cavity 4.8, 7.8). A 0.8 mm channel runs to the left wall. A Gore GAW348 vent sits in a 3.3 mm, 0.3 mm deep recess outside. The old bottom-wall mic hole is removed.
- E26 side keys (KEYS.md: Panasonic EVP-AKE31A, push plate at the board edge, 0.8 mm below the board back face): 2.4 mm bores in the left wall, 3 plungers (new STL/STEP parts `key_plunger_1..3`). Each plunger has a groove for a 1.5 x 0.5 mm O-ring (about 20 % squeeze) and a 3.0 mm flange in a 0.5 mm inner counterbore (stops it falling out). 0.15 mm free play to the plate. Cap stands 0.3 mm out of the wall.
- Board outline: NOT changed (same polygon as rev 3). Only keep-out data in board_outline.json changed (connector, LRA, keys, antenna).
- Solid checks: all tubs and lids valid; plunger/tub and tub/lid overlap = 0.

## Decisions made overnight (Samrat away; each is easy to change in layout.py)
1. Antenna cable: the route needs about 81 mm (est). 1461530050 has a 50 mm cable. Choice: use the 100 mm version (1461530100, est same body). Change request to P1/A1.
2. Antenna stays on the bottom wall although the microSD socket is 2.1 mm away (in plan). Most of the antenna is below the socket height. Test the range on the A1 print.
3. Plunger seal = O-ring in a bore (not a thin PETG web), because it works the same in PETG, resin and CNC.
4. Mic vent outside the wall (in a recess), because the channel is too thin for an inside vent.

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
| A1_PETG | 54.2 x 79.6 x 17.6 | side 3.6, front 1.2, back 1.6 | 1.5 mm cord |
| SLA_sealed | 52.0 x 77.4 x 16.8 | side 2.5, front 1.0, back 1.0 | 1.0 mm cord |
| CNC_final | 52.0 x 77.4 x 16.8 | as SLA | 1.0 mm cord |

## Design (CR-4 cell 603450, 6.0 x 34 x 50 mm)
- Stack (back to front): lid, cell 6.5 mm slot on the lid, 0.2 gap, 3.6 mm parts zone, board 1.0, 1.55 gap (jack), OLED 1.95, front wall.
- Small board-back parts (module, chips, LRA, connectors) sit over the cell. Speaker and microSD hatch sit in the bottom band (y < 18 mm), where there is no cell.
- USB-C and jack on the right wall. 3 side keys on the left wall. Mic port on the bottom wall. Speaker grille (7 holes) on the lid.
- 4 x M1.4 screws from the back into corner bosses, inside the seal. 0.5 mm recessed polycarbonate covers (4.0 mm) close the screw holes.
- O-ring cord groove in the tub rim face. The hatch has its own 1.0 mm cord groove, 1 screw and 1 hook tab.
- Wheel: solid 3.0 mm wall (CNC/SLA) over the electrodes, 0.8 mm flex skin and a nub over the centre-key dome, 0.3 mm finger ring.
- OLED: 28 x 28 window, 31 x 31 lens recess (0.5 mm PC lens). Light sensor under a 0.4 mm skin.

## Rev 3 (10 Dec, 23:55 GMT): WROOM-1U + FPC antenna (Samrat's choice)
- Module = WROOM-1U, envelope 19.2 x 19.2 at cavity x 21.3, y 49.8 (P4 values). Board antenna cut-away removed (board outline changed).
- 2.4 GHz FPC antenna (part TBD, placeholder 35 x 8 mm) on the inside of the bottom wall, x 6-41, z 2.6-10.6. Cell is 18 mm away. microSD socket is 2.1 mm away (fault), speaker 6.5 mm (moved up to y 6.8).
- u.FL plug must stay outside the cell (x >= 38.7). Cell slot is now 34.5 mm wide (cell 34.0).
- Coax route on the lid in the right strip (x 43.5), 3 pairs of clips. In JSON as `coax_route`.

## Rev 2 (10 Dec, 23:45 GMT), P4 CR-P4-1
- Jack moved up the right wall (y 41-47 mm), between USB-C (y 28-39.7) and module (y 50.3-68.3). No notch cuts into the wheel now (packer checks this).
- Light sensor moved to the top-right (front, x 41 y 69).
- Jack is 3.3 mm from the antenna zone (new fault, see 1).

## Open faults
1. FPC antenna is 2.1 mm from the microSD socket (metal shell). Choose a short FPC antenna and test range on the A1 prototype.
2. A1 wheel wall is 3.2 mm (limit 3 mm). The breadboard touch test must prove it.
3. Case is 2 mm wider than V10 (cavity 47 mm) to give the antenna a strip beside the cell.
4. microSD sits 8 mm below the hatch. Use tweezers or a fingernail. Check at the A1 fit test.
5. Part envelopes not from final drawings: DM3CS socket, speaker height 3.5, jack body 14 x 6. P4 must check.
6. STEP is a concept. No draft angles, no tolerancing study, no FEA.

## Not done
- No physical test. No PCB 3D check (P4 does it with `board_outline.json`).

## Paused (10 Dec 2026, 23:41 GMT), at Samrat's request
Rev 3 (FPC antenna) is complete and saved. Nothing is half done.
Next steps when work starts again:
1. (Done in rev 3b.)
2. Check the real drawings: Hirose DM3CS-SF, 1511 speaker height, SJ-3552B jack body, WROOM-1U u.FL position.
3. Re-run the packer after P4 places the parts (use P4's placement file).
4. If the antenna is too close to the microSD socket, try a shorter antenna on the right part of the bottom wall.
5. A1 fit-test print: front tub + lid in PETG; check the wheel touch through 3.2 mm and the hatch access.
