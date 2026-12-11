# P4 thread brief: PCB first pass (Opus, about $15 est)

Folder `/mnt/project-files/mote/04-pcb/` (and `04-pcb/` in the repo work branch). Follow `mote/README.md` rules.

## Read first
`00-requirements/` (pinmap.md now has an "Accepted changes" section: CR-1, 2, 3, 5, 8, P2-2), `01-schematic/` (STATUS, CHANGE-REQUESTS, design-notes, mote.net, bom.csv, mote_skidl.py), `02-case/` (STATUS, board_outline.json/.dxf, layout.py, png/board_layout.png). Do not re-make what P1 or P2 made. If the netlist must change, edit `01-schematic/mote_skidl.py` only with a note in `04-pcb/STATUS.md`, and re-generate `mote.net`.

## Steps, in this order
1. **Tools.** Try to install KiCad 9 (kicad-cli + pcbnew Python) and Freerouting (Java). If KiCad cannot install, use kiutils/KiKit or write the `.kicad_pcb` with Python, and say so. Stop the install attempt after 15 min.
2. **Pin check (CR-6).** Check on real drawings: BQ25186 pins 1, 2, 5, 10; DAC3100 pin 6; AT42QT2120 pins 8-11; OLED FPC pins 2-5, 15-24, 28; jack pins; microSD detect. Fix the netlist if wrong.
3. **Footprints.** Make the 13 custom footprints P1 lists (`Mote:*`) in `04-pcb/lib/Mote.pretty`, from data-sheet drawings (EasyEDA/LCSC models where they exist). Include the 34 mm 3-channel interpolated wheel electrode footprint (top copper, hatched ground below).
4. **Antenna (CR-P2-3).** Before final placement, test one layout with the module antenna moved away from the cell (for example into the bottom band, with the speaker or microSD shifted), inside the same board outline. If it works and P2's case need not change, use it and write it to `04-pcb/CHANGE-REQUESTS.md` for P2. If not, wait for Samrat's answer to P2's antenna card (the coordinator relays it) before step 6. Steps 1-3 do not wait.
5. **Placement.** Import netlist into the P2 outline (46.6 x 72.0 mm, 1.0 mm, 4 layers). Respect KEEPOUT_FRONT/BACK and screw bosses. Board-back parts over the cell zone must fit the 3.6 mm parts zone. Antenna at the board edge with copper cut-out.
6. **Routing.** 4 layers (signal / GND / power / signal). JLCPCB rules with margin: 0.1/0.1 mm, vias 0.2/0.4 mm, no via-in-pad. USB D+/D- 90 ohm pair, ESD near the connector, short I2S and SPI, separate codec analog ground area joined at one point, wheel traces short. Use Freerouting if it runs; hand-route (scripted) power and the wheel. If routing is not complete, stop and list the open nets.
7. **Checks and outputs.** DRC with JLCPCB rules (0 errors target), Gerbers + drill (zip), JLCPCB BOM and CPL (pick-and-place) files, a 3D/STEP export, and a fit check of board + parts heights against `02-case` (STEP or the layout.py envelopes). PNG views of each copper layer.
8. **STATUS.md**: done, not done, open nets, DRC result, antenna choice, what P6 must check.

## Limits
No order, no upload to JLCPCB, no purchase. Mark "est" where needed. Write notes for Samrat in ASD-STE100.

## Must it wait for the antenna answer?
No for steps 1-3 (about half the work). Step 4 may remove the need for the answer. Only final placement and routing (steps 5-7) wait if step 4 fails.
