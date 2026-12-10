# P1 design notes: checks and choices (10 Dec 2026)

Status: Planned hardware. Not yet built. All costs and currents are est.

## 1. Pin map check (ESP32-S3-WROOM-1-N16R8)
Source: KiCad RF_Module:ESP32-S3-WROOM-1 symbol (module DS), Espressif module DS.
- Module pads 13/14 = GPIO19/20 = USB D-/D+. OK.
- GPIO35, 36, 37 are used by octal PSRAM in R8 modules. Not used. OK.
- N16R8 has 3.3 V flash, so GPIO45 must be low at reset (VDD_SPI strap). GPIO45 is spare with no load. OK.
- GPIO47/48 are 3.3 V I/O on N16R8 (they are 1.8 V only on R16V modules). OK for microSD.
- GPIO39-42 are JTAG pins only if pad JTAG is selected by eFuse. Default is USB-JTAG. OK.
- GPIO43 (U0TXD) sends the ROM boot log, so the PDM clock toggles at boot. This is harmless. The mic DATA pin is high-Z without a clock (IM72D128 DS), so UART recovery on GPIO44 still works.
- Keys (7, 15, 16, 17) and touch INT (4) are RTC GPIOs. Wake from light and deep sleep is possible. OK.
- Pins used: 29 of 33. Spare: 0 (boot pad), 3, 45, 46 (strap pins, test pads only).

## 2. I2C addresses (7-bit), all from data sheets
DAC3100 0x18, AT42QT2120 0x1C, LTR-303ALS 0x29, MAX17260 0x36 (0x6C 8-bit), DRV2605L 0x5A, BQ25186 0x6A. No conflict. Pull-ups 2.2k to 3V3.

## 3. Codec clock check (TLV320DAC3100, DS SLAS671C)
Rules: PLL_CLKIN/P = 512 kHz-20 MHz (D = 0); 80 MHz <= PLL_CLK <= 110 MHz; 4 <= R x J <= 259; DAC_MOD_CLK <= 6.758 MHz.
Source: BCLK = 64 x fs (16-bit or 32-bit slots, stereo). P = 1, R = 1, J = 32, D = 0, NDAC = 8, MDAC = 2, DOSR = 128.

| fs | BCLK | PLL_CLK | DAC_MOD_CLK | DAC_fs |
|---|---|---|---|---|
| 48 kHz | 3.072 MHz | 98.304 MHz | 6.144 MHz | 48.000 kHz |
| 44.1 kHz | 2.8224 MHz | 90.3168 MHz | 5.6448 MHz | 44.100 kHz |

Result: both rates work exactly from one clock tree with integer J. No resampling is needed (R4.4 PASS on paper). The ESP32-S3 has no audio PLL, so its MCLK has jitter; BCLK as PLL input is the usual fix (Adafruit and TI E2E use it). Firmware: page 0 reg 4 = 0x07 (BCLK -> PLL -> CODEC_CLKIN). P3 must confirm on the bench.

## 4. Choices
| Item | Choice | Why |
|---|---|---|
| 3.3 V buck | TPS62840DLCR (750 mA, 60 nA Iq, 100 % mode), VSET 267k = 3.3 V | S3 Wi-Fi peak about 355 mA; Iq is near zero for standby. LCSC 5,964 (Oct 2026). Second source: TLV62569 (35 uA Iq) |
| Codec analog rail | TPS7A2033 (7 uVrms, 6.5 uA Iq) from SYS | Separate analog domain (Rhythm idea) |
| Codec core rail | TLV75518 (1.8 V) from 3V3 | DS needs 1.8 V DVDD |
| Microphone | Infineon IM72D128 (PDM, IP57, 72 dB SNR, 4 x 3 mm) | Water resistant itself, which helps the IP67 aim |
| Speaker | 15 x 11 mm, 8 ohm, 0.5-1 W micro speaker (type 1511) | Fits a 15.2 mm case; DAC3100 gives 1.6 W into 8 ohm max. Exact part chosen with P2 |
| Cell | 603450, 1,200 mAh, 6.0 x 34 x 50 mm, PCM, 10k NTC lead | Stock size near the E1 decision |
| Boost | TPS61046, 10 uH, FB 1.5M / 97.6k = 13.0 V | From V9 |
| OLED connector | Hirose FH12-30S-0.5SH (or BuyDisplay 30p ZIF) | Panel uses 30-pin 0.5 mm FPC |
| ESD | USBLC6-2SC6 on D+/D-/VBUS; 10 nF on keys | USB 2.0 rated |

## 5. Not done in P1
- KiCad schematic file: KiCad cannot be installed here, and KiCad cannot draw a schematic from a netlist. Use `mote.net` in Pcbnew (File > Import > Netlist). The SKiDL file is the schematic source.
- Custom footprints (names start with "Mote:"): see STATUS.md.
