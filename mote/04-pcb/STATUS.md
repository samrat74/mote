# P4 status (10 Dec 2026, about 00:10 GMT 11 Dec)

Planned hardware. Not yet built. All sizes are est unless a data sheet is named.

## Done
1. **Tools.** KiCad 9 PPA host is blocked from the cloud. Installed **KiCad 7.0.11** (Ubuntu apt: pcbnew Python, kicad-cli) and **Freerouting 2.1.0** (Java 21 runs). The board file opens in KiCad 9. KiCad 7 kicad-cli has no DRC command; DRC runs through `pcbnew.WriteDRCReport`.
2. **Pin check (CR-6)**, on data sheets read through a web reader:
   - **BQ25186: P1 pins were wrong.** TI SLUSF69A table 4-1: SYS 1, BAT 2, /PG 3, /CE 4, GND 5, TS/MR 6, SDA 7, SCL 8, /INT 9, IN 10. P1 had IN 1, GND 2, BAT 5, SYS 10. **Fixed.**
   - **Jack SJ-3552B: P1 had 4 pins; the part has 6** (Same Sky DS p.2): 1 sleeve, 2 tip, 3 ring 1, 4 ring 2, 5 isolated tip, 6 isolated switch (N-O). **Fixed**: 1, 4, 5 = GND; 2 = HP L; 3 = HP R; 6 = jack detect to codec GPIO1 + new R40 100k pull-up (before, the detect went to a test point only).
   - **microSD DM3CS: detect switch has 2 terminals**, closed without a card (Hirose catalog). **Fixed**: pin 9 = SD_CD, pin 10 = GND.
   - TLV320DAC3100 pin 6 = WCLK: correct (TI SLAS671C). AT42QT2120 pins 8-11 = KEY1, KEY0, VSS, VDD: correct (Microchip table 1-1). OLED FPC pins 2-5, 15-24, 28: correct (BuyDisplay drawing and Waveshare schematic).
   - Files changed (brief allows it): `01-schematic/mote_skidl.py`, `mote.net`, `mote_nets.txt`. 127 parts, 90 nets, 0 SKiDL errors.
3. **Footprints**: 13 in `lib/Mote.pretty`, all load in pcbnew.
   - Same land as a KiCad library part (good): MAX17260 TDFN-14, TPS61046 DSBGA-6, IM72D128 LLGA-5.
   - From data-sheet numbers: BQ25186 WSON-10 (TI DLH0010A), 34 mm 3-channel interpolated wheel (0.6 mm gaps, 12 mm centre hole), pad pairs.
   - **est, P6 must check against the vendor drawing before an order:** USB-C UJ20 (standard 16P land; mid-mount tabs not checked), jack SJ-3552B (pad places guessed), microSD DM3CS (catalog numbers only), TPS62840 DLC (KiCad VSON-8 1.5x2 land), KSC3, KMR7.
   - EasyEDA/LCSC models could not be fetched (host blocked).
4. **Antenna (CR-P2-3) test.** No better place in this outline:
   - Right strip (now): 1.5 mm from the cell side; about 4.8 mm in 3D.
   - Bottom band: the antenna end is 18 mm wide. The 34 mm wheel copper covers x 6.3-40.3 of 46.6 mm. No 18 mm strip at the edge is free of wheel copper.
   - Top edge: the cell goes to y 71.9. Worse.
   - Note: a 503450 cell has the same 34 x 50 mm face as 603450. It gives only 1 mm more height gap. A case 5 mm wider gives about 6.5 mm.
   - **Recommendation: accept and test.** The WROOM-1U has the same 40 edge pads (KiCad footprints; the centre GND pad differs a little, P6 to check). If the range test fails, fit a WROOM-1U and a small FPC antenna on the inside of the bottom wall, about 12 mm or more from the cell. No board change.
5. **First placement** `out/mote.kicad_pcb` (4 layers, 1.0 mm, outline from 02-case). All 127 parts placed. Module, connectors, keys, wheel and speaker/LRA pads at the P2 places. Passives packed around their chip. Net classes: 0.1 mm clearance, 0.15 mm track, vias 0.4/0.2.

## Not done
- **Routing, DRC to 0, Gerbers, BOM/CPL, STEP and fit check.** These wait for Samrat's antenna choice (P2 card). Routing before the answer could be lost work.
- CR-P4-1 is closed: P2 rev 2 moved the jack to y 40.8-46.8 and the light sensor to (41.8, 69.8). Placement re-made on the rev 2 outline (11 Dec). P2 notes the jack is now 3.3 mm from the antenna zone.

## DRC of the placement (out/drc_place.txt)
- 333 unconnected (normal, not routed).
- Known (rev 2 outline): jack J3 est pads touch C18/C19 and the notch edge (est jack land); J1 USB-C holes near the notch edge (est land); U11 light-sensor pads 0.2 mm from the antenna cut and top edge; U9 mic hole near the edge; SW1 inside the wheel courtyard (on purpose). The wheel is now clear of all notches.
- All other placement clearances: 0.

## What P6 must check
- The est footprints (list above), against vendor drawings.
- The new netlist (BQ25186, jack, microSD detect).
- USB 90 ohm pair: on JLC 1.0 mm 4-layer, about 0.25 mm track / 0.2 mm gap on F/B over In1 GND (est; use the JLCPCB impedance tool).
