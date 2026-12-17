# Mote V1 order pack for Sat 16 Jan 2027 (package C / P6)

Planned hardware. Not yet built. Do not order before Sat 16 Jan 2027 (rule R8). Claude buys nothing. Samrat uploads, reads the JLCPCB checks and pays.
Made 11 Dec 2026 by the check thread; PCB lines updated 17 Dec 2026 for rev 4e. Details and sources: `CHECK-REPORT.md` (that report is about rev 4d).

## 1. One-page "approve this" sheet

**Status: NOT READY TO ORDER.** Do not upload for an order until every line in section 2 is closed.

| Area | State (from tool output; PCB, BOM, Footprints: 17 Dec 2026, rest: 11 Dec 2026) |
|---|---|
| Schematic / netlist | 132 parts, 92 nets, 0 SKiDL errors. Firmware pins agree 28 of 28. |
| PCB | Rev 4e: G1, G2 (0 open), G4-G8, G9 (2D), G11, G12 PASS. G3: 28 DRC errors, all accepted J1 / J3 edge items (list in `04-pcb/STATUS.md`). G10 open (order day). |
| BOM | Every JLCPCB-placed part has an LCSC number or a consign mark (P6 G12 PASS). CPL rotations NOT checked. |
| Footprints | J1, J3, J5, SW2-SW4, U9 PASS against the vendor drawings (fp_table.py). |
| Firmware | Builds in the cloud (A3). Host tests 12 of 12 PASS (re-run here). Not run on hardware. |
| Case | STEP/STL for 3 variants. 3D fit with real part models NOT checked. |

Samrat approves by writing "approve order" in the project chat after the 16 Jan checks in section 7.

## 2. What is not ready (each line must close before the order)
1. ~~PCB routing (G2, G3)~~ Closed 17 Dec (rev 4e): 0 unconnected. **Check in the JLCPCB DFM:** J1 pads are on the notch edge (0.00 mm), J1 shell pads 0.15 / 0.275 mm and J3 pads 1-6 0.10 mm from the cut-out; the notch corners have R0.25 relief. JLCPCB must accept the edge pads and be able to mill the relief.
2. ~~G7 USB pair~~ Closed 17 Dec: mismatch 0.00 mm.
3. **G9 fit in 3D**: not run (no 3D part models in cloud KiCad 7). Run the STEP collision check on the PC, or check the A1 print with the real board.
4. **G10 DFM**: needs the free JLCPCB DFM check after upload (16 Jan).
5. ~~G11 footprints~~ Closed (fp_table.py PASS).
6. **CPL rotations**: KiCad values. Check every part in the JLCPCB 3D/2D placement viewer before you pay (pin 1 of each IC, USB-C, jack).
7. **Two-sided assembly**: U11 (light sensor) is the only part on the front. Choose: JLCPCB assembles both sides (extra setup fee, est US$25-30), or hand-solder U11 (2 x 2 mm, 6 pads, hard). Recommendation: both sides.
8. **Open case requests**: CR-P4-8 (OLED flex length after J4 turned 180 degrees), CR-P4-10 (light window 1.5 mm left); antenna moved 11 Dec (case rev 3c): 6.7 mm from the microSD shell, 6.5 mm from the speaker (range test on the A1 print).
9. **Parts not chosen**: speaker (type 1511, 8 ohm, 0.5-1 W), 4 mm metal dome part number.
10. **Stock check on order day**: TLV320DAC3100 (LCSC 913, undated), TPS61046 (130), R20 97.6k (2,300), EVP-AKE31A (consign), MAX17260 (consign).

## 3. Files to upload to JLCPCB
| File | Path | Note |
|---|---|---|
| Gerber + drill zip | `04-pcb/rev4e/order/mote_gerbers_jlcpcb.zip` | made by `04-pcb/scripts/export.py` from the final board |
| BOM (JLCPCB format) | `04-pcb/rev4e/order/jlcpcb_bom.csv` | made by `06-check/scripts/order_files.py`; leaves out the hand-fit parts |
| CPL (pick and place) | `04-pcb/rev4e/order/jlcpcb_cpl.csv` | same script; rotations NOT checked |
| Board STEP (for the case check) | `04-pcb/rev4e/order/mote_pcb.step` | board only, no part models |

Do not use the older files in `04-pcb/out/` and `06-check/order/`: they are rev 4d (J1 is 2.0 mm lower in rev 4e).

## 4. JLCPCB order settings (est; confirm on the order page)
PCB:
- Base material FR-4, **4 layers**, **1.0 mm** thick (the USB-C mid-mount needs 1.0 mm), size about 46.7 x 72.1 mm, quantity 5.
- Outer copper 1 oz, inner 0.5 oz. Impedance control: yes, use the JLCPCB 1.0 mm 4-layer stack-up that the page offers.
- Surface finish **ENIG** (metal dome contact, wheel, 0.4 mm WCSP U10).
- Via covering: **epoxy filled and capped is REQUIRED** (40 vias are in solder pads; open vias there pull solder away from the joint). If the page does not offer it, stop and ask. Min via 0.2 mm drill / 0.4 mm pad. Min track 0.1 mm.
- Mask any colour, silk white. Board has an FPC slot and two connector notches: confirm in the Gerber viewer.
- "Remove order number": choose a place on the back, or pay for removal.

PCBA:
- **Standard PCBA** (WROOM-1U module, 0.4 mm WCSP, QFN). Quantity 2.
- Assembly side: **both** (see section 2 item 7). 102 parts on the back, 1 part (U11) on the front.
- Confirm parts placement: yes. X-ray (QFN, WCSP, module GND pad): yes if offered.
- Consign parts (section 5): use JLCPCB "parts pre-order / global sourcing" from DigiKey or Mouser, or send them in. Order 1 spare set.

## 5. Parts JLCPCB does not have (consign), per board
| Ref | Part | Qty/board | Where (stock seen 11 Dec 2026) |
|---|---|---|---|
| U4 | MAX17260SETD+T | 1 | DigiKey (about 23,600, Dec 2026) |
| U12 | AT42QT2120-XU (TSSOP-20) | 1 | Microchip direct / Farnell / Newark (about 1,100-1,400) |
| J1 | Same Sky UJ20-C-H-G-MSMT-1A-P16-TR-67 | 1 | Mouser (1,308), DigiKey (1,717) |
| J3 | Same Sky SJ-3552B-MSMT-TR-67 | 1 | DigiKey / Mouser (check) |
| SW2-SW4 | Panasonic EVP-AKE31A | 3 | DigiKey (44,428) |
| R8 | 10 mOhm 1 % 0603 (e.g. Yageo PF0603FRF7W0R01L, est MPN) | 1 | DigiKey / Mouser (check the MPN) |

## 6. What Samrat must buy (not on the board order)
| Item | Qty | Note |
|---|---|---|
| Li-Po cell 603450, 1,200 mAh, PCM, 10k NTC lead, JST SH 3-pin plug | 2 | ask the seller for the NTC lead and the plug pin order (1 = ?); check against J2 before you connect |
| OLED 1.5 in 128 x 128 SSD1351, 30-pin 0.5 mm FPC (UG-2828GDEDF11 type) | 2 | check the FPC pin 1 side against J4 |
| Molex 2069940100 FPC antenna (15.4 x 6.4 mm, side feed, 100 mm cable, u.FL; case rev 3c, CR-P2-7) | 2 | DigiKey / Mouser (stock not checked 11 Dec) |
| Micro speaker type 1511, 8 ohm, 0.5-1 W, wire leads | 2 | part not chosen (section 2 item 9) |
| Vybronics VG0832012 LRA | 2 | DigiKey UK |
| 4 mm 4-leg metal dome, 1.6 N, + 0.1 mm dome tape | 5 | part not chosen |
| M1.4 screws (length from case CAD), 4 per case | 8 | |
| O-ring cord 1.0 mm (SLA/CNC) or 1.5 mm (A1), side-key O-rings 1.5 x 0.5 mm | 1 m / 6 | |
| 0.5 mm silicone mic ring (die-cut), Gore GAW348 vent | 2 / 2 | case CR-P4-3 |
| 0.5 mm polycarbonate lens 31 x 31 mm, screw-hole covers 4.0 mm | 2 / 8 | |
| microSD card (any, 8-32 GB) | 1 | |
| ESP32-S3-DevKitC-1 N16R8 | 1 | for the DevKitC tests before the board arrives |
| Tag-Connect TC2030-NL cable (optional) | 0-1 | USB-C programming is the main path |

## 7. Samrat's steps on 16 Jan (about 2 h, blocks of 90 min or less)
1. Read section 2. Stop if any line is open (except item 2 if you accept it).
2. In KiCad 9 on the PC: open `04-pcb/rev4e/mote.kicad_pcb`, run DRC. Expected: 0 unconnected, 28 errors, all copper_edge_clearance on J1 / J3 (5 min).
3. Print the board 1:1 or use the STEP to check J1 and J3 in the case (20 min).
4. Upload the Gerber zip, BOM and CPL to JLCPCB. Read the DFM result. Check every rotation in the placement viewer (30 min).
5. Check stock and price. Write "approve order" in the project chat. Then pay.

## 8. Case print settings (est; Bambu Lab A1, PETG translucent)
- Use `02-case/stl/A1_PETG_*.stl` (A1 variant has thicker walls: side 3.6, front 1.2, back 1.6 mm).
- Nozzle 0.4 mm, line width 0.42 mm (walls are multiples of 0.42 mm), layer 0.12 mm for the front tub (thin wheel skin), 0.2 mm for the lid and hatch.
- Walls: as many as fill the wall (no infill gaps); infill 100 % for the plungers.
- PETG: nozzle 240-250 C, bed 70-80 C, textured PEI, cooling 30-50 %. Print the front tub face down; supports only where the slicer shows overhangs above 50 degrees.
- Sealed prototypes: SLA variant (`SLA_sealed_*`), 50 um layers, tough resin. "Designed for IP67, not yet tested."
