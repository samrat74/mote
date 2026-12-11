# P1 change requests to shared files (10 Dec 2026)

P1 did not change `00-requirements/`. The coordinator must approve these changes.

| # | File | Change | Reason (source) | Who is affected |
|---|---|---|---|---|
| CR-1 | pinmap.md, power rails | Codec DVDD is **1.8 V**, not 3V3. Add a 1.8 V LDO (TLV75518). IOVDD stays 3V3. | TLV320DAC3100 DS: DVDD 1.65-1.95 V | P4 (one more SOT-23-5) |
| CR-2 | pinmap.md | Remove I2S MCLK. GPIO39 becomes **AUDIO_PWR_EN** (switches the codec LDOs, 100k pull-down). Codec PLL uses BCLK. | PLL check below. Saves a pin and cuts standby current | P3 (codec init: PLL_CLKIN = BCLK) |
| CR-3 | pinmap.md, power rails | Codec AVDD + HPVDD from TPS7A2033 (from SYS). SPKVDD from SYS. | Rhythm idea; DS: SPKVDD >= AVDD (true, LDO output < input) | P4 |
| CR-4 | interfaces/P2 | Cell = **603450, 1,200 mAh, 6.0 x 34 x 50 mm** (+ about 3 mm PCM). Cell slot needs about 6.5 x 35 x 54 mm. Lead: JST SH 3-pin with 10k NTC. | Stock cell size (crazell.com 603450) | P2 (case), P4 |
| CR-5 | pinmap.md, I2C table | MAX17260 = 0x36 (DS 8-bit 0x6C), BQ25186 = 0x6A (DS). Mark all six addresses "data sheet checked". | ADI DS ordering table; TI DS 6.3.16 | none |
| CR-6 | (P4 / P6 action) | Check these pin numbers on the real drawings before layout: BQ25186 pins 1, 2, 5, 10; DAC3100 pin 6 (WCLK); AT42QT2120 pins 8-11; OLED FPC pins 2-5, 15-24, 28; jack pins; microSD detect pin. | Data sheet tables were partly unreadable from the cloud | P4, P6 |
| CR-7 | requirements R1.5 / bmodel.py | Charge current: set ICHG 500-600 mA (0.5C of 1,200 mAh). Input limit 500 mA (USB default) or 1 A on a USB-C 1.5 A source. | Cell standard charge 0.5C | P3 (power manager) |
| CR-8 | pinmap.md | BQ25186 reads its TS pin only on USB. So two NTCs: board NTC RT1 (touching the cell) on BQ25186 TS; cell NTC lead on MAX17260 TH. | TI DS table 6-7 (TS only in charger mode) | P2 (NTC near cell), P3 |

| CR-9 | pinmap.md (GPIO45) | GPIO45 = SD_PWR_EN (TPS22917 load switch, high = card on, R41 100k pull-down keeps it low at boot = 3.3 V flash strap). Firmware: set high, wait 5 ms, then init card. Before off: unmount, set CMD/CLK/D0-D3 to input, then set low. | E25 (Samrat, 11 Dec) | P3 |
| CR-10 | keys | Side keys SW2-SW4 = Panasonic EVP-AKE31A (IP67 side push). Centre key SW1 = 4 mm metal dome on F.Cu. Mechanical data in KEYS.md. | E26 (Samrat, 11 Dec) | P2/A2 (case), P4 (footprints) |

Closed 11 Dec: the "microSD VDD always on" risk. E25 added the load switch (see CR-9).

## 11 Dec 2026 (afternoon): fast charge F1 (Samrat 16:24)
| # | File | Change | Reason | For |
|---|---|---|---|---|
| CR-11 | pinmap.md (GPIO3) | GPIO3 = CC_SENSE (ADC1_CH2): R42/R43 100k 1% from CC1/CC2 to CC_SENSE, C41 10 nF to GND. Spare GPIO now: 0, 46. Never burn EFUSE_STRAP_JTAG_SEL (GPIO3 then becomes a JTAG strap). | USB-C source current detect for 1 A charge | P3, P4 |
| CR-12 | requirements R1.5 (supersedes CR-7 charge rate) | Charge 1000 mA (BQ25186 max) with ILIM 1050 mA only when the source shows Rp 1.5 A or 3 A and the cell is 10-40 C. Else 550 mA / 500 mA. | Samrat F1; cell 1C max (AKYGA/Cellevia 603450 sheets), BQ25186 DS SLUSF69A | P3 |
| CR-P1-F1 | P4 layout | U3 BQ25186: EP to GND with >= 6 vias 0.3 mm into the inner GND plane, GND copper pour >= 25 mm2 round U3 on both outer layers if room. VBUS, IN, SYS, VBAT tracks >= 0.5 mm (outer) or planes. R42/R43/C41 near U1 GPIO3 pad (CC lines may be long; CC_SENSE short). U3 should not sit directly over the cell centre if a choice exists; RT1 stays on the cell. | 1.3-2 W in a linear charger at 1 A | P4 (PC session) |
