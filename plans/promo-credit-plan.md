# Mote: plan for the promo credits (10 Dec 2026)

Status: **DRAFT. Waiting for Samrat's approval.** No work package has started.

## 1. Facts that control the plan

- Credit: **$83** of free credit for cloud sessions in Projects. It ends at **19:26 GMT, Wed 16 Dec 2026**, or when the $83 is used. After that, cloud work uses the normal plan limits.
- The credit pays for cloud threads only. There is no separate charge for the cloud computer (Claude support page). Cloud threads continue when your PC is off.
- Price of the model (Opus 5.5): $4 per million input tokens, $20 per million output tokens, $0.20 per million cached tokens. Sonnet 5.5 costs about half.
- **All costs in this plan are estimates (est).** A thread cannot read the credit meter. Only you can see it.
- Reserve: about **$8 (10 %)** stays unused. This planning thread uses about $3 (est).
- So the work budget is about **$72** (est).

## 2. What is open (from the handoff, timeline and decisions files)

Done before: research (V9), processor re-score, decisions Rev D, names, concept films V10-V11, STL shells (V10).

Not done (the "Claude Code batch" in the handoff): requirements and decision log Rev E; schematic and BOM; case CAD; PCB; firmware; phone-remote app; PC library tool; simulator and tests; checklists for you; the independent design check; the "approve this" sheet and order lists for 16 Jan.

**Important problem:** the old cloud workspace (`/home/claude/pg3/`, `designs10.py`, `bmodel.py`, `film/`) is gone. Each new cloud computer starts empty. Only the 14 notes in `knowledge/claude/` came over. So the first package rebuilds a small base from these notes. From now on, all output goes to `/mnt/project-files/mote/` (it stays). Code can also go to a private GitHub repository (see section 6).

## 3. Work packages, in order of priority

| # | Package | Output | Model | Credit (est) | Needs |
|---|---|---|---|---|---|
| P0 | **Base and requirements.** Make `/mnt/project-files/mote/` folders. Write the requirement list with test limits, and the decision log (book Rev E, with the 10 Dec answers). Rebuild the power model (`bmodel.py`) from the notes. | `mote/00-requirements/` | Opus | $5 | - |
| P1 | **Schematic and BOM.** SKiDL netlist that KiCad 9 opens, plus KiCad schematic if the tools install. ESP32-S3-WROOM-1-N16R8, TLV320DAC3100, amplifier, microSD, OLED + 13 V boost, LTR-303ALS, MAX17260, BQ25186 charger, 3.3 V buck, PDM mic, touch chip. Pin map from the data sheets. JLCPCB/LCSC part numbers and stock (date-stamped). Check the DAC clock at 48 kHz and 44.1 kHz. Choose the buck, mic, speaker and cell parts. No purchases. | `mote/01-schematic/` | Opus | $14 | P0 |
| P2 | **Case CAD.** Parametric case (CadQuery or build123d): about 15.2 mm thick, 4 M1.4 corner screws, 0.5 mm recessed polycarbonate screw covers, seal groove, microSD hatch. STEP + STL. Board outline for P3. Packer check against the parts. | `mote/02-case/` | Opus | $8 | P0 |
| P3 | **Firmware core (ESP-IDF).** Builds in the cloud for the S3. UI on the 128 x 128 OLED, flashcards (SM-2), Opus decode from microSD, relative `.m3u8` parser, crossfeed + HRTF toggles, brightness curve, screen timeout, power manager (Wi-Fi off in library mode), light sleep. cspot behind a build flag (stub only). Unit tests on the PC. Firmware for a DevKitC so you can run the current test in January. | `mote/03-firmware/` | Opus | $14 | P0 |
| P4 | **PCB first pass.** Placement from the case outline, routing (Freerouting if it runs), DRC with JLCPCB rules, Gerbers, pick-and-place, BOM file. 3D check against the case. | `mote/04-pcb/` | Opus | $15 | P1, P2 |
| P5 | **PC library tool + UI simulator.** Python tool: read BWE Studio output, check Ogg Opus files, write relative playlists and a 128 x 128 cover, "Copy to Mote". PC simulator of the UI (same screen code as P3 where possible). | `mote/05-tools/` | Sonnet | $4 | P0 (and P3 for the shared UI code) |
| P6 | **Independent check and order pack.** A fresh thread checks P1-P5 (power tree, antenna keep-out, ESD, DRC, JLCPCB rules, case fit). It fixes faults or lists them. Then it writes the one-page "approve this" sheet for 16 Jan, the order lists, and your checklists (DevKitC current test, Spotify PC test with your own login, bring-up scripts, half-term build). | `mote/06-review/` | Opus | $7 | P1-P5 |
| P7 | **Stretch: Android phone-remote app** (media-session control over BLE). Do it only if the meter shows more than $13 left after P6. | `mote/07-android/` | Sonnet | $5 | P3 |

**Total P0-P6: $67 (est).** With P7: $72. Reserve: $8. Planning: $3. Sum: $83.

## 4. What can run at the same time (parallel threads)

| Wave | Threads at the same time | Start | Expected end (est) |
|---|---|---|---|
| 1 | P0 | when you approve | about 1 h later |
| 2 | P1, P2, P3, P5 (4 threads in parallel) | after P0 | about 4-8 h later |
| 3 | P4 (and P7 if credit remains) | after P1 and P2 | about 4-6 h later |
| 4 | P6 | after P4 | about 2-3 h later |

If you approve tonight, all packages should end by **Sat 12 Dec** or **Sun 13 Dec** (est). This leaves 3 days before the credit ends, for fixes from the reserve.

Rules for the parallel threads:
- Each thread writes only to its own folder in `/mnt/project-files/mote/`. This prevents one thread from writing over another.
- P0 writes the shared pin map and requirement list. Other threads read them. They do not change them. They report a change to the coordinator.
- Each thread puts "est", "Planned software. Not yet built." and "Concept render. Designed for IP67, not yet tested." where they apply.

## 5. How we keep the cost low

- One thread per package. No subagents and no "deep research" runs.
- Sonnet for the simple packages (P5, P7).
- Short replies. Results go into files, not into long messages.
- **You check the credit meter after wave 2** (one look, in settings). If it shows less than $30 left, we cut P7 and make P4 placement-only.
- Stop rule: no thread starts after 16 Dec 12:00 GMT.

## 6. Risks

| Risk | Effect | What we do |
|---|---|---|
| Cost estimates are wrong (a long thread can cost 2x) | Credit ends before P6 | Order of priority above; meter check after wave 2; P7 and full routing are the first cuts |
| KiCad tools do not install in the cloud | P1/P4 give a netlist and placement only | SKiDL netlist opens in KiCad 9 on your PC; Freerouting can run later |
| PCB routing on 4 layers is hard to finish automatically | P4 ends with partial routing | P6 lists the open nets; it is not an order-ready board until checked |
| ESP-IDF build is slow to install | P3 uses more credit | Use the official ESP-IDF install once; cache in the thread |
| Lost files | Work lost | Everything goes to `/mnt/project-files/mote/` (and to GitHub if you agree) |

## 7. Ideas from recent public projects (your standing preference)

- **Tangara** (Cool Tech Zone, open-source ESP32 music player with a touch wheel): its firmware plays Opus, Vorbis and FLAC from an SD card and keeps a track database. Use it as a design reference for P3 (database, playback queue, wheel UI). P3 checks its licence first. If it is copyleft (for example GPL), we read it for ideas only and do not copy it into the MIT firmware.
- **Rhythm** (Hackaday, 2026): ESP32-S3 N16R8 player with separate digital and analog power domains. Use the same split for the DAC rails in P1.
- **Melody Machine** (2026, ESP32-S3 LilyGo T-LoRa Pager): SD music player firmware on a pocket S3 device. Reference for P3 power and UI.
- **SecureGen** (from the earlier HackerTube check): flash encryption + secure boot in `sdkconfig`. Use in P3. Do not store important secrets on the device.
- HackerTube (hackertube.org) is a JavaScript site and could not be searched from the cloud before. P3 tries once more and records what it finds.

Sources: support.claude.com/en/articles/17152539; cnx-software.com (Tangara, 2024; Melody Machine, Apr 2026); hackaday.io/project/206597-rhythm.

## 8. Decisions for you

1. Approve the plan, or change it (for example, remove P7, or add something).
2. Optional: allow a **private GitHub repository** (for example `mote`) for the code from P1-P5. It is safer than files only. Without it, the files stay in the project folder.
