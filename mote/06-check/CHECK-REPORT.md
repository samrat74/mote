# Mote V1: independent check (package C / P6), 11 Dec 2026

Planned hardware. Not yet built. This thread did no design work. Pass or fail comes from tool output or from a named vendor document. "est" = estimate. "NOT VERIFIED" = no tool or document checked it here.

## 1. Gates G1-G12 (re-run by this thread, not copied from the PCB thread)

Board: see section 9 (final board at about 06:15 UK). Command: `04-pcb/scripts/gates.py <board> 01-schematic/mote.net <outdir>` with KiCad 7.0.11 (pcbnew API), plus `06-check/scripts/order_files.py` for G12.

Re-run at 04:45 UTC on the 04:37 board (before the last route): the result was the same as `04-pcb/out/gates.md` item for item (G1 PASS, G2 39 FAIL, G3 FAIL, G4 PASS, G5 PASS at 0.3 mm, G6 PASS, G7 FAIL, G9 FAIL). The PCB thread's gate output is repeatable.

| Gate | Result (re-run by P6 at 05:48 UTC, rev 4d (last board), md5 2c5c11de, main 321df96) |
|---|---|
| G1 netlist | PASS: 424 pad-net pairs, 0 diffs |
| G2 unconnected | **FAIL: 9** (5 signal: CODEC_MICBIAS, SPK_P, SYS at U6, VBAT x2 at U4; 4 GND) |
| G3 DRC | **FAIL: 10 errors**: copper_edge_clearance 9 (OLED tracks at the FPC slot ends, J1 S1 PTH pads at the notch, J3 pad 5), hole_clearance 1 (U9). 132 lib warnings (harmless). |
| G4 DRC repeat | PASS: 151 = 151 items |
| G5 power widths | PASS (SYS/VBAT/VBUS >= 0.4 mm except short neck-downs at pads) |
| G6 planes | PASS |
| G7 USB pair | **FAIL**: D+/D- mismatch 1.46 mm (limit 0.15). Full speed 12 Mb/s, effect est none. |
| G8 antenna | PASS (case CAD est, 18 mm from cell) |
| G9 2D keep-outs | PASS, 11 keep-outs; 3D NOT run |
| G10 DFM | NOT RUN (JLCPCB upload, 16 Jan) |
| G11 footprints | 1 PASS, 1 FIXED, 4 NOT VERIFIED. **J1: 4 shell pads were removed in rev 4c (CR-P4-11); the PCB thread agrees this is an order blocker.** If the real part has shell legs there, the board does not hold the connector well, or the part does not fit. Check against the Same Sky drawing before the order. |
| G12 BOM/CPL | PASS: 51 lines, 104 placed, 8 consign, 6 hand-fit; CPL rotations NOT checked |

Tool output files: `06-check/final-gates/` (gates.md, drc_final.txt, order_files_output.txt). This agrees with the PCB thread's own `04-pcb/out/gates.md` on every gate.

## 2. G11 footprint audit (custom "est" footprints against vendor drawings)

The cloud network blocks ti.com, espressif.com, hirose.com, sameskydevices.com and industrial.panasonic.com. Vendor PDFs were read as text through the search tool. Dimensions that are only in drawing images could not be read.

| Ref | Footprint | Source used | Result |
|---|---|---|---|
| U1 | ESP32-S3-WROOM-1U (centre GND pad + 40 edge pads) | KiCad 7 official library `RF_Module:ESP32-S3-WROOM-1U` (made from the Espressif data sheet) | **PASS**: 62 of 62 pads agree in number, position and size (script, `06-check/scripts`, U1 is on the back side, mirror applied). |
| U5 | TPS62840 DLC (VSON-8 1.5 x 2) | TI SLVSEC6D, DLC0008B "Example board layout": 8X 0.6 x 0.25 mm, 0.5 mm pitch, rows 1.3 mm apart | **FAIL, then FIXED**: old pads 0.575 x 0.35 mm, rows 1.075 mm apart (pads 0.11 mm too far in, 0.15 mm gap between pads). Fixed file `06-check/fixes/TI_VSON-8_1.5x2mm_DLC.kicad_mod`. The PCB thread copied it into its library at 04:48 UTC. Pin order 1-4 / 5-8 agrees with TI. VSET 267k = 3.3 V agrees with TI table 1. |
| J5 | Hirose DM3CS-SF microSD | Hirose DM3 catalogue, "Recommended PCB mounting pattern" (text) | **PARTIAL**: pitch 1.1 mm, signal pad 0.7 x 1.4 mm, shield pads 1.2 x 2.6 mm at 12.9 mm span agree. Pad rows in Y and the CD-switch pads could not be read (drawing image). NOT VERIFIED in Y. |
| SW2-SW4 | Panasonic EVP-AKE31A | Panasonic catalogue ANCTB22E page 2 (text) | **DOUBT**: holes 2 x 0.55 mm at 2.3 mm, tabs at 3.7 mm and terminals at 1.4 mm agree with the part body dimensions. The "PWB land pattern for reference" has values (2-1.5, 2-1.25, 5.44 mm) that are not in the footprint. The footprint can be the part outline, not the recommended land. NOT VERIFIED. |
| J1 | Same Sky UJ20-C-H-G-MSMT-1A-P16-TR-67 USB-C | Same Sky data sheet (11/03/2025), text only | **NOT VERIFIED**: the recommended layout is an image. Text checks that PASS: pin names (A1/B12 GND, A4/B9 VBUS ...) agree with the footprint pads; PCB thickness 1.0 mm agrees with the board (1.0 mm). Board has a mid-mount notch x 40.3-46.6, y 27.7-39.6. Note: footprint name says "P16-67" without "1A"; the BOM part is the "-1A-" type. |
| J3 | Same Sky SJ-3552B-MSMT-TR-67 jack | Same Sky data sheet (09/12/2024), text only | **NOT VERIFIED**: layout is an image. Pin functions (1 sleeve, 2 tip, 3 ring 1, 4 ring 2, 5/6 isolated switch N-O) agree with the netlist. Board notch x 33.8-46.6, y 40.7-46.9 (6.2 mm). |

Other Mote footprints (WSON-10 DLH, TDFN-14, DSBGA-6 YFF, LLGA-5, wheel, dome, pads) were not in the 6-item list and were not audited here.

What Samrat must do (on the PC, 16 Jan, about 20 min): open each vendor PDF for J1, J3, J5, SW2 and compare the KiCad footprint with the "Recommended PCB layout" page. Or download the vendor KiCad footprint (SnapMagic / SamacSys link on the vendor page) and compare.

## 3. G12 BOM (LCSC numbers)
- 28 LCSC numbers added from LCSC/JLCPCB part pages (11 Dec 2026): C4, C5, C8, C10, C12-C19, C24, C25, C27, FB1/FB2, L1, L2, R9, R11, R18-R20, R27, R34/R35, RT1, J2, J4. Table `REF_LCSC` in `01-schematic/bom_gen.py`; `bom.csv` made again.
- Changed choice: FB1/FB2 = BLM15PX601SN1D (C160977, 900 mA). The BLM15AG601 (300 mA) is too small for speaker peaks of about 0.5 A (est).
- No LCSC number found, set to consign: R8 (10 mOhm 0603, e.g. Yageo PF0603FRF7W0R01L, est MPN), SW2-SW4 (EVP-AKE31A). Already consign: J1, J3, U4 (MAX17260), U12 (QT2120).
- J2 = JST SM03B header (C160403), placed by JLCPCB. The cell is bought separately.
- Not placed by JLCPCB (consign n/a): E1 (copper), J6 and SW5 (pads), LS1 and M1 (wires), SW1 (dome, hand fit).
- Low LCSC stock (buy early or accept a substitute): R11 267k (8,100), R20 97.6k (2,300), U6 DAC3100 (913, undated), U10 TPS61046 (130), SW EVP-AKE31A (305, undated).
- RT1 NCP15XH103F03RC is "not for new designs" (Murata). Alternative: NCU15XH103F60RC.

## 4. Netlist against requirements and Espressif rules
| Item | Result | Source |
|---|---|---|
| Firmware pins (`03-firmware/main/board.h`) against U1 nets | **PASS** 28 of 28 | script with KiCad WROOM symbol pin names |
| GPIO35-37 (octal PSRAM on N16R8) not used | PASS | netlist |
| Strapping: GPIO0 R2 pull-up + BOOT pad; GPIO45 R41 100k pull-down (3.3 V flash); GPIO46 and GPIO3 spare, no pull-up | PASS | Espressif S3 strapping table |
| EN: R1 10k + C1 1 uF | PASS | Espressif guide (RC delay) |
| 3V3 at module: C2 22 uF + C3 100 nF | PASS | Espressif guide |
| USB: CC1/CC2 5.1k (R3, R4), USBLC6 ESD on D+/D- | PASS | USB-C spec, netlist |
| I2C addresses: DAC3100 0x18, QT2120 0x1C, LTR-303 0x29, MAX17260 0x36, DRV2605L 0x5A, BQ25186 0x6A: no clash | PASS | design-notes.md, data sheets |
| TPS62840: VSET 267k = 3.3 V; MODE and STOP to GND; EN to SYS | PASS | TI SLVSEC6D table 1 |
| TPS61046: R19 1.5M / R20 97.6k -> 13.0 V (VREF 0.795 V) | PASS. Note: TI asks R2 < 80k; R20 is 97.6k, so FB leakage (200 nA max) can move VOUT up to about 0.3 V (12.7-13.3 V, inside the SSD1351 10-18 V range). L2 Isat 0.88 A > 0.6 A min switch limit; OLED load is about 30 mA (est). | TI SLVSCQ7 7.5, 9.2.2.1 |
| OLED IREF R18 560k -> 12.5 uA at 13 V | PASS | panel spec UG-2828GDEDF11 (R1 560k), SSD1351 8.6 |
| OLED VSL open, BS0/BS1 low (4-wire SPI) | PASS | panel spec |
| Jack: tip HP_L, ring 1 HP_R, sleeve + ring 2 GND, switch 5-6 to CODEC_GPIO1 (low = plug in) | PASS | Same Sky pin table |
| R1.6 JEITA: charger TS pin uses RT1 on the board, not the cell NTC (cell NTC goes to the gauge) | **NOTE**: charger stops on board temperature, not cell temperature. Firmware can stop charge from the gauge temperature. Decide at bring-up. | netlist |
| R2.6 text (module antenna at board edge) | OUT OF DATE: replaced by WROOM-1U + FPC antenna (Samrat, 10 Dec). Update requirements.md. | |
| UART0 TX/RX are the PDM mic pins (GPIO43/44) | NOTE: boot log toggles PDM CLK. Logs go over USB (R4.6). OK. | |
| Host unit tests (03-firmware/test_host) | **PASS** 12 of 12 (re-run here, ctest) | |
| PC tool tests (05-tools) | **PASS** 5 of 5 (re-run here, pytest) | |
| Firmware build for the board | NOT RE-RUN here (Espressif hosts blocked; A3 thread built it with ESP-IDF 5.5.1) | 03-firmware/STATUS.md |

## 5. Case fit
- Board outline 46.6 x 72.0 x 1.0 mm in `02-case/board_outline.json` = board Edge.Cuts 46.7 x 72.1 mm bbox (0.1 mm = line width). PASS.
- G8 antenna: FPC antenna 18 mm from the cell (case CAD) >= 12 mm. PASS (CAD, est). Open: antenna 2.1 mm from the microSD shell (case fault 1). Range test on the A1 print.
- G9: only 2D keep-outs are checked by script. Part heights (3D) are NOT checked: no 3D models in cloud KiCad 7. Tallest back parts (data sheet heights): WROOM-1U 3.2 mm, USB-C 2.9 mm (mid-mount, part below board), LRA 3.2 mm (est), speaker 3.5 mm (bottom band); parts zone 3.6 mm. NOT VERIFIED in 3D.
- Open case change requests: CR-P4-8 (OLED flex length after J4 turn), CR-P4-10 (light window 1.5 mm left).
- Mic: board sound hole (NPTH 0.8 mm) at (4.6, 8.28); case seal ring centre (4.8, 7.8). Offset 0.5 mm (est): inside the 1.8 mm seal radius, but check in CAD.

## 6. Power model
`00-requirements/bmodel.py` not changed (no silent changes). Standby in the model = 1.2 mA (est). Data-sheet sum for deep sleep with the final parts is much lower (est about 0.1 mA: S3 deep sleep, QT2120 low-power scan, MAX17260, BQ25186, TPS62840 60 nA). The model is on the safe side. Measure on the DevKitC (R1.3, R1.7).

## 7. Faults found (for Samrat; none changed in silence)
Big:
1. PCB routing not finished (see section 9).
2. Four connector/switch footprints (J1, J3, J5 Y rows, SW2-SW4) are not verified against vendor drawings.
3. U11 (light sensor) is the only part on the front: JLCPCB needs two-sided assembly (extra setup fee, est about US$25-30) or hand soldering of a 2 x 2 mm ODFN (hard).
4. Vias in the metal-dome pads (SW1) and in the wheel area: the dome needs a flat surface. Order "via covered" (tented) at least; "epoxy filled and capped" is better under the dome (cost: check on the JLCPCB page).

Small (fixed here):
5. TPS62840 DLC land pattern (fixed, in the PCB library).
6. 28 missing LCSC numbers (added). FB1/FB2 current rating (changed).
7. J2 BOM line made the header placeable (was "n/a").

## 9. Final board (rev 4d, 11 Dec 05:45 UTC, last board of the night)
The board is **not ready to order**. Tool output: G1, G4, G5, G6, G9, G12 PASS; G2 (9 open), G3 (10 DRC errors), G7 FAIL; G10 not run; G11 partly open. My numbers agree with the PCB thread's gates.md (same script, same board).
To close: route CODEC_MICBIAS, SPK_P, SYS at U6 (codec has no power without it), VBAT x2 at U4; join 4 GND pieces; clear 10 DRC errors; tune D+/D- or accept in writing; confirm J1 shell pads (CR-P4-11). If the PCB thread saves a newer board, re-run `gates.py` and `order_files.py`.
