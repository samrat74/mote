# Mote: decision log, Rev E (10 Dec 2026)

Replaces the decision tables in book PG-DB-010 Rev D (9 Dec 2026). Source files: `knowledge/claude/pocket-gadget-decisions-2026-12-08.md`, `-processor-rescore-2026-12-10.md`, `-claude-code-handoff.md`, `-v8-decisions.md`, `-v9-research.md`. Newer rows win. "S" = Samrat decided. "C" = Claude default, Samrat reviews on 16 Jan 2027.

| # | Date | Item | Decision | By | Replaces |
|---|---|---|---|---|---|
| E1 | 10 Dec | Battery and case | 1,200 mAh cell; case about 15.2 mm thick | S | 5 mm / 600 mAh cell, 10.2 mm case (V10) |
| E2 | 10 Dec | Library container | BWE Studio writes Ogg Opus (.opus); firmware reads it as is; no remux | S | open question (WebM?) |
| E3 | 10 Dec | Processor | ESP32-S3-WROOM-1-N16R8 stays (score 4.00). Fallbacks: RP2350B + RM2 (3.35), hybrid STM32U585 + S3 (3.40). Review if DevKitC flashcard current > 70 mA or Spotify PC test fails | S (re-score by C) | N4R8 (1 Dec) |
| E4 | 10 Dec | Way of work | No nightly sessions. Heavy work in cloud threads on the promo credit (10-16 Dec), then a check before 15 Jan | S | overnight plan |
| E5 | 10 Dec | Code storage | Private GitHub repo "mote" plus `/mnt/project-files/mote/` | S | old cloud workspace (lost) |
| E6 | 9 Dec | Music | Card library is Opus only; offline first; Spotify is an extra | S | MP3/FLAC/Opus; Spotify on the bus |
| E7 | 9 Dec | Spotify ways | (1) cspot on Wi-Fi, build flag; (2) phone remote over BLE (C default); (3) Web API remote (weakest) | S + C | Spotify Connect only |
| E8 | 8 Dec | Screen | Keep OLED 1.5 in 128 x 128 (SSD1351) | S | - |
| E9 | 8 Dec | Brightness | LTR-303ALS (I2C 0x29) under a clear window; auto curve + user offset | S | - |
| E10 | 8 Dec | Colours | Pure green on black; dimmer green minor text; amber alerts only (about 20-30 % less panel current than lime) | S | lime #cfe581 palette (renders still lime) |
| E11 | 8 Dec | Screen off | 10 s timeout (5 s in music); wake on wheel or key | S | - |
| E12 | 8 Dec | Surround | Crossfeed and HRTF "virtual room", each a toggle; both can run together | S | - |
| E13 | 8 Dec | Microphone | PDM mic on GPIO43/44; logs over USB | S | none (DAC3100 has no mic input) |
| E14 | 8 Dec | Fuel gauge | MAX17260 in TDFN 3 x 3 (hand rework easier; WLP has low stock) | S | WLP-9 |
| E15 | 8 Dec | Fixings | 4 x M1.4 corner screws | S | - |
| E16 | 8 Dec | Final shell | CNC plastic; sealed prototypes in SLA resin; A1 PETG for fit tests | S | metal / A1-only |
| E17 | 8 Dec | Name | Mote (favourite); trade-mark search first | S | Pocket Gadget |
| E18 | 2 Dec | Gasket | Catalogue O-ring cord + grease; epoxy inside printed parts; no printed TPU gasket | C (from research) | printed TPU face gasket |
| E19 | 2 Dec | Audio chip | TLV320DAC3100 (DAC + headphone amp + class-D speaker amp) replaces PCM5102A + TPA6132A2 + MAX98357A | C | 3 chips |
| E20 | 1 Dec | Charger | BQ25186 power path, I2C, JEITA, NTC; use while charging | S | - |
| E21 | 1 Dec | Wheel | AT42QT2120 I2C touch chip (TSSOP to keep length; consign) | S | ESP32 touch pins |
| E22 | 1 Dec | Assembly | JLCPCB assembles 2 boards; consign low-stock parts | S | - |
| E23 | 1 Dec | Haptic | DRV2605L + 8 mm LRA kept from V8 | S (V2 choice) | P1 may report a space problem |

## Claude defaults (review 16 Jan 2027)
| Item | Default |
|---|---|
| Screw cover | Recessed 0.5 mm polycarbonate plate, thin adhesive (other option: silicone plugs) |
| Licences | MIT firmware, CERN-OHL-S hardware; check cspot and any reused code |
| Remaining parts | 3.3 V buck, PDM mic, speaker, cell: chosen in P1 (by 3 Jan at the latest) |
| Requirement targets | See `requirements.md` (>= 20 % left at 23:00; trip <= 1 charge; standby >= 12 d; wake < 0.3 s) |
| Library pipeline | BWE Studio .opus + relative .m3u8 + 128 x 128 cover; "Copy to Mote" in the P5 tool |

## Open checks (owner)
- TLV320DAC3100 PLL at 48 kHz and 44.1 kHz from one MCLK, or resampling (P1).
- All pins and I2C addresses against data sheets (P1).
- Spotify Web API play controls still in the allowed endpoint list (P3, note only).
- DevKitC flashcard current and Spotify PC test (Samrat, week of 16 Jan).

## Decisions of 11 Dec 2026, 00:07 (Samrat, decision cards)
| # | Item | Decision | Effect |
|---|---|---|---|
| E24 | Antenna (10 Dec) | ESP32-S3-WROOM-1U-N16R8 + Molex 1461530050 FPC antenna inside the bottom wall, >= 12 mm from the cell | U1 change (P1), antenna pocket (P2) |
| E25 | microSD power | P-FET load switch on GPIO45 (SD_PWR_EN; GPIO45 is low at reset, so the circuit must keep the card OFF when GPIO45 is low and must not pull GPIO45 high) | P1 netlist, P3 firmware, P4 placement |
| E26 | Side keys | Side-push (side-actuated) IP67 keys on the board, pushed straight from the side wall | P1 part, P2 case openings, P4 footprint |
| E27 | Layers | **4 layers only.** If routing fails the gates, move or remove parts (first candidate: haptic DRV2605L + LRA) and report to Samrat. No 6-layer board | P4 |
| E28 | USB drive mode | Firmware: USB mass storage (TinyUSB MSC) shows the microSD card on the PC. Card unmounted from the player while USB drive mode is on | P3 only, no board change |
