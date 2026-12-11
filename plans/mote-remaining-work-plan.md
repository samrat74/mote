# Mote: plan for the remaining work (PAUSED, 10 Dec 2026, 23:55 GMT)

Status: **all work is paused** (Samrat, 23:40). Do not start a step in this plan until Samrat says "continue". Then do the steps in order. All values are estimates (est) unless a check is named.

Promo credit ends **19:26 GMT, Wed 16 Dec 2026**. Threads cannot read the credit meter. **Samrat: look at the meter before you say "continue", and tell the coordinator the number.** The cost per step below is est.

---

## 1. Where we are

| Package | State | Where |
|---|---|---|
| P0 Base, requirements, decision log Rev E, power model | DONE | `mote/00-requirements/` |
| P1 Schematic (SKiDL netlist) and BOM | DONE. 127 parts, 90 nets, 0 SKiDL errors. No KiCad schematic file (netlist only) | `mote/01-schematic/` |
| P2 Case CAD (3 variants, STEP/STL, board outline) | DONE (rev 2: jack moved). **Not yet changed for the FPC antenna** | `mote/02-case/` |
| P3 Firmware (ESP-IDF, builds, 10 host tests pass, 9 screens) | DONE (first pass). Not tested on hardware | `mote/03-firmware/` |
| P4 PCB | **Placement DONE. Routing NOT started** | `mote/04-pcb/` |
| P5 PC library tool + UI simulator | DONE | `mote/05-tools/` |
| P6 Independent check + 16 Jan order pack | NOT started | `mote/06-review/` |
| P7 Android phone remote (stretch) | NOT started; waits for the credit meter | `mote/07-android/` |

All files are also in the repo `samrat74/mote` (main), by the sync thread.

**Antenna decision (Samrat, 10 Dec):** ESP32-S3-**WROOM-1U** (U.FL connector, same 40 edge pads) + **Molex 1461530050 FPC antenna** on the inside of the bottom wall. BOM is updated. **Case is not updated. Netlist U1 is still WROOM-1.**

---

## 2. What "it works" means (the acceptance gates)

Samrat asked for a "flawless" board. No person or tool can promise a flawless board before it is built and tested. What we CAN do: pass every check below with **tools, not with Claude's own opinion**. A board goes into the order pack only if every gate passes, or a gate failure has a written reason that P6 accepts.

| Gate | Check | Pass limit | Tool |
|---|---|---|---|
| G1 Netlist | Board nets = schematic nets (no missing, no extra, no swapped pins) | 0 differences | Script: compare `mote.net` with the nets read from `mote.kicad_pcb` |
| G2 Connectivity | Every net fully connected | 0 unconnected items | KiCad DRC (unconnected list) + own script that walks the copper |
| G3 DRC | Clearance, track width, annular ring, hole size, courtyard, edge clearance | 0 errors; each warning explained in writing | KiCad DRC with the **JLCPCB rule file** (4-layer, 1 oz) |
| G4 DRC repeat | Same DRC run twice gives the same result | identical reports | Fixed command, fixed KiCad version |
| G5 Power | Track width for current: SYS/VBAT >= 0.4 mm or pour; 13 V and buck loops small | IPC-2152 calculator, 10 C rise | Script + table |
| G6 Planes | No signal crosses a split; In1 GND solid under USB, I2S, SPI, wheel | 0 crossings; plane-fragment census | Own script (layer census) + layer PNGs |
| G7 USB | D+/D- pair 90 ohm diff, length match < 0.15 mm, ESD diode next to the connector | JLCPCB impedance tool values | KiCad diff-pair rules |
| G8 Antenna | Copper keep-out at U.FL feed; FPC antenna >= 12 mm from the cell (case CAD) | Espressif guide | Case CAD + board check |
| G9 Fit | Board + all part heights inside the case (STEP), screw bosses clear, connectors line up with holes | 0 collisions | CadQuery collision check with P2 STEP |
| G10 DFM | Fabricator rules (annular ring, mask bridge, silk size, drill to copper) | 0 errors | KiCad + JLCPCB DFM (Samrat uploads on 16 Jan to see the free check; no order before he says so) |
| G11 Footprints | Each "est" footprint matched to the vendor drawing, pad by pad | all matched or marked "hand-fit" | Manual table in P6, with drawing page numbers |
| G12 BOM/CPL | Every placed part has an LCSC number or a "consign" mark; rotation and centre checked | 0 missing | JLCPCB BOM tool format check + rendered CPL overlay |

Rules for the gates (from public tests of AI routing, see section 7):
- The **pass or fail comes from the tool output only.** A thread must never write "done" because it thinks so. It pastes the tool summary into STATUS.md.
- Freeze the gate limits before routing starts. Do not change a limit to make a board pass.
- Use one pinned KiCad version and one pinned DRC command for all runs.

---

## 3. Remaining work, in order

### Step A. Small updates before routing (one thread, Opus, about $4 est)
These are small. Do them in one thread to save credit. Each owner folder still gets its own STATUS.md line.
1. **P1 netlist:** change U1 to ESP32-S3-WROOM-1U-N16R8 (same edge pads; check the centre GND pad). Add R40 100k (CR-P4-5). Side keys: change to a side-pushed IP67 key, or keep KMR7 with a case lever (CR-P4-4; take the choice that P2 can make). Centre key: metal snap dome on F.Cu pads. Re-make `mote.net`, `bom.csv`.
2. **P2 case rev 3:** FPC antenna pocket on the inside of the bottom wall, >= 12 mm from the cell; U.FL cable route; OLED connector courtyard 21.1 x 7.9 mm (CR-P4-2); sealed mic channel from the board hole at (4.6, 7.6) (CR-P4-3); key lever or new key opening (CR-P4-4). Re-export STEP/STL and `board_outline.json`.
3. **P3 firmware:** CR-P4-6 (jack detect low = plug in; microSD detect high = card in); BQ25186 setup (ICHG 500-600 mA, input limit, JEITA, CR-7/8). Re-run the build and the 10 host tests (must stay green).
4. **P0:** add the accepted CR-P4 changes to `pinmap.md`.

### Step B. PCB routing (one thread, Opus, about $15 est). Most important step.
Order of work (best practice: place well, hand-route critical nets first, lock them, then autoroute the rest, then verify):
1. **Tools.** KiCad 7.0.11 is installed now (KiCad 9 host is blocked). Try once to get KiCad 9 or 10 (conda-forge or AppImage) because kicad-cli DRC needs 8+. Max 15 min. If not, use KiCad 7 `pcbnew.WriteDRCReport` and pin it. Freerouting 2.1.0 runs (Java 21).
2. **Rules first.** Load the JLCPCB 4-layer rule set. Net classes: Default 0.15/0.15 mm (margin over the 0.1 mm minimum); POWER (SYS, VBAT, VBUS, 3V3) 0.4 mm + pours; 13V 0.25 mm; USB diff pair (width/gap from the JLCPCB impedance tool for 1.0 mm 4-layer, about 0.25/0.2 mm est); vias 0.3/0.6 mm where space allows, 0.2/0.4 mm only under fine-pitch parts. No via-in-pad.
3. **Stack-up.** L1 signal + parts / L2 (In1) solid GND / L3 (In2) power pours (SYS, 3V3, 1.8 V) / L4 signal + parts. No signal on L2.
4. **Re-check placement** for the WROOM-1U (U.FL near the bottom edge, short path to the FPC cable). Decoupling caps at their pins. Buck and boost loops as small as possible. Codec analog parts together, away from the buck and the 13 V boost.
5. **Hand-route and LOCK (scripted, not autorouted):** USB D+/D- pair with ESD; buck (TPS62840) and boost (TPS61046) power loops; BQ25186 IN/SYS/BAT; codec analog outputs (HP L/R, speaker) and AVDD; wheel electrode traces (short, no traces under the wheel on L1, hatched ground below per Microchip QTAN0079); U.FL feed (50 ohm, short).
6. **Autoroute the rest** with Freerouting (DSN export, route, SES import). Run more than one pass if needed. Never let a model draw copper directly.
7. **Repair loop:** read the unconnected and DRC list as TEXT. Fix with small scripted moves or re-route of the named nets. After each repair, run the gates again. If a repair adds a fault, revert it.
8. **Stitching and pours:** GND vias along edges and next to layer-change vias; check pours for narrow necks and islands (remove islands).
9. **Gates G1-G7, G9, G12.** Paste the tool summaries into STATUS.md.
10. **Outputs:** Gerbers + drill (zip), JLCPCB BOM + CPL, STEP of the board, PNG of each layer, `drc_final.txt`, `gates.md` (one line per gate: PASS/FAIL + tool output).
11. If routing cannot finish: stop, list the open nets and the reason. Do not mark it done.

### Step C. P6 independent check and order pack (fresh thread, Opus, about $8 est)
A NEW thread, which did not do the design, checks it. This is the "second pair of eyes".
1. Re-run all gates G1-G12 itself (do not trust Step B's STATUS).
2. Footprint audit (G11): each est footprint (USB-C UJ20, jack SJ-3552B, microSD DM3CS, TPS62840 DLC, KSC3/KMR7 or new keys, WROOM-1U centre pad) against the vendor drawing, pad by pad.
3. Schematic review: power tree, ESD on USB, pull-ups, strapping pins (GPIO0, 3, 45, 46), reset/boot, charger and gauge setup, codec rails (1.8 V DVDD), test points, Tag-Connect pads.
4. Espressif S3 hardware design guide checklist (power, RF, USB, strapping).
5. Power model update (`bmodel.py`) with the final parts.
6. Fix small faults. List big faults for Samrat (no silent changes).
7. Write the order pack (ASD-STE100): one-page "approve this" sheet; JLCPCB order settings; parts lists for DigiKey/LCSC (consign parts: MAX17260 TDFN, USB-C, jack, DAC3100 if JLC stock is low); DevKitC + cell + OLED + case print list; DevKitC current-test script; Spotify PC test steps (Samrat's own login); bring-up scripts for the 3 sessions; half-term build list.

### Step D. P7 Android phone remote (Sonnet, about $5 est) — only if the meter shows more than $15 after Step C.

---

## 4. What can run at the same time

| Order | Threads | Waits for |
|---|---|---|
| 1 | Step A (one thread) | Samrat says "continue" |
| 2 | Step B | Step A |
| 3 | Step C | Step B |
| 3 (parallel) | Step D, if credit | Step A (needs P3 BLE notes only) |

Step B and Step C must NOT run at the same time: C must check the finished board.

---

## 5. Credit (est)

| Step | Cost est |
|---|---|
| A | $4 |
| B | $15 |
| C | $8 |
| D (stretch) | $5 |
| Coordinator and sync | $2 |
| **Total** | **$29 without D, $34 with D** |

Stop rules:
- If the meter shows less than **$30**: do A, B, C only, and cut C step 7 to the one-page sheet + order lists.
- If less than **$20**: do A and B only. Do C after 16 Dec on the normal plan limits.
- Start no new thread after **16 Dec, 12:00 GMT**.
- After the promo, the remaining checks can still run before 15 Jan (normal limits).

---

## 6. Risks

| Risk | Effect | Action |
|---|---|---|
| Autorouter cannot route a 46.6 x 72 mm 4-layer board with a wheel and a cell zone | Board not finished | Hand-route critical nets first; if needed, move passives or allow 0.1 mm tracks only in named areas; last resort: 6 layers (cost up, check price) |
| KiCad 7 only in the cloud | No kicad-cli DRC | pcbnew API DRC, pinned; Samrat can re-run DRC in KiCad 9 on the PC on 16 Jan (5 min, scripted) |
| est footprints wrong | Parts do not fit; one board order only | G11 audit in Step C; consign and hand-fit where unsure |
| Antenna performance (FPC near the bottom wall) | Short Wi-Fi/BLE range | Range test at bring-up; offline-first design does not need Wi-Fi on the bus |
| "Done" claims without checks | Hidden faults | Gates from tools only; fresh-thread review |

---

## 7. Research: best practice for PCB routing with AI and autorouters (10 Dec 2026)

1. **Place first.** An autorouter cannot fix bad placement. Decoupling caps at the pins, connected parts close together. (JLCPCB blog)
2. **Hand-route critical nets, lock them, then autoroute.** Critical: differential pairs (USB), clocks, switching-regulator loops, analog front ends, high-current paths. (JLCPCB blog)
3. **Rules before routing:** net classes with margin above the fab minimum (0.15 mm vs 0.10 mm), diff-pair rules, layer limits so sensitive nets keep a reference plane, a via limit per net, explicit via-to-track clearance. (JLCPCB blog)
4. **A clean DRC is not enough.** Also check return paths under traces, loop areas, current capacity, via count, pours split by vias, silkscreen over vias, then a separate fab DFM check. (JLCPCB blog)
5. **Let a deterministic router draw copper; use the AI to read failures as text and choose repairs.** In a 2-month public test, LLMs drawing copper directly fully connected 0 of 3 boards; Freerouting gave shorter tracks and fewer vias in seconds. LLMs read routing failures well from text (0.82 recall) but badly from images (0.03). (KiCad forum, "Two months of testing LLMs on PCB autorouting")
6. **Never accept an agent's own "done".** In that test, 27 of 27 agent sessions claimed completion; the checker found only 1-8 nets done. Gates must be tool output. Pin the DRC command; DRC was not fully repeatable. (same source)
7. **Gate every repair:** accept a change only if DRC + a per-layer track census do not get worse; revert otherwise. (KiCad forum, "KiCad AI Router", GPL-3.0, needs KiCad 10: use the method, not the code)
8. **ESP32-S3 layout:** follow the Espressif ESP32-S3 Hardware Design Guidelines, "PCB Layout Design" (stack-up, decoupling, RF keep-out, USB). (docs.espressif.com)

Sources:
- https://jlcpcb.com/blog/pcb-autorouter-production
- https://forum.kicad.info/t/two-months-of-testing-llms-on-pcb-autorouting-what-worked-what-didnt-and-whats-left-to-try-open-archive/72250
- https://forum.kicad.info/t/kicad-ai-router-a-gate-verified-routing-finisher-for-kicad-10-gpl-3-0/72529
- https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html

---

## 8. What Samrat does

| When | What | Time |
|---|---|---|
| Before "continue" | Look at the credit meter; tell the coordinator the number | 1 min |
| Now (optional) | Nothing else. All steps are Claude's | 0 |
| 16 Jan | Read the one-page sheet; upload Gerbers/BOM/CPL to JLCPCB to see the free DFM check; approve; pay (Claude buys nothing) | about 2 h |
| Then | As in the Arkwright timeline (DevKitC test, Spotify test, bring-up, half-term build) | about 18 h |
