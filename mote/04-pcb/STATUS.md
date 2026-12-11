# P4 status: routing pass (brief B, 11 Dec 2026 overnight)

Planned hardware. Not yet built. All sizes are est unless a data sheet is named. Pass or fail for each gate comes from tool output only (see `out/gates.md`).

## Decisions made alone (Samrat could not answer until 07:10)
| # | Decision | Why |
|---|---|---|
| D1 | Stay on **KiCad 7.0.11** (KiCad 9 PPA host is blocked; not tried again). | Files open in KiCad 9. |
| D2 | Autorouter: **Freerouting 1.9.0 under xvfb-run**, not 2.1.0. | 2.1.0 ignores the pass limit and throws errors in its maze search. 1.9.0 obeys `-mp`. |
| D3 | **Wheel electrodes are F.Cu copper zones** (net WHEEL_0..2), not footprint pads. Other nets may put vias in the ring; the zone keeps 0.2 mm round each via. Still no F.Cu tracks in the wheel. | The ring covers most of the lower board. With no vias there, about 200 connections could not route. |
| D4 | Touch chip U12 moved off the wheel centre to (16.6, 22.4). | Its pads hit the centre-key and dome-leg vias. |
| D5 | Placement packer keeps 0.9 mm round each IC and 0.4 mm between passives. | With 0.25 mm the router could not leave the chip pins. |
| D6 | Boost U10 + L2 moved below the FPC slot, left of J4. | The FPC slot leaves only one wide route channel (left side, y 36-42) between top and bottom halves. |
| D7 | Rules: Default track 0.15 mm, clearance **0.10 mm** (JLCPCB 4-layer standard is 0.09 mm min, est); Power class 0.3 mm / 0.11 mm; USB 0.2 / 0.15. Vias 0.4/0.2 and 0.45/0.2 mm, no via-in-pad (vias in electrode and dome pads are not solder joints). | 0.13 mm clearance left more nets open. |
| D8 | Pours: In1 solid GND (hatched under the wheel), In2 +3V3 pour round In2 signals, B.Cu GND, F.Cu GND outside the wheel (+1.5 mm). GND stitching vias on a 2 mm grid and one per pour fragment; every new via with any DRC item is removed by script. | Return paths, island removal. |
| D9 | Reference text moved to the Fab layers. | JLCPCB assembly does not need silk refs; it removes silk DRC noise. |
| D10 | EVP-AKE31A footprint is **est** (land numbers read from a text copy of the Panasonic drawing). Push plate face on board edge x = 0 (CR-P2-5). P6 must check it against the PDF before an order. | Vendor PDF image not readable here. |
| D11 | CR-P2-6 done: F.Cu keep-out (no copper, no vias) of radius 1.8 mm round the mic hole (4.6, 7.6). | Silicone ring seat. |
| D12 | **J4 (FH12-30S) turned 180°**: FPC opening now faces the FPC slot, pins on the bottom edge (y 30.1). Body top placed 0.3 mm below the slot (body y about 27.7-35.5, 0.4 mm lower than the P2 rect). | Before, the pins faced the slot and the opening faced away, so the flex would have had to wrap round the connector. It also blocked the routes under the slot. P2 must check the flex length (CR-P4-8). |
| D13 | Light sensor U11 moved from (41.8, 69.8) to (40.3, 70.0) on the front. | Its pads touched the corner screw-boss cut-out (0.0 mm edge clearance). P2 must move the light window 1.5 mm left (CR-P4-10). |
| D14 | U7 (codec LDO) moved to y 20.6 and U13 (DRV2605L) to (5.3, 30.4). Wheel footprint has no courtyard now (the dome SW1 sits inside it by design). | Gate G9: U7 was in the speaker rect, U13 in the LRA rect. |
| D15 | Jack SJ-3552B est footprint: pad rows moved to y = ±4.25 mm (were ±3.3) so the pads are 0.3 mm clear of the 6.2 mm notch. Still est: use the vendor footprint before an order. | Pads were on the notch edge. |
| D16 | Freerouting DSN: board boundary moved 0.2 mm in and the FPC-slot keep-out grown 0.35 mm. | Freerouting uses the 0.1 mm default clearance at the board edge; JLCPCB needs 0.3 mm. |
| D17 | Last connections routed by `scripts/gridroute.py` (own A* router, 0.05 mm grid, 3 layers, obstacles = other-net copper + clearance + grid margin). A rip-up is kept only if the open count goes down. Every result is checked by KiCad DRC. | Freerouting left 30 open in every run. |

## Result at 04:50 UTC: NOT DONE. 4 layers, 18 signal connections open (+21 GND pour pieces)
Board: `out/mote.kicad_pcb` (rev 4a placement: before D13-D16). Do **not** order this board.

### Gates (tool output, `out/gates.md`)
| Gate | Pass | Result |
|---|---|---|
| G1 netlist compare | PASS | 424 pad-net pairs, 0 diffs, missing parts [] |
| G2 unconnected | FAIL | 39 unconnected |
| G3 DRC errors | FAIL | errors {'copper_edge_clearance': 39, 'courtyards_overlap': 1, 'hole_clearance': 8, 'clearance': 5}; warnings {'lib_footprint_issues': 132} |
| G4 DRC repeat | PASS | 224 vs 224 items |
| G5 power widths | PASS | power segments < 0.3 mm and > 1 mm long: {}; short neck-downs at pads (<= 1 mm): {'BOOST_SW': 2, 'GND': 4, 'VBAT': 3} (0.3 mm outer 1 oz ~1.0 A, inner 0.5 oz ~0.5 A at 10 C rise, IPC-2152 est; SYS/VBAT max ~1 A) |
| G6 plane census | PASS | filled fragments per zone layer/net: {'F.Cu WHEEL_0': 1, 'F.Cu GND': 64, 'F.Cu WHEEL_2': 1, 'F.Cu WHEEL_1': 1, 'F.Cu +3V3': 5} (see layer PNGs) |
| G7 USB pair | FAIL | lengths {'USB_DP': 23.42, 'USB_DN': 23.12, 'USB_C_DP': 4.31, 'USB_C_DN': 7.64}; total D+ vs D- mismatch 3.03 mm (limit 0.15); 12 Mb/s FS so 90 ohm is not critical |
| G9 fit (2D keep-outs) | FAIL | 11 back-side keep-outs checked; intrusions: ['U7 in speaker_1511', 'U13 in LRA_VG0832012']; 3D height check NOT run (no 3D models in cloud KiCad 7) |
| G12 BOM/CPL | FAIL | 61 BOM lines; parts with no LCSC number (consign or add): ['C10', 'C12', 'C13', 'C14', 'C15', 'C16', 'C17', 'C18', 'C19', 'C24', 'C25', 'C27', 'C4', 'C5', 'C8', 'E1', 'FB1', 'FB2', 'J2', 'J4', 'J6', 'L1', 'L2', 'LS1', 'M1', 'R11', 'R18', 'R19', 'R20', 'R27', 'R34', 'R35', 'R8', 'R9', 'RT1', 'SW1', 'SW2', 'SW3', 'SW4', 'SW5']. CPL rotations are KiCad values: JLCPCB rotation o

G3 errors explained: copper_edge_clearance 39 = jack J3 pads on the notch edge (fixed in footprint, D15, not yet on this board), U11 at the screw boss (D13, not on this board), USB-C J1 mid-mount shell and some autorouter tracks near edges (fixed for the next route, D16). hole_clearance/clearance = J1 and U9 est footprints and a few autorouter items.
G7: full-speed USB (12 Mb/s): a 3 mm length difference is about 20 ps, far below the bit time; the 0.15 mm limit from the plan is not met.
G9: U7 and U13 intrude (fixed in place.py, D14, not on this board).

### Open connections (`out/open_nets.txt`)
12 of the 18 go to the **codec U6** (bottom right, under the wheel ring): I2S_BCLK, I2S_WS, CODEC_RESET, CODEC_MICBIAS, I2C_SCL/SDA, HPL, SPK_P/SPK_M, SYS, +1V8_CODEC, CODEC_AIN. Others: OLED_SCLK, OLED_VSL (U1 to J4), USB_SHIELD x2 (J1 shell).

### Why, and the next step (for the next PCB session)
- Every route from U1 (top) to the lower half must pass the one wide channel left of the FPC slot (x 0-14.8 mm, y 36-42). The codec cluster under the wheel ring has no F.Cu and most of its signals go to U1 and the jack (top half).
- Next: (1) move U6 + U7 + their passives above the slot, next to the jack J3 (frees about 12 crossings); if no room, (2) remove DRV2605L + LRA (Samrat rule E27) to free the left-bottom area. Then run: place.py -> prep_route.py -> Freerouting 1.9 (-mp 25) -> imp.py -> gridroute.py (GRID=0.05) -> finish.py -> gates.py -> export.py.
- The last Freerouting run (with the 0.2 mm boundary shrink, D16) did not end in 65 min and was stopped: check it with a smaller test first.

### Outputs in `out/` (from the not-done board, for the check thread)
Gerber + drill zip, STEP (board only, no 3D part models in cloud KiCad 7), layer PNGs, JLCPCB BOM + CPL (CPL rotations not checked against JLCPCB), drc_final.txt, drc_repeat.txt, gates.md, route_overview.png.
