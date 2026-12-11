# Mote V1: requirements and test limits (P0, 10 Dec 2026)

Source: decisions 8-10 Dec 2026 (book Rev D, PG-DB-010), timeline for Arkwright, processor re-score. All values are estimates (est) unless a test is named. "Must" = needed on real hardware by 12 Feb 2027. "Should" = written before 15 Jan, tested by 5 Mar. "Later" = not proved by 10 Mar.

## R1 Use and battery
| ID | Requirement | Limit | Test | Priority |
|---|---|---|---|---|
| R1.1 | School day: bus 07:00-08:00 and 15:30-17:00 with card music + flashcards, about 1 h other use, standby the rest | >= 20 % left at 23:00 (model now: 59-71 %, tuned 65-75 %) | One-day test at half-term; fuel gauge log | Must |
| R1.2 | Trip: 7 days, 3 h music + 10 min screen a day | <= 1 charge in the week (model 742-1,091 mAh vs 1,020 usable) | Extrapolate from one-day test (est) | Later |
| R1.3 | Standby (screen off, touch scan on) | >= 12 days | Current measurement, DevKitC then board | Should |
| R1.4 | Wake from wheel touch or key to a drawn screen | < 0.3 s | Firmware timer log | Must |
| R1.5 | Cell | 1,200 mAh LiPo 603450 (6.0 x 34 x 50 mm + PCM), 10k NTC lead; 1,020 mAh usable (85 %); charge 500-600 mA (CR-4, CR-7) | Data sheet | Must |
| R1.6 | Use while charging (power path) | Runs from USB with the cell at 0 %; charge stops below 0 C and above 45 C (JEITA) | Bring-up session 1 | Must |
| R1.7 | Flashcard current, tuned S3 on DevKitC | <= 70 mA, else review the processor default | DevKitC test, week of 16 Jan | Must |

## R2 Size and case
| ID | Requirement | Limit | Priority |
|---|---|---|---|
| R2.1 | Case size | 52.0 x 77.4 x 15.3 mm SLA/CNC; 54.2 x 79.6 x 16.1 mm A1 (CR-P2-1) | Must |
| R2.2 | Fixings | 4 x M1.4 corner screws, 0.5 mm recessed polycarbonate covers with thin adhesive | Must |
| R2.3 | Seal | Groove for 1.0-1.5 mm catalogue O-ring cord; no printed gasket; "Designed for IP67, not yet tested." | Later |
| R2.4 | microSD | Back hatch, hinge socket (Molex 472192001 or Hirose DM3CS-SF) | Must |
| R2.5 | Prototype shell | Prints on a Bambu Lab A1 (PETG translucent; walls multiple of 0.42 mm); sealed prototypes in SLA resin; final shell CNC plastic (may never be made) | Must |
| R2.6 | Antenna | Module antenna at board edge, board cut away under it, 15 mm clear of metal | Must |

## R3 Screen and input
| ID | Requirement | Limit | Priority |
|---|---|---|---|
| R3.1 | OLED 1.5 in 128 x 128 (SSD1351), 13 V panel rail with true disconnect | Boost off when screen off | Must |
| R3.2 | Colours | Pure green on black; dimmer green for minor text; amber only for alerts | Must |
| R3.3 | Auto brightness | LTR-303ALS (I2C 0x29) under clear window; curve + user offset | Must |
| R3.4 | Screen timeout | 10 s (5 s in music); wake on wheel touch or key | Must |
| R3.5 | Input | 34 mm capacitive touch wheel + centre button + 3 side keys | Must |

## R4 Audio
| ID | Requirement | Limit | Priority |
|---|---|---|---|
| R4.1 | Card library | Ogg Opus (.opus) from BWE Studio, no remux; relative-path .m3u8 playlists; 128 x 128 cover | Must |
| R4.2 | Opus decode | 48 kHz stereo, <= 45 of 480 MHz in card-music mode (est) | Must |
| R4.3 | Outputs | 3.5 mm headphones + small speaker (TLV320DAC3100) | Must |
| R4.4 | Sample rates | 48 kHz (Opus) and 44.1 kHz (Spotify Vorbis): codec PLL handles both, or firmware resamples (P1 checks the data sheet) | Must |
| R4.5 | Crossfeed and HRTF "virtual room" | Each a settings toggle; both together fit (182 of 480 MHz with Spotify; HRTF buffers in PSRAM) | Should |
| R4.6 | Microphone | PDM mic on GPIO43/44 (logs over USB) | Should |

## R5 Study features
| ID | Requirement | Priority |
|---|---|---|
| R5.1 | Flashcards with SM-2 spaced repetition, decks from microSD | Must |
| R5.2 | Flashcards and music at the same time | Must |
| R5.3 | Focus timer (with brown noise option) | Should |
| R5.4 | No social media, no web browser ("locking in") | Must |

## R6 Connectivity (offline first)
| ID | Requirement | Priority |
|---|---|---|
| R6.1 | Card music is the default; Wi-Fi off in library mode | Must |
| R6.2 | Spotify phone remote over BLE (shows song, controls phone). "Planned software. Not yet built." | Should |
| R6.3 | Spotify Connect (cspot) on Wi-Fi, build flag; only if the PC test in the week of 16 Jan passes | Should |
| R6.4 | Spotify Web API remote (weakest; Premium; endpoint list not confirmed) | Later |
| R6.5 | Firmware update over USB; two 3 MB OTA slots | Must |

## R7 Security and software quality
| ID | Requirement | Priority |
|---|---|---|
| R7.1 | Flash encryption + secure boot settings ready in sdkconfig (enable only after bring-up) | Should |
| R7.2 | Store no important secrets on the device (Wi-Fi password only) | Must |
| R7.3 | Unit tests on the PC for playlist parser, SM-2, power manager states, Opus file checks | Must |
| R7.4 | Licences: MIT firmware, CERN-OHL-S hardware; check cspot and any reused code | Must |

## R8 Programme limits
- No parts ordered before Sat 16 Jan 2027. One board order; a second only if placed by 20 Feb.
- Samrat makes no decisions and copies nothing before 15 Jan (except approvals he chooses to give). No Mote work after Wed 10 Mar 2027.
- Samrat's total time about 20 h, in blocks of 90 min or less.
