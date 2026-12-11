# P3 design notes (10 Dec 2026)

## Ideas from recent open projects
| Project | Licence | What we took (ideas only, no code) |
|---|---|---|
| Tangara (Cool Tech Zone, ESP32 player with touch wheel) | Not confirmed from the cloud (codeberg.org is blocked). Treat as copyleft: **ideas only** | One small screen per state; the wheel moves a selection and the centre selects; a track database and a playback queue that live apart from the UI; playlist-queue unit tests on the PC; LVGL for the UI. Tangara uses a separate SAMD21 for power and charging: Mote does this in the S3 with the BQ25186 (no second firmware). |
| Rhythm (Hackaday, 2026, ESP32-S3 N16R8) | - | Separate analog rail for the codec. P1 did it (CR-3); firmware switches the codec rails with AUDIO_PWR_EN (GPIO39) after 10 s with no audio. |
| SecureGen (earlier HackerTube check) | - | Flash encryption + secure boot in an sdkconfig fragment (`sdkconfig.security`, off by default). |
| micro-opus (ESPHome libraries, 2025-26) | Apache-2.0 wrapper, BSD libopus | **Used as the Opus decoder.** Ogg demux + Opus in one, tuned for the S3 (about 8 % CPU for 48 kHz stereo). Licence fits the MIT firmware. |

HackerTube (hackertube.org), one try on 10 Dec 2026: the page gives only the site menu to a
cloud fetch ("The YouTube videos that Hacker News keeps telling each other to watch"). No video
list. Nothing new to take.

## Decoder choice (R4.2)
- micro-opus 0.4.1 (pinned in `tools/fetch_deps.sh`). Not chosen: Espressif esp-audio-codec
  (binary libraries, Espressif licence), libopusfile (needs libogg + more RAM).
- Mote checks files with its own `mote_ogg_check` (OggS, BOS, page CRC, OpusHead) before play,
  the same check as the P5 tool.

## Licences (R7.4)
- Firmware: MIT (`LICENSE`). LVGL 9.2.2: MIT. micro-opus: Apache-2.0 + BSD. NimBLE: Apache-2.0.
- cspot: **not linked**. Its licence file could not be read from the cloud (GitHub raw gave 404
  for LICENSE). Check it before the cspot build flag links any code. If it is GPL, a
  firmware with cspot must be shared under the GPL.

## Codec clock (P1 CR-2)
No MCLK. I2S sends 16-bit data in 32-bit slots, so BCLK = 64 fs. PLL_CLKIN = BCLK, J = 32,
NDAC 8, MDAC 2, DOSR 128. 48 kHz -> PLL 98.304 MHz; 44.1 kHz -> 90.317 MHz. Both are inside
80-110 MHz, so one register set serves Opus (48 kHz) and Spotify Vorbis (44.1 kHz). No resampler.

## Time without a network
SM-2 needs the date. The RTC runs through light and deep sleep. After full power loss the
firmware restores the last saved time from `/MOTE/clock` (so days never go back). The BLE
remote Clock characteristic sets the true time. Open: a "set date" settings row (not built).

## File formats that P3 owns (interfaces.md 1)
- `/MOTE/state/<deck>.srs`: text. Line 1 `MOTESRS 1`. Then one card per line:
  `<id 8 hex> <ef x1000> <reps> <interval days> <due day>`. id = FNV-1a 32 of the card front,
  so the state follows the card when the deck file is edited or sorted.
- `/MOTE/config.json`: flat JSON of integers: `version, bright_offset (-3..3), crossfeed,
  hrtf, volume (0..30), focus_min (5..90), brown_noise, source (0 card, 1 Spotify)`.
- `/MOTE/clock`: Unix time as text.
- `/MOTE/index.bin`: not used yet (the player reads playlists directly). P5 may skip it.

## Overnight changes (11 Dec 2026)
- **USB drive mode (E28).** TinyUSB MSC from espressif/esp-usb `esp_tinyusb` 3.0.1 (pinned commit
  in `tools/fetch_deps.sh`; the IDF registry is blocked in the cloud). The ESP32-S3 has one USB
  PHY. While MSC runs, USB-Serial/JTAG (logs, `idf.py flash`) is off. Leaving the mode restarts
  the chip (about 1.5 s) to give the port back and remount the card. Flashing always works from
  ROM download mode (hold BOOT/GPIO0 at reset).
- **microSD power (E25, CR-9).** GPIO45 high = TPS22917 on, 10 ms wait, then card init. Off:
  unmount, CLK/CMD/D0 to floating inputs, then GPIO45 low. Cut after 60 s standby and in OFF;
  the next file access mounts again (est 100-300 ms on the first access after standby).
- **Charger and gauge.** BQ25186: 550 mA (1000 mA fast on a USB-C 1.5 A+ source at 10-40 C, F1), 4.20 V, 500 mA input (1050 mA fast), TREG 80 C, JEITA 0-45 C, safety 6 h, watchdog
  off (the default watchdog resets all registers after 160 s without I2C traffic). Empty cell:
  ship mode. MAX17260: EZ config (1,200 mAh, 10 mOhm, ITERM 55 mA, VEmpty 3.10 V).
- **Jack detect.** Codec GPIO1 as input (reg 51), LOW = plug in, read in the player task (it owns
  the codec page register) every 500 ms while audio plays. Headphones: HP drivers on, class-D off.
