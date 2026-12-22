# Rev 4h and rev 4i (PC, 22 Dec 2026): done, NOT ordered. Use these, not rev 4f and 4g
Rev 4h = rev 4f, rev 4i = rev 4g, each with the power parts close to their chips and a wide battery minus track. Same parts, same footprints, same netlist, same USB pair. 50 parts moved, U10 turned by 180 degrees; all other chips, connectors and keys stayed.
Both boards: G1, G2 (0 unconnected), G4-G9, G12, G13 PASS. G3 = FAIL only on J3 pads 1-6 (0.21 to 0.25 mm, see D55; 0.20 mm on rev 4f/4g). kicad-cli gives the same result. G11: fp_table.py PASS for J1 (both types), J3, J5, SW2-SW4, U9, and the pads on both boards are the same as on rev 4f/4g, but for J3 (D55). `fit3d.py` PASS for SLA and A1 on both boards. G10 = order day. After the free JLCPCB check: D57 to D61 (mask at U9, silkscreen, files with v3 in the name).

| # | Decision | Why |
|---|---|---|
| D50 | New `scripts/decouple.py`: moves coils and capacitors to their chip pin (simulated annealing, 28 pairs with a limit) and takes out the tracks in the way. New gate **G13** checks the 28 distances. | No gate checked this. Before: rev 4f 4 of 28, now 28 of 28. The limits (3 mm for converters and charger, 4-8 mm for the rest) are my choice: TI only says "as close as possible". |
| D51 | G5 also checks the battery minus path J2.3 to R8.1: >= 0.4 mm outside, 0.8 mm inside, all the way. The gauge U4 has a sense track of its own to R8. SPK_P_OUT and SPK_M_OUT count as power nets (>= 0.3 mm). | All battery current goes through this track. It was 0.10-0.15 mm wide on every older board. Before: rev 4f FAIL. Now PASS. |
| D52 | U10 turned by 180 degrees. | Its switch pin now looks at coil L2 (direct track, no via) and the feedback pin looks away from it. **Check the U10 rotation in the JLCPCB viewer: pin 1 is now top left** (`pin1_check.csv`). |
| D53 | pfroute.py: `PAIRS=1` routes converter pins first and gives each capacitor its own GND via. Power tracks are as wide as there is room for. Bug fixed: a track that only runs over a pad did not count as joined, so the router said "no path" (BAT_N at U4). | Rev 4h/4i commands: decouple.py (seed 90), then `PAIRS=1 WIDE=VBUS,SYS,VBAT` pfroute.py 840 s, then prune.py. Router results depend on time and load: the same seed can give another board. |
| D54 | Reverse battery: **no protection on the board** (netlist: J2.1 goes straight to U3.2, U4.6, U4.10). No part added. | Samrat decides: `06-check/ORDER-PACK.md` section 2 item 12. |
| D55 | 22 Dec, second step, asked by Samrat before the online check: J3 slots on rev 4h/4i moved away from the cut-out and made 0.50 mm wide (was 0.40), wider to the outside only. Pad to cut-out: 0.25 mm (pins 1, 5, 6) and 0.21 mm (pins 2, 3, 4), was 0.20. One HP_L_JACK track moved at pad 3. Same place in the CPL. | The jack legs fix the slot: inner slot side to cut-out = pad gap + copper ring (JLCPCB minimum 0.15). Our rule of 0.30 mm is not possible with this jack: the leg would touch the slot side. The rule and the gate stay as they are, so G3 still says FAIL. JLCPCB gives two minimum slot widths (0.35 multilayer table, 0.50 order guide): 0.50 passes both. |
| D56 | New `06-check/scripts/jlc_limits.py`: DRC of a copy against the limits that JLCPCB publishes, one rule at a time, each with a control run that must find items. PASS on rev 4h and 4i. | To find problems before the online check. It does not check silkscreen and solder mask (see D57), or the assembly. It also does not see a hole and a pad of the same part. |
| D57 | 22 Dec, after the free JLCPCB check of rev 4h (report: 1 fault, 6 points to look at). New `06-check/scripts/mask_silk.py` measures the mask, the copper round holes without metal and the silkscreen from the board. It gives the same values as the report, on rev 4h and also on 4i. | KiCad DRC did not find these items, also with a mask limit of 0.09 mm. |
| D58 | U9 on rev 4h/4i and in `fp_j1_j3_u9.py`: mask openings equal to the pads (were 0.05 mm larger on each side); inner edge of the ring R0.61 (was R0.58). Opening to the nearest other track: 0.055 mm before, 0.105 mm now (JLCPCB minimum 0.09). Sound hole to ring: 0.18 mm before, 0.21 mm now (minimum 0.20). No track moved; the only copper change on both boards is this ring edge. | Infineon v1.01 Fig. 13 gives pads 0.75 x 0.45 and permits changes for the board maker's rules. The stencil ring starts at R0.6, so no useful solder area is lost. |
| D59 | Silkscreen on both boards (`04-pcb/scripts/silk_jlc.py`): all lines 0.15 mm (were 0.10 and 0.12), 0.155 mm or more from mask openings and holes. The two short lines of 68 small parts are deleted (they had less than 0.3 mm left). Rings of 22 test points are larger; pin 1 marks of U1 and U3 moved 0.04 and 0.06 mm. All pin 1 marks stay. | JLCPCB minimum is 0.15 mm for both. No electrical effect. |
| D60 | SW2-SW4 holes: **not changed**. The 6 holes of 0.60 mm without metal stay inside their solder land, as in the Panasonic drawing. JLCPCB removes about 0.2 mm of copper round such a hole; about 0.65 of the 1.02 mm2 land then stays (calculated). | A plated hole needs a wider ring, so tracks and a via must move, and it can pull solder away from the joint. The order remark tells JLCPCB what to do (`06-check/ORDER-PACK.md` section 4). `mask_silk.py` shows these 6 items as FAIL on purpose. |
| D61 | Holes that the JLCPCB tool showed as plated: the files are correct (10 holes in `mote-NPTH.drl`, marked NonPlated, in a file of its own as the JLCPCB guide for KiCad 9 says). `export.py` no longer puts the two drill map drawings in the zip. | The guide does not ask for the maps, and a drawing of all holes can confuse a tool. Not proved that this was the cause: look at the 10 holes in the production file. |
| D62 | 22 Dec, after the JLCPCB placement picture of rev 4h: `order_files.py` had 9 wrong rotations (J5, U2-U6, U9-U11). Now the angle belongs to the part number (`PART`), not to the package. The CPL uses the zero point of the Gerber files (X, -Y of KiCad). Output for both boards was byte for byte the same as the tested v4 file. | The public export tool has one offset per package, but JLCPCB has one zero angle per part: U2 and U14 are both SOT-23-6 and differ by 90 degrees. With another zero point JLCPCB offers to align the parts, and that also turns some of them. |
| D63 | SW2-SW4: 270 (was 180). J1 on rev 4i: 90 (was 270). J1 (270) and J3 (0) on rev 4h stay. The CPL files have v5 in the name. | JLCPCB has no picture of these parts. Its rule: zero = the part in its tape, holes on the left (PCB Assembly FAQ part 2). In the tapes (Same Sky, GCT and Panasonic drawings) the opening or button then looks: UJ20 down, SJ-3552B left, USB4730 up, EVP-AK up. The tested angles of U7, U8 and U14 follow this rule. **Not tested at JLCPCB.** Their pads fit in one direction only. |

| Chip | Part | Rev 4f/4g (mm, pad to pad) | Rev 4h/4i |
|---|---|---|---|
| U5 (+3V3 buck) | L1 coil / C11 output | 15.2 / 20.2 | 2.0 / 2.1 |
| U3 (charger) | C5 VBUS / C6 SYS / C7 VBAT | 17.4 / 13.0 / 10.6 | 1.1 / 1.6 / 1.7 |
| U10 (+13V boost) | L2 coil / C28 input / C27 output | 4.2 / 21.3 / 19.9 | 2.9 / 2.3 / 2.4 |
| U6 codec | C16 / C17 speaker supply | 15.7 / 17.0 | 2.6 / 3.2 |
| U1 ESP32 module | C2 / C3 | 18.9 / 29.6 | 4.9 / 3.5 |

Warnings that stay (DRC shows 0 unconnected): via_dangling 3 on rev 4h (CC1, WHEEL_0, WHEEL_2) and 2 on rev 4i (SD_CLK, WHEEL_0), track_dangling 1 of 2 on rev 4h (VBAT, In2, at 116.45, 125.30): needed, a connection opens without them. The other track_dangling items are VBAT pieces of 0.05 mm at 114.97, 128.83 (safe). lib_footprint_issues 2, as on rev 4f/4g.

# Boards rev 4f and rev 4g (PC, 17 Dec 2026): done, NOT ordered, replaced by rev 4h and 4i
Both boards: G1, G2 (0 unconnected), G4-G9, G12 PASS. G3 = FAIL only on J3 pads 1-6, copper 0.20 mm from the cut-out (our rule 0.30, JLCPCB limit 0.20). 3D fit (`06-check/scripts/fit3d.py`) PASS for SLA and A1. G10 = order day. **Rev 4d and 4e have no plated slots in J3 (jack stands about 0.5 mm high): do not order them.**

| # | Decision | Why |
|---|---|---|
| D43 | Rev 4f: J1 pads shorter, J1 notch corners R0.5, same parts. | JLCPCB wants 0.2 mm copper to a routed edge, and its smallest non-plated slot is 1.0 mm. Samrat chose "Shorter pads + new USB-C". |
| D44 | J3 pads get the vendor's plated slots, 1.30 x 0.40 mm, 0.20 mm from the cut-out. | The vendor drawing has legs that go into the board. Found on rev 4f; rev 4d/4e lack them. |
| D45 | Case 1.5 mm thicker, new `connector_saddle` and `oled_spacer`. Details: `02-case/STATUS.md` rev 4. | The 3D check found the jack under the OLED. |
| D46 | Rev 4g: J1 = GCT USB4730-GF-A-KIT, no J1 cut-out. B.Cu rule area `J1_SHELL`: no tracks or vias under the metal shell. Run the tools with `MOTE_USB=4730`, `mote_rev4g.net`, `bom_rev4g.csv`. | Backup if JLCPCB refuses a mid-mount USB-C. Approved for rev 4g only. |
| D47 | CPL: bottom side = 180 - angle, offset per package, position = middle of the pads. `pin1_check.csv` lists where pin 1 must be. | Both public JLCPCB export tools do this. The old file had plain KiCad angles, so the bottom parts were wrong. Not checked in the JLCPCB viewer. |
| D48 | 22 Dec: G5 in gates.py now also checks the F1 rule: SYS/VBAT/VBUS on In1/In2 >= 0.8 mm, a narrow run may be 1 mm long in total. | The plan asked for this rule, but the script did not have it. Before: FAIL on both boards (0.4 mm wide; SYS 48.8, VBAT 31.9, VBUS 34.5 mm on In2). After D49: PASS. |
| D49 | 22 Dec: In2 power tracks of rev 4f and 4g are 0.8 mm wide (`WIDE=VBUS,SYS,VBAT` in pfroute.py, then prune.py). The signals in the way were routed again. No part moved, USB pair not changed. `prune.py` now also cuts a loose track end back to the last joint. | D48. Rev 4e not changed: it is not for order. |

Warnings that stay on both boards (safe): via_dangling 1 (SD_D0 at 116.55, 164.25: the via is not used on one side), track_dangling 2 (VBAT on In2 at 114.98, 128.83 and, on rev 4f, 119.69, 132.95: ends that lie in or next to wider VBAT copper; DRC shows 0 unconnected), lib_footprint_issues 2 (J1, J3: the `Mote` library is not in the KiCad table on this PC).

**Found 22 Dec, fixed on rev 4h/4i (D50): some power parts are far from their chip.** TI asks for these parts to be close to the chip.

| Chip | Part | Distance (pad to pad, mm) |
|---|---|---|
| U5 TPS62840 (+3V3 buck) | L1 coil | 15.2 (BUCK_SW track 19.2 mm) |
| U5 | C2 22 uF output | 10.0 (C29 1 uF: 7.4) |
| U3 BQ25186 (charger) | C5 on VBUS / C7 on VBAT | 17.4 / 10.6 |
| U10 TPS61046 (+13V boost) | nearest SYS capacitor (C17) | 18.5 |
| U6 codec, speaker supply | nearest SYS capacitor (C32) | 11.5 |

# Rev 4e (PC, KiCad 9.0.8, 11 Dec 2026)
## Script changes for KiCad 9 (no gate or rule made weaker)
- `EDA_UNITS_MILLIMETRES` -> `EDA_UNITS_MM` (name removed in KiCad 9) in gates.py, drc.py, finish.py, gridroute.py, widen.py.
- gates.py DRC regex: KiCad 9 writes `Rule: ...; error`, not `Severity: error`. The old regex matched 0 items and gave a false PASS on G2/G3/G4. New regex reads both formats.
- `import wx; wx.DisableAsserts()` in the same 5 scripts: in KiCad 9, WriteDRCReport can open a modal wxDateTime assert dialog that blocks a run.
- kicad-cli 9 has no `--refill-zones`. gates.py fills zones before DRC, kicad-cli does not.

## Step 0: baseline (gates.py, KiCad 9.0.8)
```
PASS G1 netlist compare: 430 pad-net pairs, 0 diffs, missing parts []
FAIL G2 unconnected: 18 unconnected
FAIL G3 DRC errors: errors {'items_not_allowed': 18, 'copper_edge_clearance': 15}; warnings {'via_dangling': 4, 'silk_over_copper': 2, 'silk_overlap': 4}
PASS G4 DRC repeat: 61 vs 61 items
PASS G5 power widths: SYS/VBAT/VBUS segments < 0.4 mm and > 1 mm: {}; other power segments < 0.3 mm and > 1 mm long: {}
PASS G6 plane census: {'F.Cu GND': 57, 'F.Cu WHEEL_2': 1, 'F.Cu WHEEL_1': 1, 'F.Cu WHEEL_0': 1, 'F.Cu +3V3': 6}
FAIL G7 USB pair: lengths {'USB_DP': 26.19, 'USB_DN': 21.45, 'USB_C_DP': 5.51, 'USB_C_DN': 8.79}; total D+ vs D- mismatch 1.46 mm (limit 0.15)
PASS G9 fit (2D keep-outs): 11 back-side keep-outs checked; intrusions: none
PASS G12 BOM/CPL: 52 BOM lines; parts with no LCSC number (consign or add): []
```
order_files.py: `PASS G12 (P6 rule): 52 BOM lines, 107 JLCPCB-placed parts, missing LCSC/consign: none`
kicad-cli DRC (`--severity-error`, no refill): 9 copper_edge_clearance, 18 items_not_allowed, 18 unconnected_items.
- G3 15 vs 9: the KiCad 9 report lists each of the 6 OLED_MOSI/OLED_RES edge tracks two times (one time for each Edge.Cuts segment). kicad-cli counts them one time. Same 9 items as in KiCad 7: 6 OLED tracks + 2 J1 S1 + 1 J3 pad 5.
- KiCad 9 does not report the old U9 hole_clearance (KiCad 7: 1). U9 is still in the footprint check.
- Warnings (new in KiCad 9, not in KiCad 7): via_dangling 4, silk_over_copper 2, silk_overlap 4. Explain or fix them before "order ready".

# Rev 4e prep (11 Dec 2026, cloud, about 17:00 UK): start board for the PC KiCad 9 session
- `rev4e/mote.kicad_pcb` = rev 4d + `scripts/add_f1.py`: R42, R43, C41 (F1 fast charge, CR-11) placed on free back-side spots (no copper under them), **not routed**; net IO3_SPARE renamed CC_SENSE; rule area ANT_KEEPOUT (CR-P2-8, all copper layers). No other change. Rev 4d in `out/` is unchanged.
- Gates on rev 4e (KiCad 7.0.11, `rev4e/gates/gates.md`): G1 PASS, G2 FAIL 18 (9 old + 9 new), G3 FAIL 28 (10 old + 18 ANT_KEEPOUT items), G4 PASS, G5 PASS, G6 PASS, G7 FAIL 1.46 mm, G9 PASS (2D), G12 PASS.
- Plan for the PC session: `plans/pc-kicad9-session-plan.md`.

## Step 1: footprint checks (G11), in progress
Tool: `06-check/scripts/fp_table.py` (new; pad-by-pad compare, tol 0.05 mm; self-test `test_fp_table.py`: ALL TESTS PASS). Vendor values: `06-check/footprint-drawings/*.csv`. Table: `06-check/FOOTPRINT-CHECK.md`.
```
SameSky_UJ20-C-H-G-MSMT-P16-67: FAIL (22 pads)
```
- J1 source: Same Sky UJ20-C-H-G-MSMT-1A-P16-TR-67 datasheet 11/03/2025 p3, read from the PDF vector paths (scale 24.07 pt/mm, checked on the 12.77, 11.49, 9.72, 5.85 dims).
- Vendor land: 12 signal pads 1.08 long (wide 0.53, narrow 0.30), pad row from 5.85 to 6.93 mm in from the PCB edge, pad edge on the notch line. Notch 9.72 wide x 5.85 deep with corner reliefs (board now: 11.94 x 6.3). 4 PTH slots 0.65 x 1.20 at x +/-5.745, 1.05 and 2.75 mm in from the edge (est footprint: +/-4.32; D22 removed 2 of them). Shell copper 1.525 x 3.50 per side, out to the notch wall. No NPTH pegs.
- Not yet: J3, U9.

### J5 + SW2-SW4 (cloud, 11 Dec 2026 ~21:30 UK): FIXED, tool PASS
Vendor PDFs (from Samrat): `06-check/footprint-drawings/ref/Hirose_DM3CS-SF_CL0609-0032-3-00.pdf` (md5 bf787b9a), `ref/Panasonic_EVP-AK_ANCTB22E.pdf` (md5 f101232c). Values read from the PDF vector paths (pdfplumber; J5 11.338 pt/mm, SW 19.127 pt/mm, checked on the 1.1 pitch, 7.7, 2.7, 1.1, 3.7 dims) into `06-check/footprint-drawings/J5_SW_vendor.csv`.
```
before (est footprints): Hirose_DM3CS-SF: FAIL (17 pads)   Panasonic_EVP-AKE31A: FAIL (12 pads)
after  (fp_j5_sw.py):    Hirose_DM3CS-SF: PASS             Panasonic_EVP-AKE31A: PASS
test_fp_table.py: ALL TESTS PASS (10 tests, 5 new)
```
- New source `scripts/fp_j5_sw.py` (gen_footprints.py calls it; the old est blocks are removed). Lib files in `lib/Mote.pretty` are made by it.
- fp_table.py now also checks: custom pads (bbox of the polygons), paste-only pads (CSV column `layer` = cu / paste / np / keepout; no cross-match), keep-out rule areas (pseudo pad `KEEPOUT`, must be a rectangle). Tolerance stays 0.05 mm.
- **J5 keep-out (Hirose note 4, "no patterns in the hatched area") is now in the footprint**: 3 rule areas on the mounting-side copper (no tracks, vias, pads, pour): J5_NOPAT_MAIN 8.8 x 2.5 under the card, J5_NOPAT_L / _R 0.6 x 3.8 next to the GND(1)/GND(4) lands. Tool: 3 KEEPOUT rows PASS.
- J5 land: 8 contacts 0.7 x 2.0 at P1.1 (was 0.7 x 1.4, row 0.75 mm off); GND lands 1.0 x 2.6 / 1.5 x 2.6 / 2.7 x 1.4 / 1.2 x 1.2; one detect land 2.7 x 1.4. Origin stays at the body centre, contact row at -y (same as rev 4e), so the board position keeps its meaning. **The pads moved: J5 tracks in rev 4e no longer meet the pads; re-route J5 nets.**
- J5 pad 10 = GND(3) land (net GND, the switch's GND side); pad 9 = detect land. Netlist unchanged (G1 needs no new netlist).
- **J5 detect polarity was wrong.** Hirose p1 note 2: switch OPEN with no card, CLOSED to GND with a card. With R33 pull-up: SD_CD **LOW = card in**. Fixed: firmware `drv_sd.c` (== 0), board.h, drv_sd.h, 03-firmware/STATUS.md, CR-P4-6, mote_skidl.py comment. Firmware not rebuilt here (1-line change).
- J5 card sticks out 1.35 mm past the body (contact side, -y) at the lock position: F.Fab outline added. Check it in G9 against 02-case.
- SW2-SW4 land: A/A' 1.1 x 0.7 at ±1.4; NEW centre land 1.1 x 1.4 (no net); 2 L-shaped bracket lands (custom pads, R0.4 round the hole); 2 NPTH d0.60 (vendor d0.55 +0.1/-0) at 1.5 mm from the plate face (was 0.6); vendor stencil apertures as F.Paste-only pads (bigger than the land, as Panasonic draws). Copper is >= 0.55 mm from the plate face (edge rule 0.3 mm). **Pads moved: re-route KEY_S1-S3 and their GND.**
- Courtyards grew (J5 15.1 x 14.9, SW 4.1 x 5.94): check courtyard DRC items on the PC.

## Step 2: footprints G11 (PC, 11 Dec 2026): tool PASS
```
fp_table.py 04-pcb/lib/Mote.pretty 06-check/FOOTPRINT-CHECK.md <J1,J3,J5,SW,U9> --drawing J1_UJ20.csv --drawing J3_U9_vendor.csv --drawing J5_SW_vendor.csv
SameSky_UJ20-C-H-G-MSMT-P16-67: PASS
SameSky_SJ-3552B-MSMT-TR-67: PASS
Hirose_DM3CS-SF: PASS
Panasonic_EVP-AKE31A: PASS
Infineon_LLGA-5_4x3mm: PASS          (exit 0)
test_fp_table.py: ALL TESTS PASS (13 tests)   test_fp_j1_j3_u9.py: ALL TESTS PASS   test_upd_fp.py: ALL TESTS PASS
```
- New `scripts/fp_j1_j3_u9.py` (gen_footprints.py calls it; old copy/est blocks removed): J1, J3, U9 = vendor land exactly. Vendor rows: `06-check/footprint-drawings/J1_UJ20.csv` (+4 shell-copper rows), `J3_U9_vendor.csv` (new). PDFs in `06-check/footprint-drawings/ref/`.
- New `scripts/upd_fp.py`: replaces footprints from the lib (keeps place, side, nets), deletes other-net copper within 0.10 mm of a new pad and dangling copper. `REF@x;y;rot` only moves a part, same cleanup.
- **Gate-tool bug fix (fp_table.py): oval drills were not compared.** The parser read only a round drill, so a slot gave no drill value and the drill column was not checked. Now an oval drill gives the slot width (smaller size). Test `test_oval_drill`.
```
before (821b24a): | S1 | thru_hole | -5.745 | 2.475 | 1.000 x 1.550 |       | -5.745 | 2.475 |  | 0.650 | 0.000 | PASS |
after:            | S1 | thru_hole | -5.745 | 2.475 | 1.000 x 1.550 | 0.650 | -5.745 | 2.475 |  | 0.650 | 0.000 | PASS |
```
- fp_table.py extensions (no tolerance change, still 0.05 mm): gr_circle primitives in custom pads (U9 ring); `--drawing` can be given more than one time; a custom NPTH pad with copper gives two rows (np hole + cu land).
- SW2-SW4: Panasonic ANCTB22E p3 puts the d0.55 hole **inside** the bracket land. The footprint had the land and the hole as 2 pads, so KiCad gave hole_clearance 0.0 and solder_mask_bridge (land vs own hole, 6 + 6 items). Now one NPTH custom pad (hole + L land), same copper as the drawing. DRC still checks all other items (D29).

## Step 3: J1 / J3 notches and case (PC, 11 Dec 2026)
- `02-case/layout.py`: USB_NOTCH = vendor 9.72 x 6.05 deep (5.85 from the board edge + 0.2 inset) with R0.25 relief circles on the inner corners; JACK_NOTCH = vendor 8.30 x 13.10 with R0.50 inner corners. New `notch()` makes both. USB part y 28.0 -> 26.0 (J1 2.0 mm lower, D27).
- `layout.py .` -> `packer-report.txt`: SLA_sealed and CNC_final FAULTS: none; A1_PETG FAULT "wheel wall 3.20 mm > 3 mm" (old, not changed by this step). Free board-back area 1963 -> 1937 mm2.
- `case.py step`, `render.py png`: STEP/STL/PNG made again. The case wall openings come from the layout.py part rects (USB slot moves with J1).
- New `scripts/edge.py`: Edge.Cuts from `board_outline.json`; place.py uses it (old code moved, not copied). Run on rev4e.
- **G10 (DFM) note:** the J1 relief circles are R0.25: JLCPCB must route them with a 0.5 mm or smaller mill, or they must be drilled. Check on 16 Jan.

## Step 4: routing (PC, 11 Dec 2026 ~22:50 UK): PAUSED, not done
- TP9 y 106.60 -> 105.95, TP15 115.46 -> 115.05, TP32 132.04 -> 132.35, R16 123.05 -> 123.30 (upd_fp.py `REF@x;y;rot`). DRC after: courtyards_overlap 0 (was 4).
- DRC now (drc.py, rev4e): errors items_not_allowed 23, clearance 2, hole_clearance 5, copper_edge_clearance 223; unconnected 69. Not routed yet.
- `gridroute.py`: board and footprint rule areas (ANT_KEEPOUT, J5_NOPAT_*, wheel, mic) are now obstacles for tracks and vias (before: only the hard-coded wheel and mic). This makes the router stricter, not weaker.
- gridroute needs matplotlib + scipy: they are not in the KiCad 9 python. Install them with pip --target into a scratch folder (see plans/rev4e-finish-plan.md).
- Test run (REPAIR=1 GRID=0.05): repair parked 76 DRC-named items; strict round 0: 72 open, round 1: 26 open. Stopped by request (pause). No routed board kept.
- New `scripts/tune.py` (worker) + `test_tune.py`: one length bump on a net for G7. ALL TESTS PASS. Not run on rev4e yet.
- 12 Dec: routing runs (DRC unconnected): gridroute 29 -> 28, Freerouting -mp 15: 26, viamerge: 26 (hole_to_hole 0), REPAIR on it: 49 (rejected), Freerouting -mp 30 on that: 35 (rejected), GNDSTUB: 25 (joined 1 of 7 GND fragments), prune: **23**.
- rev4e/mote.kicad_pcb = that board. DRC (rev4e/drc-step4.txt): unconnected 23, track_dangling 9, hole_clearance 3, copper_edge_clearance 40 (mostly J1, D28/exception 1; real: OLED_MOSI, OLED_RES on B.Cu), silk_over_copper 2, silk_overlap 4. via_dangling 0, hole_to_hole 0, clearance 0, items_not_allowed 0.
- GND islands GNDSTUB could not join: J1:A12, J1:A1, U8:2, R12:2, SW3:2, R14:2. Other opens: VBAT, USB_C_DN, CC1, WHEEL_1, SYS, SPK_P_OUT and others (see drc-step4.txt).
- NEXT (after 14 Dec): hand-route the 23 opens and fix hole_clearance 3 in KiCad, then widen.py (G5), named-net checks, Step 5 DRC.

## Steps 4-8 DONE (PC, 17 Dec 2026): order pack built, order NOT placed
- Gates (rev4e/gates/gates.md): G1, G2, G4, G5, G6, G7, G8, G9 (2D only), G12 PASS. G11 PASS (fp_table.py run again 17 Dec; the J1, J3, J5, SW2-SW4, U9 pads on the board are the same as the library). G3 = FAIL only on the 28 accepted items below. G10 = order day.
- kicad-cli DRC (rev4e/drc-step4.txt): 0 unconnected, 28 copper_edge_clearance, no other error or warning.
- Order files: rev4e/order/ (Gerber zip, BOM, CPL, STEP). Steps for the order: 06-check/ORDER-PACK.md.
- **40 vias are in SMD pads (rev 4d: 20)**: order "epoxy filled and capped" vias.
- test_opens, test_area_png, test_probe now read frozen reports (fixtures/ = commit b54a307; test_probe = commit ef59482): the live board has no opens.

Accepted DRC exceptions (all copper_edge_clearance, rule 0.30 mm):

| Part | Pad | Net | Layer | KiCad x, y (mm) | Actual (mm) |
|---|---|---|---|---|---|
| J3 | 1 | GND | B.Cu | 145.06, 123.50 | 0.100 |
| J3 | 2 | HP_L_JACK | B.Cu | 137.18, 123.50 | 0.100 |
| J3 | 3 | HP_R_JACK | B.Cu | 141.97, 123.50 | 0.100 |
| J3 | 4 | GND | B.Cu | 144.98, 132.90 | 0.100 |
| J3 | 5 | GND | B.Cu | 141.03, 132.90 | 0.100 |
| J3 | 6 | CODEC_GPIO1 | B.Cu | 138.23, 132.90 | 0.100 |
| J1 | A1 | GND | B.Cu | 140.21, 137.16 | 0.000 |
| J1 | A4 | VBUS | B.Cu | 140.21, 137.97 | 0.000 |
| J1 | A5 | CC1 | B.Cu | 140.21, 139.08 | 0.000 |
| J1 | A6 | USB_C_DP | B.Cu | 140.21, 140.08 | 0.000 |
| J1 | A7 | USB_C_DN | B.Cu | 140.21, 140.58 | 0.000 |
| J1 | A8 | <no net> | B.Cu | 140.21, 141.58 | 0.000 |
| J1 | A9 | VBUS | B.Cu | 140.21, 142.69 | 0.000 |
| J1 | A12 | GND | B.Cu | 140.21, 143.50 | 0.000 |
| J1 | B1 | GND | B.Cu | 140.21, 143.50 | 0.000 |
| J1 | B4 | VBUS | B.Cu | 140.21, 142.69 | 0.000 |
| J1 | B5 | CC2 | B.Cu | 140.21, 142.08 | 0.000 |
| J1 | B6 | USB_C_DP | B.Cu | 140.21, 141.08 | 0.000 |
| J1 | B7 | USB_C_DN | B.Cu | 140.21, 139.58 | 0.000 |
| J1 | B8 | <no net> | B.Cu | 140.21, 138.58 | 0.000 |
| J1 | B9 | VBUS | B.Cu | 140.21, 137.97 | 0.000 |
| J1 | B12 | GND | B.Cu | 140.21, 137.16 | 0.000 |
| J1 | S1 | USB_SHIELD | PTH | 145.55, 134.59 | 0.275 |
| J1 | S1 | USB_SHIELD | F.Cu | 144.70, 134.71 | 0.150 |
| J1 | S1 | USB_SHIELD | B.Cu | 144.70, 134.71 | 0.150 |
| J1 | S1 | USB_SHIELD | F.Cu | 144.70, 145.95 | 0.150 |
| J1 | S1 | USB_SHIELD | B.Cu | 144.70, 145.95 | 0.150 |
| J1 | S1 | USB_SHIELD | PTH | 145.55, 146.07 | 0.275 |

### Rev 4e decisions
| # | Decision | Why |
|---|---|---|
| D27 | J1 moved 2.0 mm down (KiCad y 138.33 -> 140.33). C5, R3, R4, R5 moved to a row at y 148.0. Notch and case follow (layout.py). | Vendor J1 shell copper (+/-6.385) hit the vendor J3 pads. J3 cannot move up (U1). 2.0 mm gives J1/J3 courtyards no overlap. |
| D28 | J3 = exact vendor land. Each J3 pad-to-cut-out copper_edge_clearance DRC item is an accepted exception, by name and position, to check in JLCPCB DFM on 16 Jan. (Samrat said yes.) | Same Sky puts the pads 0.10 mm from the cut-out; the rule is 0.30 mm. |
| D29 | SW2-SW4 bracket land and its locating hole = one NPTH custom pad. | Vendor drawing has the hole inside the land; 2 pads gave false hole_clearance 0.0 items. |
| D30 | TP9, TP15, TP32, R16 moved 0.25-0.65 mm out of the SW2-SW4 courtyards. No part removed. | Vendor SW courtyards are larger than the old ones; moving is permitted. |
| D31 | Rip-up = the REPAIR=1 mode that is in gridroute.py. A new rip.py was stopped before it was written. | Brief: no duplicate code. |
| D32 | New `scripts/viamerge.py` (worker): merges same-net through vias closer than (drill1+drill2)/2 + hole-to-hole minimum. gridroute calls it before each save; REPAIR also parks hole_to_hole items. | DRC hole_to_hole 2 -> 0 on fr1. Removes a rule violation; no rule weakened. |
| D33 | New `scripts/prune.py` (worker): removes DRC-named dangling tracks/vias one by one; puts an item back if unconnected rises. | Delete-all version raised unconnected 28 -> 42. Checked version: 25 -> 23 on gr4. |
| D34 | `gates.py` G8 line: DRC items_not_allowed in ANT_KEEPOUT must be 0. | Plan G8 had no automatic check. Not yet run in a full gates run. |
| D35 | gridroute GNDSTUB: `p.GetParent()` -> `p.GetParentFootprint()` (KiCad 9 API). | Crash with AttributeError on the first "no path" log line. |
| D36 | Routing stops at 23 open (12 Dec). Rest = hand-routing in KiCad by Samrat after the weekly reset (Mon 14 Dec). | gridroute REPAIR, 2nd Freerouting (-mp 30) gave 49 and 35 open: no gain. Samrat chose this. |
| D37 | 14 Dec: adopt 1 KiCadRoutingTools GND plane-repair piece (krt_adopt.py, from b1w); 23 -> 22 open, no other DRC change. | KRT router dies on CODEC_MICBIAS; plane repair as a whole adds necks/clearance. Pieces 5, 7, 8 each close an open but add 3-5 clearance: Step 4b hand-fix candidates (scripts/krt_eval.md). |
| D38 | 15 Dec: adopt KRT GND pieces 7 + 8 (R12 moved 0.02 mm in x) and the first lns.py search result; 22 -> 16 open, no other DRC change. | gridroute ignored the USB 0.15 mm clearance when it routed other nets past USB copper; fixed, then 10/10 search runs were DRC-legal. Piece 5 rejected (+6 clearance). |
| D39 | 17 Dec: hand-routed 7 short links: VBAT at U4.6 + U4.10, GND islands at U8.2/R15.2 and J1.A1/B12, SYS + SPK_P at U6, USB_C_DN J1.A7-B7; 16 -> 9 open, no DRC type up. No part moved. | These were blocked by one or two tracks each, so a small local re-route beat more search. New vias are 0.4/0.2 mm (board minimum); GND via at (117.56,122.5) is in pad U8.2 and via at (139.72,137.15) is in pad J1.A1/B12. |
| D40 | 17 Dec: new router `scripts/pfroute.py` (lets nets overlap at first, then raises the price of each conflict until none is left): 9 -> 0 open. No part moved, no pin swap, no rule or gate changed. | The search in lns.py moved one net at a time and could not free VBAT, WHEEL_1 and USB_C_DN. |
| D41 | 17 Dec: SYS, SPK_P, SPK_M widened to 0.4 / 0.3 / 0.3 mm (2 vias + 1 track moved 0.02-0.04 mm); USB_DN +2.29 mm bump on In2 (tune.py); 4 track stubs cut; silk labels of C41, R42, R43 moved to the Fab layer, as for all other parts. | G5, G7 and all DRC warnings. |
| D42 | 17 Dec: the 28 DRC items below are the accepted J1 notch-edge and J3 cut-out (D28) exceptions. G3 still prints FAIL because the gate is not weakened. | Vendor land patterns put these pads at the cut-out; the rule is 0.30 mm. |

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
| D26 | Freerouting DSN gets 0.22 mm keep-out strips along every board-edge segment (`dsnfix.py`, env EDGEKO). With the wire clearance this keeps tracks 0.3 mm from the edge; no boundary shrink (D21). Full re-run (rev 4d). | Edge errors 24 -> 9. |

## Result at 05:45 UTC (round 3, rev 4d): NOT DONE. 4 layers, 9 unconnected items, 10 DRC errors. Do not order.
Board: `out/mote.kicad_pcb` (rev 4d). Gate command (same as thread C): `scripts/gates.py out/mote.kicad_pcb 01-schematic/mote.net out`.

### Gates (tool output, `out/gates.md`)
| Gate | Pass | Result |
|---|---|---|
| G1 netlist compare | PASS | 424 pad-net pairs, 0 diffs, missing parts [] |
| G2 unconnected | FAIL | 9 unconnected |
| G3 DRC errors | FAIL | errors {'copper_edge_clearance': 9, 'hole_clearance': 1}; warnings {'lib_footprint_issues': 132} |
| G4 DRC repeat | PASS | 151 vs 151 items |
| G5 power widths | PASS | SYS/VBAT/VBUS segments < 0.4 mm and > 1 mm: {} (plan: >= 0.4 or pour); other power segments < 0.3 mm and > 1 mm long: {}; short neck-downs at pads (<= 1 mm): {'BOOST_SW': 2, 'BUCK_SW': 2, 'GND': 8, 'SYS': 4, 'VBAT': 2, 'VBUS': 2} (0.3 mm outer 1 oz ~1.0 A, inner 0.5 oz ~0.5 A at 10 C rise, IPC-2152 est; SYS/VBAT max ~1 A) |
| G6 plane census | PASS | filled fragments per zone layer/net: {'F.Cu GND': 58, 'F.Cu WHEEL_2': 1, 'F.Cu WHEEL_1': 1, 'F.Cu WHEEL_0': 1, 'F.Cu +3V3': 6} (see layer PNGs) |
| G7 USB pair | FAIL | lengths {'USB_DP': 26.19, 'USB_DN': 21.45, 'USB_C_DP': 5.51, 'USB_C_DN': 8.79}; total D+ vs D- mismatch 1.46 mm (limit 0.15); 12 Mb/s FS so 90 ohm is not critical |
| G9 fit (2D keep-outs) | PASS | 11 back-side keep-outs checked; intrusions: none; 3D height check NOT run (no 3D models in cloud KiCad 7) |
| G12 BOM/CPL | PASS | 51 BOM lines; parts with no LCSC number (consign or add): []. CPL rotations are KiCad values: JLCPCB rotation offsets must be checked in their viewer (est) |

### Open (G2 = 9, `out/open_nets.txt`)
- Signals 5: CODEC_MICBIAS (U6 pin 12 to TP3), SPK_P (U6 pin 22), SYS (U6 pins 21-24), VBAT x2 at U4 (pins 6 and 10). The grid router finds no path at 0.05 mm.
- GND 4: 3 B.Cu pour pieces and U9 pad 5 have no path to a GND via.

### DRC errors (G3 = 10)
- copper_edge_clearance 9: OLED_MOSI and OLED_RES tracks at the two FPC-slot ends (J4 pads lie close to the slot ends); 2 J1 shell PTH pads S1 at the USB-C notch; J3 jack pad 5 at the notch corner. All are footprint/placement items.
- hole_clearance 1: U9 NPTH vs its own GND pad 5 (est footprint).
- G7: D+/D- total mismatch 1.46 mm (limit 0.15). Full-speed 12 Mb/s: 1.46 mm is about 10 ps, so the risk is low, but the plan limit is not met. Needs a meander on USB_DN or Samrat accepts it in writing.

- Round 4 (05:50-06:05 UTC): grid router with rip-up (TRIES=25) and 0.2/0.15 mm neck-down (NECK=1, NECKALL=1) found no path for the 5 signal opens; every rip-up made more opens, so all were rejected. These need a placement change round U6 pins 21-24 and U4, or a hand route.

### Order blockers (also in 06-check)
1. J1 USB-C: footprint is est; the vendor land pattern is an image and the host is blocked here. 4 est shell pads that lay off the board were removed (D22). Check against the Same Sky drawing, then fix the footprint and move the notch or the part (CR-P4-11).
2. The 9 G2 items and 10 G3 items above.

### Next step (next PCB session, KiCad 9 on a PC is best)
1. J1 from the vendor drawing; J4 0.3 mm away from the slot ends; U9 and J3 footprints checked.
2. Re-run: place.py -> prep_route.py (HI=1) -> Freerouting 1.9 (-mp 15, ~7 min) -> imp.py -> gridroute.py (GRID=0.05) -> finish.py -> gridroute.py GNDSTUB=1 -> widen.py -> gates.py -> export.py.
3. Hand-route the last items; meander for G7.

### Outputs in `out/` (rev 4d, for the check thread)
Gerber + drill zip, STEP (board only), layer PNGs, JLCPCB BOM + CPL (no-part items left out; CPL rotations not checked against JLCPCB), drc_final.txt, drc_repeat.txt, gates.md, open_nets.txt, route_overview.png.
