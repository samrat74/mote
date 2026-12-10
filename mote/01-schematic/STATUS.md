# P1 status (10 Dec 2026, about 23:45 GMT)

Done:
- `mote_skidl.py` (SKiDL 3 source) -> `mote.net` (KiCad netlist, 126 parts, 91 nets, 0 SKiDL errors) and `mote_nets.txt` (net list to read).
- `bom.csv`: 58 lines, LCSC numbers, JLCPCB class, stock with source and date, price, consign flag.
- `design-notes.md`: pin map check, I2C check, codec PLL check (48 and 44.1 kHz both OK from BCLK), part choices.
- `CHANGE-REQUESTS.md`: 8 changes for the coordinator (1.8 V codec core rail, MCLK removed, GPIO39 = audio power enable, cell size for P2, and others).

Not done:
- KiCad .kicad_sch file (KiCad not installable here; netlist imports into Pcbnew).
- Custom footprints for P4: Mote:SameSky_UJ20-C-H-G-MSMT-P16-67, Mote:SameSky_SJ-3552B-MSMT-TR-67, Mote:TI_WSON-10_2.2x2mm_DLH, Mote:Maxim_TDFN-14-1EP_3x3mm_P0.4mm, Mote:TI_VSON-8_1.5x2mm_DLC, Mote:TI_DSBGA-6_0.8x1.2mm_YFF, Mote:Infineon_LLGA-5_4x3mm, Mote:Hirose_DM3CS-SF, Mote:CK_KSC3_IP67, Mote:CK_KMR7_IP67, Mote:Wheel_34mm_3ch_interpolated, Mote:Pads_2x_1.5mm, Mote:Pad_Boot_2x1mm. (EasyEDA/LCSC models exist for most of the chips.)

Open faults:
- Pin numbers to check on the drawings before layout (CR-6): BQ25186 1/2/5/10, DAC3100 pin 6, AT42QT2120 8-11, OLED FPC 2-5/15-24/28, jack, microSD detect.
- Stock: DAC3100 (TI and DigiKey 0; LCSC 913, undated), MAX17260 TDFN (consign from DigiKey), TPS62840 (DigiKey 0), USB-C and jack (consign). Stock for TLV75518, LTR-303, IM72D128, FH12 and QT2120-XU was not shown: check in the JLCPCB BOM tool.
- Passive LCSC numbers (C25744, C1525, C52923, C19702, C45783, C25905) are from memory: check in the BOM tool.
- Speaker part number not chosen (size class only).
- microSD power is always on (see CHANGE-REQUESTS).
