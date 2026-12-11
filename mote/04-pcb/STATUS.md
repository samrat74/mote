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

| D22 | J1 USB-C: the 4 est shell pads that lie off the board (in the mid-mount notch) are removed (`scripts/j1fix.py`). The vendor drawing host (sameskydevices.com) is blocked here. CR-P4-11. | 2 USB_SHIELD opens and 2 edge items had no fix on the est footprint. |
| D23 | GND pour islands joined: (a) stitching vias deep in each via-less pour fragment, clear of all other-net copper (`finish.py`); (b) new `gridroute.py` GNDSTUB=1 step: A* path (0.3 mm, else 0.25 mm) from a GND pad to the nearest GND via or to a new via on the In1 plane. | 27 of the 32 G2 items were GND pour fragments with no path to the GND plane. |
| D24 | `scripts/widen.py`: power segments > 1 mm long made 0.4 mm (SYS/VBAT/VBUS) or 0.3 mm (other power); DRC after; a segment that makes a DRC item is put back. | G5. |
| D25 | Gate command is the same as thread C: `gates.py <board> 01-schematic/mote.net <outdir>`. G2 counts **every** unconnected item (GND too). | Earlier reports gave only the signal subset. |

## Result at 05:30 UTC (round 3): NOT DONE. 4 layers, 11 unconnected items. Do not order.
Board: `out/mote.kicad_pcb` (rev 4c).

### Gates (tool output, `out/gates.md`)
| Gate | Pass | Result |
|---|---|---|
| Gate | Pass | Result |
| G1 netlist compare | PASS | 424 pad-net pairs, 0 diffs, missing parts [] |
| G2 unconnected | FAIL | 11 unconnected |
| G3 DRC errors | FAIL | errors {'copper_edge_clearance': 24, 'clearance': 17, 'hole_clearance': 7}; warnings {'lib_footprint_issues': 132} |
| G4 DRC repeat | PASS | 191 vs 191 items |
| G5 power widths | PASS | SYS/VBAT/VBUS segments < 0.4 mm and > 1 mm: {} (plan: >= 0.4 or pour); other power segments < 0.3 mm and > 1 mm long: {}; short neck-downs at pads (<= 1 mm): {'BOOST_SW': 2, 'GND': 27, 'SPK_M': 2, 'SPK_P': 2, 'SYS': 6, 'VBAT': 2, 'VBUS': 2} (0.3 mm outer 1 oz ~1.0 A, inner 0.5 oz ~0.5 A at 10 C rise, IPC-2152 est; SYS/VBAT max ~1 A) |
| G6 plane census | PASS | filled fragments per zone layer/net: {'F.Cu GND': 65, 'F.Cu WHEEL_1': 1, 'F.Cu WHEEL_2': 1, 'F.Cu WHEEL_0': 1, 'F.Cu +3V3': 4} (see layer PNGs) |
| G7 USB pair | FAIL | lengths {'USB_DP': 22.18, 'USB_DN': 18.84, 'USB_C_DP': 6.99, 'USB_C_DN': 10.81}; total D+ vs D- mismatch 0.48 mm (limit 0.15); 12 Mb/s FS so 90 ohm is not critical |
| G9 fit (2D keep-outs) | PASS | 11 back-side keep-outs checked; intrusions: none; 3D height check NOT run (no 3D models in cloud KiCad 7) |
| G12 BOM/CPL | PASS | 51 BOM lines; parts with no LCSC number (consign or add): []. CPL rotations are KiCad values: JLCPCB rotation offsets must be checked in their viewer (est) |

### Open (G2 = 11, `out/open_nets.txt`)
- Signals 3: CC1 (J1 A5 to R3), VBAT x2 at the fuel gauge U4 (C9, U4 pin 10). The grid router finds no path at 0.05 mm grid.
- GND 8: GND pads of R21, R13, U8, C38 (and 4 more pour pieces) have no free path to a GND via. Next: move these parts 0.3-0.5 mm, or a hand route.

### DRC errors (G3 = 48)
- copper_edge_clearance 24. **Cause found**: Freerouting routes with the DSN boundary, which keeps only the 0.1 mm wire clearance from the edge; the board rule is 0.3 mm. A shrunk boundary makes Freerouting hang (D21). Items: HP_L_JACK at the FPC slot ends, +3V3/HP_R_JACK/VBUS/USB_DP near the jack notch, 2 J1 shell PTH pads at the notch, 1 SD_CLK via at the top edge. Fix next: add DSN keepout strips 0.3 mm wide along the edge (in place of the shrink), re-run Freerouting.
- clearance 17: 14 are one USB_C_DN via at J1 (137.6, 138.9) against USB_C_DP tracks (USB class 0.15 mm). Others: HP_L_JACK, SD_SW_CT, 1 new GND stub at J6.
- hole_clearance 7: TOUCH_RESET track near the J6 NPTH holes (6), U9 NPTH vs its own GND pad (est footprint, 1).
- A REPAIR re-route of all named items made the signal opens worse (3 -> 10), so it was rejected.
- G7: D+/D- total mismatch 0.48 mm (limit 0.15). Full-speed 12 Mb/s: 0.48 mm is about 3 ps. Needs a short meander on USB_DP, or Samrat accepts in writing.

### Next step (next PCB session)
1. DSN edge keepout strips (0.3 mm) in `dsnfix.py`, then re-run Freerouting 1.9 (about 8 min) -> imp.py -> gridroute.py -> finish.py -> gridroute GNDSTUB=1 -> widen.py -> gates.py -> export.py.
2. Hand-fix in KiCad 9 what is left (USB_C_DN via at J1, TOUCH_RESET at J6, D+ meander).
3. Check J1 against the Same Sky drawing (CR-P4-11).

### Outputs in `out/` (board rev 4c, for the check thread)
Gerber + drill zip, STEP (board only), layer PNGs, JLCPCB BOM + CPL (no-part items left out; CPL rotations not checked against JLCPCB), drc_final.txt, drc_repeat.txt, gates.md, open_nets.txt, route_overview.png.
