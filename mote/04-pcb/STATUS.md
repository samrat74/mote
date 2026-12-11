# P4 status: PAUSED by Samrat (10 Dec 2026, 23:40 GMT)

Read this first. The work stopped before routing. The full plan to continue is in section "Plan to continue" at the end.

## Changes after the first pass (10 Dec, 23:37-23:40)
- **Antenna decision (Samrat, 23:37): ESP32-S3-WROOM-1U-N16R8 (LCSC C3013946) + FPC antenna (Molex 1461530050, in P1 bom.csv) on the bottom wall.** U1 changed in `01-schematic/mote_skidl.py` and `mote.net` (re-made, 127 parts, 90 nets, 0 errors). Footprint `RF_Module:ESP32-S3-WROOM-1U` is in the KiCad library (checked). Same 40 edge pads as WROOM-1.
- `scripts/place.py` places the 1U body at x 21.1-40.3, y 49.6-68.8, u.FL end to +x. It uses the KiCad courtyard of the 1U (no antenna rule area).
- `scripts/prep_route.py` (new, not yet used for a real route): In1 GND plane (solid, hatched under the wheel), F.Cu no-track area over the wheel, Power and USB classes written into the DSN, In1 marked as a plane for Freerouting.
- Wheel electrodes: solder mask now covers them (F.Cu only).
- **P2 rev 3 outline (23:40) is NOT yet in the placement.** The antenna cut-away is gone; new keep-outs `uFL_plug_clearance` (x 38.5-40.9, y 56.8-61.2) and `coax_route`; speaker now y 6.6-17.6; cell edge x 38.3. `place.py` still reads the key `antenna_zone` and fails on rev 3: remove that key from BLOCK and add the new keep-outs.
- `out/mote.kicad_pcb` and `out/place.png` are from the rev 2 outline with the old WROOM-1. Re-run `place.py` first.

## First-pass record (10 Dec 2026)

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

## Plan to continue (routing and checks)

Research (10 Dec 2026, sources: JLCPCB "Can PCB autorouters deliver production-ready designs?" Sep 2026; goforfab "Using Freerouting with KiCad" Jul 2026; Gerber3D AI-autorouting comparison Dec 2026; ProtoFlow review guide 2026). All say the same: **rules first, hand-route the critical nets and lock them, autoroute only the rest, then review every net. A clean DRC only proves the router obeyed the rules.**

### A. Set-up (about 15 min, est)
1. Update `place.py` to P2 rev 3 (`board_outline.json`): new keep-outs, speaker y 6.6-17.6, u.FL plug area free of parts. Re-run `gen_footprints.py`, `place.py`. Placement DRC: 0 overlaps except the known est-land items.
2. Check the u.FL end of U1 points to +x (plug inside x 38.5-40.9, y 56.8-61.2) on the image.
3. Rules (JLCPCB 4-layer, with margin): track/clearance 0.1/0.1 mm min; default 0.15 mm; Power class 0.3 mm (VBUS, SYS, VBAT, +3V3, GND, SPK_P/M, +13V_OLED, BOOST_SW, BUCK_SW, AVDD_3V3, +1V8_CODEC); vias 0.4/0.2 (power 0.5/0.25); no via in pad; copper to edge 0.3 mm. Stack-up JLC04101H-7628 (est): use the JLCPCB impedance tool for the USB pair (about 0.25 track / 0.2 gap on B.Cu over In1, est).
4. Layers: F.Cu signals outside the wheel only; In1 solid GND (hatched under the wheel only); In2 signals + 3V3 pour after routing; B.Cu parts + signals + GND pour.

### B. Hand-route by script, then lock (about 40 min, est)
Route these with pcbnew Python (PCB_TRACK/PCB_VIA), mark them locked, so Freerouting keeps them:
1. Buck TPS62840: SW node to L1 and the input cap loop as short as possible on B.Cu; FB/VSET short; GND to In1 with 2+ vias at the cap.
2. Boost TPS61046: same rules for SW, L2, diode/output cap; FB divider at the chip; +13V to J4 pin 2 at 0.3 mm.
3. Charger BQ25186: IN, SYS, BAT at 0.3 mm with caps at the pins (TI layout 9.1); NTC ground near pin 5.
4. USB: J1 -> U2 (ESD at the connector) -> U1 pins 13/14 as a pair, same layer, no layer change if possible, In1 solid below; length difference < 0.15 mm.
5. I2S (BCLK, WS, DOUT) and OLED SPI: short, on B.Cu or In2 with In1 below; no crossing of plane gaps.
6. Codec analog: AVDD, HPL/HPR, SPK_P/M away from the buck and boost; AVSS/thermal pad to In1 under the codec only (one return region; no split plane, per TI layout note).
7. Wheel: electrode vias to U12 KEY0-2, each trace short and the same layer (In2), with series resistors at U12 if P1 adds them.

### C. Autoroute the rest (about 20 min run, est)
`prep_route.py` -> `mote.dsn` -> `java -jar freerouting-2.1.0.jar -de mote.dsn -do mote.ses -mp 60 -mt 4 --gui.enabled=false` -> `pcbnew.ImportSpecctraSES`. Freerouting 2.1.0 jar downloads from github.com releases (works from the cloud); its telemetry host is blocked (harmless).

### D. Checks before "done" (Samrat asked: check it works)
1. Refill all zones, then DRC (`pcbnew.WriteDRCReport`) with the JLCPCB rules: **0 errors, 0 unconnected**; read every warning.
2. Netlist against board: script compares every pad net in the board with `mote.net` (all 127 parts, 90 nets).
3. In1 view: plane nearly solid; no via rows that cut it into strips; no slot under USB, I2S, SPI.
4. Power: track width vs current (IPC-2152 calculator; SYS 1 A, VBUS 1 A, speaker 0.5 A); via count on power nets.
5. Via count per signal net (flag > 2 layer changes); USB pair length match; I2S/SPI lengths.
6. Antenna/RF: no copper or parts in the u.FL plug area; coax path free (P2 `coax_route`).
7. Touch wheel: no F.Cu tracks in the wheel; In1 hatched below; KEY traces < about 30 mm (est) and away from switching nodes.
8. Fit: board + part heights against P2 rev 3 (`layout.py` envelopes); parts over the cell < 3.4 mm.
9. Outputs: Gerbers + drill (zip), JLCPCB BOM and CPL files, STEP, PNG of each copper layer. Open the Gerbers in a viewer (gerbv) to look.
10. Write the result in this file; push to branch `claude/project-thread-nfpi9f`; P6 does the independent check.

### Open items that are not routing
- est footprints (USB-C, jack, microSD, TPS62840 DLC, KSC3, KMR7) need vendor drawings (P6).
- CR-P4-4 side keys and centre dome; CR-P4-6 firmware detect polarity.
- P2 rev 3: FPC antenna is 2.1 mm from the microSD socket (P2/P6 to judge).
