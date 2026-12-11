# Mote PCB: PC session plan (KiCad 9 + Claude Code on Windows)

Written 11 Dec 2026, about 17:15 UK, by the cloud thread "Prepare fast charge and antenna move".
For: Samrat and the Claude Code session on Samrat's PC (start about 17:30 UK).
Planned hardware. Not yet built. Do not order before Sat 16 Jan 2027 (rule R8).

## 0. Rules for this session (read first)
1. **Pass or fail comes only from tool output.** Paste the tool lines into `04-pcb/STATUS.md`. A claim without tool output is not a pass.
2. **4 copper layers only** (E27). If a route will not fit, move parts. Removing a part (DRV2605L + LRA first) needs Samrat's "yes" in the chat.
3. **Do not weaken a gate or a DRC rule** to get a pass. If a gate script is wrong, fix the script, say why in STATUS.md, and run it again.
4. After **each** change step: run the gate command (section 3), write the numbers in STATUS.md, commit.
5. Work on a copy: the start board is `mote/04-pcb/rev4e/`. Keep `04-pcb/out/` (rev 4d) as it is for reference.
6. Footprint checks (section 5) come **before** routing: a footprint fix can move pads.

## 1. Set up the PC (about 20 min)
| # | Do this | Check |
|---|---|---|
| 1.1 | Install **KiCad 9** (kicad.org > Download > Windows). Keep the default options, with the 3D models. | Start menu has "KiCad 9.0" and "KiCad 9.0 Command Prompt". |
| 1.2 | Install **Git for Windows** (git-scm.com). Default options. | `git --version` in a terminal. |
| 1.3 | Clone the repo: `git clone https://github.com/samrat74/mote.git C:\mote` (sign in to GitHub in the window that opens). | `C:\mote\mote\04-pcb\rev4e\mote.kicad_pro` exists. |
| 1.4 | Python tools for the scripts: open **KiCad 9.0 Command Prompt**, then `python -m pip install sexpdata shapely` | `python -c "import pcbnew, sexpdata, shapely; print(pcbnew.Version())"` prints 9.x. |
| 1.5 | Claude: open the Claude desktop app > Settings > Claude Code > Remote Control. Set the switch on. **Add folder** `C:\mote`. Then write "start the PC session" in the project chat. (No desktop app: open a terminal in `C:\mote` and run `claude remote-control`.) | The thread shows the session as started. |
| 1.6 | Optional (only for a full re-route): Java 21 + `freerouting-1.9.0.jar` from GitHub (D2: 2.x ignores the pass limit). | `java -version` |

All commands below run in the **KiCad 9.0 Command Prompt**, from `C:\mote\mote`.

## 2. What to open
- `C:\mote\mote\04-pcb\rev4e\mote.kicad_pro` in KiCad 9. KiCad asks to upgrade the file format: **yes**, then save.
- Preferences > Manage Footprint Libraries > **Project** tab > add `C:\mote\mote\04-pcb\lib\Mote.pretty` with the name **Mote**.
- Rev 4e = rev 4d (last overnight board) + the cloud prep of 11 Dec:
  - New parts R42, R43 (100k 1 %, CC1/CC2 -> CC_SENSE), C41 (10 nF, CC_SENSE -> GND). Placed in free spots, **not routed**. Net IO3_SPARE is now CC_SENSE (U1 pad 15, TP31).
  - Rule area **ANT_KEEPOUT** (all 4 copper layers, no tracks/vias/pours): board x 27.1-44.5, y 0-3.0 mm (front view). The new FPC antenna sits 2.4 mm under the board back face there.
- Read: `04-pcb/STATUS.md` (D1-D26), `01-schematic/CHANGE-REQUESTS.md` (CR-11, CR-12, CR-P1-F1), `02-case/CHANGE-REQUESTS.md` (CR-P2-7, CR-P2-8), `06-check/ORDER-PACK.md`.

## 3. Gate command and the start state
```
python 04-pcb\scripts\gates.py 04-pcb\rev4e\mote.kicad_pcb 01-schematic\mote.net 04-pcb\rev4e\gates
python 06-check\scripts\order_files.py 04-pcb\rev4e\mote.kicad_pcb 01-schematic\bom.csv 06-check\order
```
KiCad 9 note: `gates.py` and `order_files.py` were written for KiCad 7. If a pcbnew name fails (for example `EDA_UNITS_MILLIMETRES`), fix only that name, note it in STATUS.md, and cross-check G2/G3 once with
`kicad-cli pcb drc --format json --severity-error --output 04-pcb\rev4e\gates\drc.json 04-pcb\rev4e\mote.kicad_pcb`.
`order_files.py` line 7 adds a Linux path; it does no harm on Windows.

Start state (cloud run, KiCad 7.0.11, 11 Dec 17:00 UK, `04-pcb/rev4e/gates/gates.md`):
| Gate | Result |
|---|---|
| G1 netlist | PASS (430 pad-net pairs, 0 diffs) |
| G2 unconnected | FAIL 18 = 9 old + 9 new (R42, R43, C41 not routed) |
| G3 DRC errors | FAIL 28 = 9 copper_edge_clearance + 1 hole_clearance (old) + 18 items_not_allowed in ANT_KEEPOUT |
| G4 DRC repeat | PASS |
| G5 power widths | PASS |
| G6 plane census | PASS |
| G7 USB pair | FAIL 1.46 mm mismatch (limit 0.15) |
| G9 fit 2D | PASS (3D not run) |
| G12 BOM/CPL | PASS (52 lines, 107 placed parts, none missing) |

## 4. Pass criteria (all must pass before "order ready")
| Gate | Pass when (tool output) | Tool |
|---|---|---|
| G1 Netlist | 0 diffs, 0 missing parts | gates.py |
| G2 Connectivity | 0 unconnected items (GND pieces too) | gates.py (KiCad DRC) |
| G3 DRC | 0 errors with `mote.kicad_dru` (JLCPCB 4-layer); every warning type explained in STATUS.md | gates.py / kicad-cli |
| G4 Repeat | 2 DRC runs give the same item count | gates.py |
| G5 Power | SYS/VBAT/VBUS >= 0.4 mm (outer) when > 1 mm long; **F1 add:** on In1/In2 >= 0.8 mm (0.5 oz inner, 1.05 A); other power >= 0.3 mm | gates.py (extend G5 for the inner-layer rule; log the change) |
| G6 Planes | In1 GND solid under USB, I2S, SPI; census in gates.md | gates.py + layer PNGs |
| G7 USB | total D+ vs D- mismatch < 0.15 mm; USBLC6 (U2) next to J1 | gates.py |
| G8 Antenna | 0 items in ANT_KEEPOUT (DRC); packer: antenna >= 12 mm from cell (now 17.8 mm) | DRC + `02-case/packer-report.txt` |
| G9 Fit | 2D: 0 keep-out intrusions. 3D: 0 collisions board STEP vs case STEP (see step 6.8) | gates.py + 3D check |
| G10 DFM | Not in this session: JLCPCB free DFM after upload on 16 Jan | JLCPCB |
| G11 Footprints | J1, J3, J5, SW2-SW4 (+ U9) match the vendor drawing pad by pad (section 5) | table in `06-check/FOOTPRINT-CHECK.md` |
| G12 BOM/CPL | 0 parts without LCSC number or consign mark | order_files.py |

## 5. Footprint checks (G11), first job (about 30 min)
Method for each part: open the vendor PDF, page "Recommended PCB layout / land pattern". In KiCad Footprint Editor open the `Mote:` footprint. For each pad read the centre (x, y), size and drill in the pad dialog. Write a table in `06-check/FOOTPRINT-CHECK.md`: pad, drawing value, KiCad value, difference.
**Pass:** every pad centre and size within 0.05 mm, every hole within 0.05 mm, pin 1 and orientation the same, mechanical pegs and shell tabs present. Fix in `04-pcb/scripts/gen_footprints.py` **and** `lib/Mote.pretty` (so a re-run does not bring the error back), then in Pcbnew: right-click the part > Update Footprint from Library.

| Ref | Part | Source (Samrat's browser) | What to look at |
|---|---|---|---|
| J1 | Same Sky UJ20-C-H-G-MSMT-1A-P16-TR-67 (USB-C, mid-mount, IP67) | sameskydevices.com, search the part number, PDF | Signal pad pitch 0.5 mm row, the **4 shell tabs removed in D22 (CR-P4-11)**, board cut-out size for mid-mount, board thickness (1.0 mm assumed). If the cut-out differs: change `USB_NOTCH` in `02-case/layout.py`, run `python layout.py .`, then change Edge.Cuts to match `board_outline.json`. |
| J3 | Same Sky SJ-3552B-MSMT-TR-67 (3.5 mm jack, mid-mount) | sameskydevices.com | Pad rows (D15 moved them to y = +/-4.25 mm, est), notch size 13.0 x 6.2 mm, pad 5 at the notch corner (DRC error now). |
| J5 | Hirose DM3CS-SF (microSD, hinge) | hirose.com, DM3 series PDF | Pad rows in Y, detect switch pins 9/10, shell pads. |
| SW2-SW4 | Panasonic EVP-AKE31A (side push, IP67) | industrial.panasonic.com, EVP-AK PDF | 2 pads + bracket tabs (D10 est), push plate at board edge x = 0 (CR-P2-5). |
| U9 (extra) | Infineon IM72D128 mic | infineon.com | NPTH sound hole vs pad 5 (hole_clearance DRC error now). |

## 6. Work steps (in this order)
### 6.1 Footprints (section 5). Then run the gates.
### 6.2 F1 fast-charge parts (CR-11, CR-P1-F1)
- Move R42/R43 within 5 mm of J1 pads A5/B5 if there is room (short CC stubs), else next to U1 pad 15. Put C41 within 3 mm of U1 pad 15 (GPIO3).
- Route CC1, CC2, CC_SENSE at 0.15 mm. Keep CC_SENSE (high impedance) >= 1 mm from BUCK_SW, BOOST_SW, I2S_BCLK.
- U3 BQ25186 (up to 1.3-2 W at 1 A): exposed pad to GND with >= 6 vias 0.3 mm to In1; GND copper round U3 on B.Cu; VBUS, SYS, VBAT >= 0.5 mm outer (or pour). RT1 stays on the cell.
### 6.3 Antenna keep-out (CR-P2-8)
Re-route the 18 items in ANT_KEEPOUT: +13V_OLED (5), SD_SW_CT (5), SPK_P_OUT (4), GND (4). Do not make the rule area smaller. Refill zones (B key).
### 6.4 The 9 old open items (`04-pcb/out/open_nets.txt`)
- CODEC_MICBIAS: U6 pad 12 to TP3 (move TP3 next to U6).
- SPK_P: U6 pads 22 and 26. SYS: U6 pads 21-24. Move small passives round U6 to open a channel (cloud grid router found no path).
- VBAT x2: U4 (MAX17260) pads 6 and 10. Keep >= 0.4 mm.
- GND x4: 3 B.Cu pour pieces and U9 pad 5 with no path to a GND via: add a stitching via to In1 in each piece.
### 6.5 The 10 old DRC errors
- 6 x copper_edge_clearance: OLED_MOSI and OLED_RES tracks at the FPC-slot ends (J4 pads near the slot). Move the tracks, or move J4 0.3 mm (check CR-P4-8 flex length).
- 2 x J1 S1 PTH pads at the USB-C notch, 1 x J3 pad 5 at the jack notch: fix with 6.1 (vendor footprint + notch).
- 1 x hole_clearance U9: fix with 6.1.
### 6.6 G7 USB pair
D- is 1.46 mm shorter (D+ 26.19 + 5.51, D- 21.45 + 8.79). Route > Tune Length (single track) on USB_DN to add about 1.46 mm. Pass: mismatch < 0.15 mm in gates.py.
### 6.7 Full gate run (section 3). All of G1-G7, G9 (2D), G12 must PASS. G8: DRC shows 0 ANT_KEEPOUT items.
### 6.8 G9 3D (optional in this session, required before order)
File > Export > STEP (with 3D models). Check board + parts against `02-case/step/SLA_sealed_assembly.step` and `A1_PETG_assembly.step`. Quick way: KiCad 3D viewer for heights over the cell (max 3.4 mm, board back face to part top). Full way: a small CadQuery script in a separate Python (`pip install cadquery`): intersect volumes; pass = no volume > 0.01 mm3.
### 6.9 Outputs and order pack
```
python 04-pcb\scripts\export.py 04-pcb\rev4e\mote.kicad_pcb 04-pcb\rev4e\out
python 06-check\scripts\order_files.py 04-pcb\rev4e\mote.kicad_pcb 01-schematic\bom.csv 06-check\order
```
Then update `06-check/ORDER-PACK.md`: section 1 (gate table from tool output), section 2 (close the lines that pass), buy list: **Molex 2069940100 x 2** (not 1461530100), cell with max charge >= 1C (1,200 mA) and a 10k NTC lead, R42/R43/C41 are JLCPCB basic parts (C25741, C15195).
### 6.10 Save
`04-pcb/STATUS.md`: new section "Rev 4e (PC, KiCad 9)" with each gate line. Then:
```
git add -A && git commit -m "P4 rev 4e: <gate summary>" && git push origin HEAD:main
```
Tell the project chat when it is pushed: a cloud thread copies the repo to the project files.

## 7. If something blocks
| Problem | Do |
|---|---|
| A route will not fit | Move parts first (E27, 4 layers). Ask Samrat before removing DRV2605L + LRA. |
| Vendor footprint needs a bigger notch | Change `02-case/layout.py`, re-run it and the packer, keep 0.3 mm edge clearance. Write a CR-P4-x line. |
| KiCad 9 API name error in a script | Fix the name only; log it; cross-check with kicad-cli DRC. |
| Gate fails and time is up | Commit and push anyway with the FAIL lines in STATUS.md. Do not call it done. |

## 8. Changes made in the cloud on 11 Dec (afternoon) for this session
- **F1 fast charge** (Samrat 16:24): CC detect R42/R43/C41 on GPIO3 (ADC). Firmware charges at 1000 mA (BQ25186 max; input 1050 mA) only on a USB-C 1.5 A/3 A source at 10-40 C; else 550 mA / 500 mA. TREG 80 C. Cell 603450 sheets allow 1C; buy a cell that says so. Heat: up to 1.3-2 W in U3 (linear charger): measure at bring-up. Host tests 13/13 pass; Mote V1, DevKitC and security builds pass.
- **Antenna moved** (case rev 3c): Molex 2069940100 (15.4 x 6.4 mm) on the right part of the bottom wall. microSD 6.7 mm (was 2.1), speaker 6.5 mm, cell 17.8 mm. Packer faults: none for SLA/CNC; A1 only the known wheel-wall item.
- Schematic: 135 parts, 92 nets, 0 SKiDL errors. BOM 63 lines.
- Side keys EVP-AKE31A kept (buy from LCSC on order day, no spares). USB drive mode unchanged.
