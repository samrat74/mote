# Mote V1 order pack for Sat 16 Jan 2027 (package C / P6)

Planned hardware. Not yet built. Do not order before Sat 16 Jan 2027 (rule R8). Claude buys nothing. Samrat uploads, reads the JLCPCB checks and pays.
Made 11 Dec 2026 by the check thread; updated 17 and 22 Dec 2026 for rev 4e to 4i. Details and sources: `CHECK-REPORT.md` (that report is about rev 4d).

## 0. Which board to upload
| Board | Use it | What is different | JLCPCB risk |
|---|---|---|---|
| **Rev 4h** (`04-pcb/rev4h/`) | **First choice** (recommendation, Samrat decides) | Rev 4f with the power parts close to their chips and a wide battery minus track. Same parts, same connectors, same case. | Same as rev 4f. |
| **Rev 4i** (`04-pcb/rev4i/`) | If JLCPCB refuses the J1 cut-out | Rev 4g with the same two changes. | Same as rev 4g. |
| Rev 4f (`04-pcb/rev4f/`) | Replaced by rev 4h | Same parts as rev 4e. J1 pads shorter, J1 notch corners R0.5, J3 pads with the vendor's plated slots. | 6 J3 pads are 0.20 mm from the cut-out: exactly the JLCPCB limit, below our own 0.30 mm rule. |
| Rev 4g (`04-pcb/rev4g/`) | Replaced by rev 4i | J1 = GCT USB4730 (IP67), sits on top of the board: no J1 cut-out. The case needs only another connector saddle (`02-case/rev4g/`). | Same 6 J3 pads. GCT recommends a 1.2 +/-0.1 mm board; ours is 1.0 mm. |
| Rev 4e (`04-pcb/rev4e/`) | **Do not order** | - | J3 has no plated slots, so the jack would stand about 0.5 mm too high. J1 pads are on the cut-out edge (0.00 mm). |

Free and worth doing before 16 Jan: upload the rev 4h and rev 4i Gerber zips to JLCPCB and read the check result. Do not place an order.

## 1. One-page "approve this" sheet

**Status: NOT READY TO ORDER.** Do not upload for an order until every line in section 2 is closed.

| Area | State (from tool output; PCB, BOM, Footprints, Case: 17 Dec 2026, rest: 11 Dec 2026) |
|---|---|
| Schematic / netlist | 132 parts, 92 nets, 0 SKiDL errors. Firmware pins agree 28 of 28. |
| PCB | Rev 4h and 4i (22 Dec): G1, G2 (0 open), G4-G9, G12, G13 PASS. G3 FAIL on 6 J3 pads only (0.21 to 0.25 mm to the cut-out; our own rule is 0.30, the JLCPCB limit is 0.20). All limits that JLCPCB publishes: PASS (`06-check/scripts/jlc_limits.py`); solder mask and silkscreen PASS (`mask_silk.py`), 6 side-key holes stay as in the vendor drawing (section 4, PCB remark). Free JLCPCB check of 22 Dec: 1 fault (mask at U9), corrected; second check with the v3 Gerbers: no fault. JLCPCB engineers check again after the order (G10). |
| BOM | Every JLCPCB-placed part has an LCSC number or a consign mark (P6 G12 PASS). CPL rotations: 9 were wrong, corrected on 22 Dec with the JLCPCB placement picture. J1, J3 and SW2-SW4 have no picture there; their angle comes from the maker's tape drawing (section 2 item 6). |
| Footprints | J1 (4g: USB4730), J3, J5, SW2-SW4, U9 PASS against the vendor drawings (fp_table.py). |
| Firmware | Builds in the cloud (A3). Host tests 12 of 12 PASS (re-run here). Not run on hardware. |
| Case | STEP/STL for 3 variants. 3D fit with part models: PASS for SLA and A1, rev 4f to 4i (`fit3d.py`). Case is now 16.8 mm (SLA/CNC) / 17.6 mm (A1) thick: waits for Samrat (CR-P2-9). |

Samrat approves by writing "approve order" in the project chat after the 16 Jan checks in section 7.

## 2. What is not ready (each line must close before the order)
1. ~~PCB routing (G2, G3)~~ Closed 17 Dec: 0 unconnected. **Check in the JLCPCB DFM:** 6 J3 pads at 0.21 to 0.25 mm from the cut-out (improved 22 Dec, more is not possible with this jack). Rev 4h and 4i have the same jack, so there is no backup if JLCPCB refuses it; on rev 4h also the J1 notch (corners R0.5).
2. ~~G7 USB pair~~ Closed 17 Dec: mismatch 0.00 mm.
3. ~~G9 fit in 3D~~ Closed 17 Dec: 0 collisions. Not in the check: tolerances, O-ring squeeze, flex bend, glue. The A1 print with the real parts stays the last proof.
4. **G10 DFM**: free check of rev 4h done on 22 Dec with the v3 Gerbers, no fault. Not done for rev 4i.
5. ~~G11 footprints~~ Closed (fp_table.py PASS).
6. **CPL rotations**: corrected on 22 Dec (`04-pcb/STATUS.md` D62, D63). U1-U14, J2, J4 and J5 were tested in the JLCPCB placement picture on rev 4h. J1, J3 and SW2-SW4 have no picture there: look at these five in the placement file that JLCPCB sends after the order (section 4, "Confirm parts placement"), and use the PCBA remark. Rev 4i has the same angles but was not tested there.
7. **Two-sided assembly**: U11 (light sensor) is the only part on the front. Choose: JLCPCB assembles both sides (extra setup fee, est US$25-30), or hand-solder U11 (2 x 2 mm, 6 pads, hard). Recommendation: both sides.
8. **Open case requests**: CR-P4-8: the OLED flex needs about 8 mm (est); measure the real OLED before you bond anything. CR-P2-9: approve the new thickness. ~~CR-P4-10~~ closed (window moved), but the OLED edge covers about half of the light sensor. Antenna: range test on the A1 print.
9. **Parts to approve** (proposals, 17 Dec):
   - Speaker: Ole Wolff OWS-111535W50A-8: 15 x 11 x 3.5 mm, 8 ohm, 1 W, IP67, wire leads (DigiKey, 2,238 in stock, US$2.48). It fits the 3.5 mm case space with no height to spare.
   - Dome: Snaptron GX04200: 4 x 4 mm, 200 gf, 2 million cycles (DigiKey UK, 17,800 in stock, minimum 100, about GBP 29). It is stiffer than the planned 1.6 N (about 163 gf). **Not checked:** the leg positions against our pads (legs at r 1.75 mm). Compare with the Snaptron drawing before you buy.
   - R8: the old example MPN (PF0603FRF7W0R01L) was not found at any seller. Use Yageo PE0603FRE570R01L (10 mOhm, 1 %, 0603, 0.5 W; RS, 9,185 in stock). **Not checked:** its land pattern against our 0603 pads.
10. **Stock on order day** (live JLCPCB stock could not be read on 17 Dec; LCSC numbers are undated): **TLV320DAC3100 is the risk**: LCSC shows 913 on one page and 68 on another. If JLCPCB has none, consign from DigiKey (2,912). TPS61046: LCSC 1,427-8,055, DigiKey 26,634. R20 97.6k (C62742): 2,300, not refreshed.
11. ~~Power parts too far from their chip, battery minus track too thin~~ Closed 22 Dec on rev 4h and 4i (`04-pcb/STATUS.md` D50-D53). Rev 4f and 4g still have both faults.
12. **No reverse-battery protection** (found 22 Dec). J2 pin 1 goes straight to the charger U3 and the fuel gauge U4. The BQ25186 permits -0.3 V at the most on this pin and has no protection inside (TI). A cell plug with plus and minus exchanged can destroy the board and overheat the cell. Recommendation: no new part; measure the plug with a multimeter before you connect it the first time (**J2: 1 = plus, 2 = NTC, 3 = minus**). Other choice: a P-channel MOSFET in the plus line (one more part, new placement and routing); it does not protect while USB is connected. Samrat decides.

## 3. Files to upload to JLCPCB
| File | Path | Note |
|---|---|---|
| Gerber + drill zip | `04-pcb/rev4h/order/mote_gerbers_jlcpcb.zip` | made by `04-pcb/scripts/export.py` from the final board |
| BOM (JLCPCB format) | `04-pcb/rev4h/order/jlcpcb_bom.csv` | made by `06-check/scripts/order_files.py`; leaves out the hand-fit parts |
| CPL (pick and place) | `04-pcb/rev4h/order/jlcpcb_cpl.csv` | same script, same zero point as the Gerbers; check with `pin1_check.csv` (do not upload that one) |
| Board STEP (for the case check) | `04-pcb/rev4h/order/mote_pcb.step` | board only, no part models |

The same three files with a clear name are in the project Library: `mote_rev4h_v3_gerbers.zip`, `mote_rev4h_v3_bom.csv` and **`mote_rev4h_v5_cpl.csv`** (backup board: `mote_rev4i_v3_gerbers.zip`, `mote_rev4i_v3_bom.csv`, `mote_rev4i_v5_cpl.csv`). **Do not use a CPL with v3 or v4 in the name:** v3 has 12 wrong rotations, v4 has 3 (the side keys). In the Library, do not use a zip with an older name (`mote_gerbers_jlcpcb.zip`, `mote_gerbers_jlcpcb-20261222T161535-33e9.zip`, `rev4i_backup_gerbers.zip`).

For rev 4i take the same files from `04-pcb/rev4i/order/`. Never mix files of two boards. Do not use `04-pcb/out/`, `06-check/order/` (rev 4d) or `04-pcb/rev4e/order/`.

## 4. JLCPCB order settings (est; confirm on the order page)
PCB:
- Base material FR-4, **4 layers**, **1.0 mm** thick (the USB-C mid-mount needs 1.0 mm), size about 46.7 x 72.1 mm, quantity 5.
- Outer copper 1 oz, inner 0.5 oz. Impedance control: yes, use the JLCPCB 1.0 mm 4-layer stack-up that the page offers.
- Surface finish **ENIG** (metal dome contact, wheel, 0.4 mm WCSP U10).
- Via covering: **epoxy filled and capped is REQUIRED** (60 vias on rev 4h and 67 on rev 4i have their hole in or against a solder pad; open vias there pull solder away from the joint). If the page does not offer it, stop and ask. Min via 0.2 mm drill / 0.4 mm pad: choose this via size on the page, JLCPCB asks extra for a pad below 0.45 mm. Min track 0.1 mm.
- Outline tolerance: choose +/-0.1 mm (Precision) if the page offers it. The jack body is 8.00 +/-0.15 mm and its cut-out is 8.30 mm; the normal tolerance is +/-0.2 mm. JLCPCB does this only on a board or panel of 50 x 50 mm or more with 3 tooling holes, so ask for it with the assembly panel.
- Mask any colour, silk white. Board has an FPC slot and two connector notches (rev 4i: one): confirm in the Gerber viewer.
- **Confirm production file: Yes.** Then look at the 10 holes without metal in the production file: 6 at the side keys SW2-SW4, 1 under the microphone U9, 3 at J6. JLCPCB's tool showed them as metal-lined on 22 Dec.
- **PCB remark** (copy this text): "All 10 holes in mote-NPTH.drl are NON-PLATED. Six of them (0.60 mm, at SW2, SW3, SW4) are inside solder pads. This is intended. Please keep them non-plated. You may remove up to 0.25 mm of copper around these six holes. Do not change other copper."
- "Remove order number": choose a place on the back, or pay for removal.

PCBA:
- **Standard PCBA** (WROOM-1U module, 0.4 mm WCSP, QFN). Quantity 2.
- Assembly side: **both** (see section 2 item 7). 106 parts on the back, 1 part (U11) on the front.
- **If JLCPCB asks to align the parts automatically, select Cancel and stop.** That function also turns parts. With the v5 CPL the question must not appear; if it does, a wrong file is loaded.
- **PCBA remark** (copy this text): "View from the bottom side with J2 at the top: the openings of J1 and J3 face the LEFT board edge. The buttons of SW2, SW3 and SW4 face the RIGHT board edge. These parts have no silkscreen direction mark. Please send the placement file for confirmation."
- Confirm parts placement: **yes**. Look at every chip and connector in the file that JLCPCB sends, first at J1, J3 and SW2-SW4. X-ray (QFN, WCSP, module GND pad): yes if offered.
- Consign parts (section 5): use JLCPCB "parts pre-order / global sourcing" from DigiKey or Mouser, or send them in. Order 1 spare set.

## 5. Parts JLCPCB does not have (consign), per board
| Ref | Part | Qty/board | Where (stock seen 11 Dec 2026) |
|---|---|---|---|
| U4 | MAX17260SETD+T | 1 | DigiKey (about 23,600, Dec 2026) |
| U12 | AT42QT2120-XU (TSSOP-20) | 1 | DigiKey (531; the same chip on reel, -XUR: 20,753 at DigiKey UK), Farnell |
| J1 | Same Sky UJ20-C-H-G-MSMT-1A-P16-TR-67 | 1 | Mouser (1,308), DigiKey (1,717) |
| J1 (rev 4i only) | GCT USB4730-GF-A-KIT (part + gasket) | 1 | DigiKey UK (14,622, GBP 1.39), Mouser (38,675) |
| J3 | Same Sky SJ-3552B-MSMT-TR-67 | 1 | DigiKey (1,756) |
| SW2-SW4 | Panasonic EVP-AKE31A | 3 | DigiKey (44,428) |
| R8 | Yageo PE0603FRE570R01L, 10 mOhm 1 % 0603 (proposal, section 2 item 9) | 1 | RS (9,185) |

## 6. What Samrat must buy (not on the board order)
| Item | Qty | Note |
|---|---|---|
| Li-Po cell 603450, 1,200 mAh, PCM, 10k NTC lead, JST SH 3-pin plug | 2 | ask the seller for the NTC lead and the plug pin order; it must be 1 = plus, 2 = NTC, 3 = minus. Measure it before you connect (section 2 item 12) |
| OLED 1.5 in 128 x 128 SSD1351, 30-pin 0.5 mm FPC (UG-2828GDEDF11 type) | 2 | check the FPC pin 1 side against J4 |
| Molex 2069940100 FPC antenna (15.4 x 6.4 mm, side feed, 100 mm cable, u.FL; case rev 3c, CR-P2-7) | 2 | DigiKey / Mouser (stock not checked 11 Dec) |
| Micro speaker type 1511, 8 ohm, 1 W, wire leads | 2 | proposal in section 2 item 9 |
| Vybronics VG0832012 LRA | 2 | DigiKey UK |
| 4 mm 4-leg metal dome, 1.6 N, + 0.1 mm dome tape | 5 | proposal in section 2 item 9 |
| M1.4 screws (length from case CAD), 4 per case | 8 | |
| O-ring cord 1.0 mm (SLA/CNC) or 1.5 mm (A1), side-key O-rings 1.5 x 0.5 mm | 1 m / 6 | |
| 0.5 mm silicone mic ring (die-cut), Gore GAW348 vent | 2 / 2 | case CR-P4-3 |
| 0.5 mm polycarbonate lens 31 x 31 mm, screw-hole covers 4.0 mm | 2 / 8 | |
| microSD card (any, 8-32 GB) | 1 | |
| ESP32-S3-DevKitC-1 N16R8 | 1 | for the DevKitC tests before the board arrives |
| Tag-Connect TC2030-NL cable (optional) | 0-1 | USB-C programming is the main path |

## 7. Samrat's steps on 16 Jan (about 2 h, blocks of 90 min or less)
1. Read section 2. Stop if any line is open.
2. In KiCad 9 on the PC: open `04-pcb/rev4h/mote.kicad_pcb` (or rev4i), run DRC. Expected: 0 unconnected, 6 errors, all copper_edge_clearance on J3, 0.21 to 0.25 mm (5 min).
3. Print the board 1:1 or use the STEP to check J1 and J3 in the case (20 min).
4. Upload the Gerber zip, BOM and CPL to JLCPCB. Read the DFM result. If JLCPCB asks to align the parts automatically, select Cancel. Compare the placement picture with `pin1_check.csv` (30 min).
5. Check stock and price. Write "approve order" in the project chat. Then pay.

## 8. Case print settings (est; Bambu Lab A1, PETG translucent)
- Use `02-case/stl/A1_PETG_*.stl` (A1 variant has thicker walls: side 3.6, front 1.2, back 1.6 mm).
- Nozzle 0.4 mm, line width 0.42 mm (walls are multiples of 0.42 mm), layer 0.12 mm for the front tub (thin wheel skin), 0.2 mm for the lid and hatch.
- Walls: as many as fill the wall (no infill gaps); infill 100 % for the plungers.
- PETG: nozzle 240-250 C, bed 70-80 C, textured PEI, cooling 30-50 %. Print the front tub face down; supports only where the slicer shows overhangs above 50 degrees.
- Sealed prototypes: SLA variant (`SLA_sealed_*`), 50 um layers, tough resin. "Designed for IP67, not yet tested."
