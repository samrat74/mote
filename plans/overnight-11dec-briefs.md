# Overnight run, 11 Dec 2026 (target: all done by 07:00 UK)

Samrat said "start" at 00:07 after 4 decisions (E24-E28 in `mote/00-requirements/decision-log-rev-e.md`). Credit use is not a concern, but work efficiently: one thread per brief, no subagents, no repeat of done work. Every thread follows `mote/README.md`, reads `00-requirements/` (pinmap.md "Accepted changes" and E24-E28 lines) and its own folder STATUS.md first, writes only to its own folder, updates STATUS.md, and pushes its folder to `samrat74/mote` main (git push, small commits, rebase on conflict; never force-push). Full background: `plans/mote-remaining-work-plan.md` (gates G1-G12, section 2).

## Wave 1 (start now, 4 threads in parallel)

### A1 Netlist and BOM update (Opus) - folder 01-schematic
1. U1 -> ESP32-S3-WROOM-1U-N16R8 (U.FL). Check the centre GND pad vs WROOM-1. Add the U.FL-to-FPC antenna (Molex 1461530050 is already in the BOM).
2. E25 microSD power: P-FET (or small load switch) in microSD VDD, gate from GPIO45 = SD_PWR_EN. GPIO45 is low at reset and is a strapping pin (VDD_SPI select): the card must be OFF when GPIO45 is low, and the circuit must not pull GPIO45 high at boot. Add bulk + decoupling cap after the switch, and a soft-start limit if the switch IC has it. Check the data sheet.
3. E26 side keys: choose a side-actuated IP67 tact switch (JLCPCB/LCSC stock if possible, else consign). **Write the choice and its outline size to `01-schematic/KEYS.md` within the first 30 min**, because A2 needs it.
4. Centre key = metal snap dome on F.Cu pads. R40 100k (CR-P4-5). Keep the BQ25186/jack/microSD pin fixes P4 made.
5. Re-make `mote.net`, `mote_nets.txt`, `bom.csv` (LCSC numbers checked where the BOM tool page loads). 0 SKiDL errors. STATUS.md.

### A2 Case rev 3 (Opus) - folder 02-case
1. FPC antenna pocket inside the bottom wall, >= 12 mm from the cell; U.FL cable route; no metal near it.
2. CR-P4-2 (OLED FPC connector courtyard 21.1 x 7.9 mm), CR-P4-3 (sealed mic channel from board hole (4.6, 7.6) to a port), side-push key openings and plungers with seals (use `01-schematic/KEYS.md` from A1; until then leave the key part as a parameter).
3. Keep the board outline the same if possible. If it must change, write `board_outline.json` rev 3 and tell the coordinator at once (B depends on it).
4. Re-export STEP/STL/PNG for the 3 variants; packer check; STATUS.md.

### A3 Firmware updates (Opus) - folder 03-firmware
1. E28 USB drive mode: TinyUSB MSC (ESP-IDF esp_tinyusb) exposes the microSD card; the player unmounts the card while USB drive mode is on; a screen shows "USB drive" and blocks playback; safe eject returns to the player. Host test for the mode state machine.
2. E25: SD_PWR_EN on GPIO45 (card power off in standby/trip mode, power-on delay before mount).
3. CR-P4-6 (jack detect on codec GPIO1, low = plug in; microSD detect GPIO48 high = card in). BQ25186 setup (ICHG 500-600 mA, input limit, JEITA, TS) and MAX17260 EZ config (CR-7, CR-8).
4. BLE phone-remote GATT service (device side, per `docs/ble-remote.md`), so D can test against it.
5. Build Mote V1 + DevKitC targets; run all host tests (must stay green); STATUS.md.

### D Android phone remote (Sonnet) - folder 07-android
Kotlin app: reads the phone's active media session (NotificationListenerService + MediaController; Spotify included), sends "now playing" to Mote and takes play/pause/next/prev/volume from Mote over BLE, using the GATT service in `03-firmware/docs/ble-remote.md` (A3 may extend it; read it again before you finish). Build a debug APK in the cloud if the Android SDK installs; unit tests for the BLE message format; README with install steps for Samrat (ASD-STE100). "Planned software. Not yet built." until tested on a phone.

## Wave 2 (starts when A1 and A2 end)

### B PCB routing (Opus) - folder 04-pcb
Follow section 3 Step B of `plans/mote-remaining-work-plan.md` and the resume plan at the end of `04-pcb/STATUS.md`. **4 layers only (E27).** If routing cannot pass the gates, move parts or remove the haptic DRV2605L + LRA (first candidate), and write it in STATUS.md for Samrat. Gates G1-G7, G9, G12 from tool output only; paste the summaries. Outputs: Gerbers + drill zip, JLCPCB BOM + CPL, STEP, layer PNGs, drc_final.txt, gates.md.

## Wave 3 (starts when B ends)

### C Independent check and order pack (Opus, NEW thread that did no design work) - folder 06-review
Section 3 Step C of the plan: re-run all gates G1-G12 itself, footprint audit, schematic review, Espressif checklist, bmodel update, fix small faults, list big faults, then the order pack for 16 Jan (one-page sheet, JLCPCB settings, consign lists, DevKitC test script, Spotify PC test steps, bring-up scripts, half-term list).

## Time plan (est, UK)
00:15 wave 1 starts -> about 02:00 A1/A2 end -> B 02:00-05:00 -> C 05:00-07:00. D and A3 end in wave 1.
If B is late, C starts at 05:30 at the latest on what exists and lists what is open.
