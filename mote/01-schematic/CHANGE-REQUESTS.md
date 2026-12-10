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

Open (not a change, but a risk): microSD VDD is always on (idle current of some cards is 0.1-0.3 mA). No free GPIO for a load switch. P3 must put the card in sleep. If the standby test fails, use GPIO45 (strap pin; low at reset is OK) for a P-FET switch.
