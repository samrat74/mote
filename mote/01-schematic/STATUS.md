# 11 Dec 2026 afternoon: F1 fast charge (Samrat 16:24)
- Added R42, R43 (100k 1%, CC1/CC2 -> CC_SENSE), C41 (10 nF). GPIO3 = CC_SENSE (was IO3_SPARE; TP31 now on CC_SENSE). R3/R4 now marked 1 %.
- Result: 135 parts, 92 nets, 0 SKiDL errors, no single-pin nets. bom.csv 63 lines, 114 placed parts.
- Why not a Type-C controller chip (TUSB320 etc.): 3 passives on a spare ADC pin do the same job for a sink with no PD; less routing on a board that already has 9 open nets.
- Limits (TI SLUSF69A): ICHG max 1000 mA, ILIM steps 500 / 665 / 1050 mA, IN abs max 1.1 A DC. Cell 603450 max charge 1C = 1200 mA on the AKYGA and Cellevia sheets; their "quick charge" is 0.5C at 10-43 C. DNK sheet says max 0.5C: buy a cell with 1C max charge, or set CONFIG_MOTE_CHG_FAST_MA to the cell's value.
- Heat: linear charger loss = (VIN - VBAT) x ICHG = 1.3 W at 3.7 V, 2 W at 3.0 V. RthJA 68 C/W (JEDEC) -> TREG (thermal loop) will cut the current on a small board. Firmware sets TREG 80 C and drops to 550 mA above 40 C (gauge temperature). Real gain: est 2.4 h -> 1.5 h full charge. Measure at bring-up.

# P1 / A1 status (11 Dec 2026, overnight run)

Done (A1):
- `mote_skidl.py` -> `mote.net` and `mote_nets.txt`: 132 parts, 92 nets, 0 SKiDL errors, no duplicate refs, no single-pin nets.
- `bom.csv` (made by `bom_gen.py` from `mote.net`): 61 lines, 111 placed parts, plus ANT1 (Molex 1461530100, 100 mm cable, consign).
- `KEYS.md` for A2 (case): side key and centre dome data.
- U1 = ESP32-S3-WROOM-1U-N16R8 (LCSC C3013946). ANT1 = Molex 1461530100 FPC (100 mm cable, per A2 CR-P2-4) antenna on U.FL.
- E25 microSD power switch: U14 TPS22917DBVR (C2681320). GPIO45 = SD_PWR_EN, high = card on.
- E26 side keys SW2-SW4 = Panasonic EVP-AKE31A (IP67, side push). Centre key SW1 = 4 mm metal dome on F.Cu pads.
- R40 100k (jack detect pull-up) and the P4 pin fixes (BQ25186, jack, microSD detect) are kept.

Decisions made overnight (Samrat away; each one is easy to change):
1. microSD switch: TPS22917 load switch, not a discrete P-FET. Reason: built-in soft start (C39 1 nF on CT), output discharge (QOD to VOUT), 750k smart pull-down on ON, one SOT-23-6. Change back = replace U14 with a P-FET + gate resistor.
2. GPIO45 boot safety: R41 100k to GND on SD_PWR_EN. GPIO45 is a strapping pin (VDD_SPI voltage); low = 3.3 V flash, which the N16R8 needs. Nothing pulls it high. Card is OFF at boot.
3. Card pull-ups R28-R32 (CMD, D0-D3) now go to SD_VDD, so no current flows into an off card. R33 (SD_CD) stays on V3. C33 10 uF + C34 100 nF moved to SD_VDD. C40 1 uF added on V3 at U14 input. TP30 on SD_VDD.
4. Side key: EVP-AKE31A (3.9 x 2.9 x 1.6 mm, 1.6 N, IP67). Second choice EVP-AT1L1B000. LCSC stock is low (305, undated): buy spare or consign.
5. Centre dome: 4 mm 4-leg dome, 1.6 N, under 0.1 mm tape. No LCSC number: consign or hand fit.
6. WROOM-1U footprint: pad pattern is the same as WROOM-1, shifted 3.15 mm. GND pad 41 to pad 1 offset = 7.02 mm in both. Result: PASS, no change to the GND land or vias.
7. Spare test points moved to TP31+ (TP20 was a duplicate).
8. Basic passive LCSC numbers added from the JLCPCB basic list: C25741 100k, C25900 4.7k, C26083 1M, C15195 10 nF, C14442 1 nF, C25076 100R. Earlier "from memory" numbers (C25744, C1525, C52923, C19702, C45783, C25905) are now checked.

For P3 (firmware), see CR-9 in CHANGE-REQUESTS.md:
- Set SD_PWR_EN high, wait 5 ms (soft start about 1-2 ms + card power-up), then init the card.
- Before card off: unmount, set CMD/CLK/D0-D3 to input (high-Z), then SD_PWR_EN low.

Footprints P4 must make (Mote: library):
- New in A1: Mote:Panasonic_EVP-AKE31A (2 pads + bracket tabs), Mote:SnapDome_4mm_4leg_FCu (1.5 mm centre pad, GND ring).
- From P1: Mote:SameSky_UJ20-C-H-G-MSMT-P16-67, Mote:SameSky_SJ-3552B-MSMT-TR-67, Mote:TI_WSON-10_2.2x2mm_DLH, Mote:Maxim_TDFN-14-1EP_3x3mm_P0.4mm, Mote:TI_VSON-8_1.5x2mm_DLC, Mote:TI_DSBGA-6_0.8x1.2mm_YFF, Mote:Infineon_LLGA-5_4x3mm, Mote:Hirose_DM3CS-SF, Mote:Wheel_34mm_3ch_interpolated, Mote:Pads_2x_1.5mm, Mote:Pad_Boot_2x1mm. (Mote:CK_KSC3_IP67 and Mote:CK_KMR7_IP67 are no longer used.)
- U14 uses the standard Package_TO_SOT_SMD:SOT-23-6.

Not done:
- GitHub push: samrat74/mote is not attached to this thread. Files are in the project folder only.
- KiCad .kicad_sch file (KiCad not installable here; the netlist imports into Pcbnew).

Open faults:
- Stock to check in the JLCPCB BOM tool: DAC3100 (LCSC 913, undated), EVP-AKE31A (305, undated), TLV75518, LTR-303, IM72D128, FH12, QT2120-XU.
- Consign: MAX17260 TDFN, TPS62840, USB-C, jack, antenna, dome.
- Speaker part number not chosen (size class only).
