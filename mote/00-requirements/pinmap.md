# Mote: shared pin map and buses (P0 draft, 10 Dec 2026)

Module: ESP32-S3-WROOM-1-N16R8 (16 MB flash, 8 MB octal PSRAM). Octal PSRAM uses GPIO35, 36, 37: do not use them. Based on the V9 draft (27 of 33 GPIO). **P1 must check every pin against the ESP32-S3 data sheet and the module data sheet**, and write any change in `01-schematic/CHANGE-REQUESTS.md`. Status: NOT checked against data sheets.

| Function | GPIO | Note |
|---|---|---|
| USB D- / D+ (native USB, programming, logs) | 19 / 20 | |
| OLED SCLK / MOSI / CS / D/C / RES (SPI2, 20 MHz) | 12 / 11 / 10 / 9 / 8 | SSD1351 |
| OLED 13 V boost enable (TPS61046) | 13 | pull-down, boost off at reset |
| I2C SDA / SCL (400 kHz) | 1 / 2 | shared bus |
| Touch INT / charger INT / gauge ALRT | 4 / 5 / 6 | |
| Centre key / side keys x 3 | 7 / 15 / 16 / 17 | RTC pins, wake from sleep |
| Haptic EN (DRV2605L) | 18 | kept from V8/V9; P1 may drop it if space is short (report it) |
| I2S BCLK / WS / DOUT / MCLK | 14 / 21 / 38 / 39 | to TLV320DAC3100 |
| Codec RESET | 40 | |
| microSD CLK / CMD / D0 / card detect | 41 / 42 / 47 / 48 | SDMMC 1-bit (4-bit if pins allow) |
| PDM mic CLK / DATA | 43 / 44 | UART0 pins; logs use USB, so UART0 is free after boot |
| Spare / strapping | 0, 3, 45, 46 | GPIO0 boot key pad; do not load 3, 45, 46 at reset |

## I2C addresses (7-bit)
| Chip | Address | Status |
|---|---|---|
| TLV320DAC3100 | 0x18 | data sheet (earlier research) |
| AT42QT2120 (wheel) | 0x1C | data sheet |
| LTR-303ALS-01 | 0x29 | decisions file; P1 checks |
| MAX17260 | 0x36 | NOT checked |
| DRV2605L | 0x5A | data sheet |
| BQ25186 | 0x6A | third-party source; P1 checks |

## Power rails
| Rail | Source | Loads |
|---|---|---|
| VBUS 5 V | USB-C (IP67 Same Sky UJ20 mid-mount) | BQ25186 |
| SYS 3.5-4.4 V | BQ25186 power path | 3.3 V buck, 13 V boost, codec speaker amp, haptic |
| VBAT | 1,200 mAh cell with NTC | via BQ25186 and MAX17260 sense resistor |
| 3V3 | buck, >= 500 mA (S3 peaks 340 mA on Wi-Fi TX) | S3, logic, touch, sensor, codec DVDD/IOVDD |
| AVDD 3V3 (codec) | separate LDO or filtered from 3V3 | codec analog; keep digital noise out (idea from the Rhythm player) |
| 13 V | TPS61046 | OLED VCC, enable from GPIO13 |

## Accepted changes, 10 Dec 2026 23:30 (from P1 and P2 change requests; these win over the tables above)
- CR-1: codec DVDD = 1.8 V from TLV75518 LDO; IOVDD 3V3.
- CR-2: no I2S MCLK. GPIO39 = AUDIO_PWR_EN (codec LDOs, 100k pull-down). Codec PLL from BCLK (48 and 44.1 kHz both OK, P1 check).
- CR-3: codec AVDD + HPVDD from TPS7A2033 (from SYS); SPKVDD from SYS.
- CR-5: I2C addresses checked against data sheets: MAX17260 0x36, BQ25186 0x6A (others as table).
- CR-8: two NTCs: board NTC touching the cell on BQ25186 TS; cell NTC lead on MAX17260 TH.
- CR-P2-2: USB-C and 3.5 mm jack on the right wall; side keys on the left wall.
- Risk kept open: microSD VDD always on; fallback P-FET switch on GPIO45 if the standby test fails.
- Still open: CR-P2-3 antenna 1.5 mm from the cell (needs a decision or a new module position, see P4).
- E25 (11 Dec): **GPIO45 = SD_PWR_EN.** P-FET (or load switch IC) in series with microSD VDD. GPIO45 is low at reset (strapping: VDD_SPI voltage select, must be low at boot for 3.3 V flash): circuit must be card OFF when GPIO45 is low, and must not pull GPIO45 high at reset. Spare GPIO now: 0, 3, 46.
- E24: U1 = ESP32-S3-WROOM-1U-N16R8 (U.FL). E26: side keys = side-push IP67 parts.
