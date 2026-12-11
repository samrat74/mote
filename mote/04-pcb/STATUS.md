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
| D18 | **Codec U6, LDOs U7 and U8 moved above the FPC slot**, left of the module (U6 at 12.0, 50.2). | 12 of the 18 open connections went to the codec under the wheel; this layout cut the opens to 5. |
| D19 | U5 TPS62840 footprint replaced by the check-thread fix (TI DLC0008B land). `gen_footprints.py` copies every file in `06-check/fixes` over the generated one. | Check thread C finding. |
| D20 | SYS, VBAT, VBUS routed in a 0.4 mm class (plan G5). Shorter neck-downs at fine-pitch pads are listed by G5. | Plan rule. |
| D21 | Freerouting boundary is NOT shrunk (SHRINK=0): with the shrink, Freerouting did not end in 65 min. Edge clearance is checked by DRC instead. | Tool limit. |

## Result at 05:30 UTC: NOT DONE. 4 layers, 5 connections open. Do not order.
Board: `out/mote.kicad_pcb` (rev 4b placement with all fixes D13-D20).

### Gates (tool output, `out/gates.md`)
| Gate | Pass | Result |
|---|---|---|
| G1 netlist compare | PASS | 424 pad-net pairs, 0 diffs, missing parts [] |
| G2 unconnected | FAIL | 32 unconnected |
| G3 DRC errors | FAIL | errors {'copper_edge_clearance': 24, 'clearance': 16, 'hole_clearance': 11}; warnings {'lib_footprint_issues': 132} |
| G4 DRC repeat | PASS | 215 vs 215 items |
| G5 power widths | FAIL | SYS/VBAT/VBUS segments < 0.4 mm and > 1 mm: {'SYS': 2} (plan: >= 0.4 or pour); other power segments < 0.3 mm and > 1 mm long: {'GND': 1}; short neck-downs at pads (<= 1 mm): {'BOOST_SW': 2, 'GND': 8, 'SPK_M': 2, 'SPK_P': 2, 'SYS': 6, 'VBAT': 2, 'VBUS': 2} (0.3 mm outer 1 oz ~1.0 A, inner 0.5 oz ~0.5 A at 10 C rise, IPC-2152 est; SYS/VBAT max ~1 A) |
| G6 plane census | PASS | filled fragments per zone layer/net: {'F.Cu GND': 58, 'F.Cu WHEEL_1': 1, 'F.Cu WHEEL_2': 1, 'F.Cu WHEEL_0': 1, 'F.Cu +3V3': 4} (see layer PNGs) |
| G7 USB pair | FAIL | lengths {'USB_DP': 22.18, 'USB_DN': 18.84, 'USB_C_DP': 6.99, 'USB_C_DN': 10.81}; total D+ vs D- mismatch 0.48 mm (limit 0.15); 12 Mb/s FS so 90 ohm is not critical |
| G9 fit (2D keep-outs) | PASS | 11 back-side keep-outs checked; intrusions: none; 3D height check NOT run (no 3D models in cloud KiCad 7) |
| G12 BOM/CPL | PASS | 50 BOM lines; parts with no LCSC number (consign or add): []. CPL rotations are KiCad values: JLCPCB rotation offsets must be checked in their viewer (est) |

### Open connections (`out/open_nets.txt`, GND pour pieces are also listed there)
- CC1: J1 A5 to R3.
- VBAT x2 at the fuel gauge U4 (C9 and U4 pin 10).
- USB_SHIELD x2: J1 shell pads at x 44.2 lie **inside the USB-C notch** (off the board). The est USB-C footprint is wrong for a mid-mount part: P6 must use the vendor footprint. These 2 can not close on this footprint.

### DRC errors still on the board (G3)
- clearance 16: USB_C_DP/DN items (USB class needs 0.15 mm; the grid router used 0.11 mm for them; script fixed after this board), 1 HP_L_JACK, 1 SD_SW_CT.
- copper_edge_clearance 24: Freerouting tracks near the FPC slot ends and the jack notch (HP_L_JACK, +3V3, VBUS), J1 shell pads in the notch.
- hole_clearance 11: TOUCH_RESET near J6 NPTH holes (script fixed after this board), J1 and U9 est footprints.
- G7: D+/D- total mismatch 0.48 mm (limit 0.15). Full-speed USB (12 Mb/s): not critical, but the plan limit is not met.
- `scripts/gridroute.py` REPAIR=1 mode (re-route every item named in a DRC item) ran but did not lower the counts yet: next session should debug it first.

### Next step (next PCB session)
1. Replace J1 USB-C est footprint with the vendor mid-mount footprint (fixes USB_SHIELD and J1 edge/hole items).
2. Re-run: place.py -> prep_route.py -> Freerouting 1.9 (HI=1 for the 0.4 mm class, -mp 15, about 8 min) -> imp.py -> gridroute.py (GRID=0.05) -> finish.py -> gates.py -> export.py.
3. Fix the remaining DRC items by hand in KiCad 9 (about 40 short segments) if the repair mode still fails.

### Outputs in `out/` (from the not-done board, for the check thread)
Gerber + drill zip, STEP (board only), layer PNGs, JLCPCB BOM + CPL (no-part items left out; CPL rotations not checked against JLCPCB), drc_final.txt, drc_repeat.txt, gates.md, open_nets.txt, route_overview.png.
