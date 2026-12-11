# P4 change requests (10 Dec 2026)

| # | To | Change | Reason |
|---|---|---|---|
| CR-P4-1 (DONE by P2 rev 2) | P2 case | **The jack notch cut the touch wheel.** Notch x 33.8-46.6, y 20.2-26.4. Wheel radius 17 mm at (23.3, 18.3) reaches x 38.2-40.3 at these y values. Move the jack to the right wall at y about 42-48 (between USB-C and module), and move the light-sensor window (now x 41.2-43.2, y 43.8-45.8) to about (43, 28). Also check: a mid-mount jack and USB-C stick out of the board front. The board front is bonded to the front wall. | Wheel electrodes must be complete circles (Microchip QTAN0079). |
| CR-P4-2 | P2 case | OLED connector FH12-30S courtyard is 21.1 x 7.9 mm (x 13.3-34.4, y 28.1-36.0), not 18 x 4. | KiCad footprint size. |
| CR-P4-3 | P2 case | Mic IM72D128 is bottom-port: board hole at (4.6, 7.6). The case needs a sealed sound channel from this hole to a port on the bottom or left wall near x 4.6. The mic cannot sit under the wheel. | Wheel copper covers the bottom centre. |
| CR-P4-4 | P1 / P2 | Side keys: KMR7 is a top-pushed key. On the board back near the left edge it cannot be pushed from the side wall. Use a side-pushed IP67 key or a lever in the case. Centre key: KSC3 is 3.5 mm tall on the board front, but the board front is bonded to the front wall. Use a metal snap dome on F.Cu pads (P2 design says "dome"). | Mechanical fit. |
| CR-P4-5 | P1 BOM | Netlist changed by P4 (`mote_skidl.py`, `mote.net`, `mote_nets.txt` re-made): BQ25186 pins fixed; jack has 6 pins; jack detect to CODEC_GPIO1 with new R40 100k pull-up; microSD detect has 2 pins. Add R40 (100k 0402) to `bom.csv`. | CR-6 pin check. |
| CR-P4-6 | P3 firmware | Jack detect: codec GPIO1 as input (page 0 reg 51 = GPI), **low = plug in**. microSD detect GPIO48: **high = card in** (DM3CS switch is closed without a card). | New netlist. |
| CR-P4-7 | Samrat (antenna) | See STATUS.md section "Antenna". Recommendation: accept and test, with ESP32-S3-WROOM-1U (same pads) plus a small FPC antenna as the fall-back. | No better place for the antenna in this outline. |
