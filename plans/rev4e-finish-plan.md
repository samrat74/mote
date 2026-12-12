# Rev 4e finish plan (paused 11 Dec 2026, ~22:50 UK)

Resume on Monday 14 Dec 2026 or later, or after the mocks (16 Jan 2027). Use the PC with KiCad 9.0.8.
The brief is `plans/pc-finish-prompt.md` (hard rules + steps 1-9). This file says where the work stopped and what to do next.
Write in ASD-STE100. Use few tokens. Change scripts that exist; do not write duplicate code.

## Hard rules (from the brief, do not change)
- 4 copper layers only. Ask Samrat before you remove a part. Moving parts is permitted.
- Never make a gate, DRC rule, tolerance or clearance weaker. A gate-script bug: fix it, log it in 04-pcb/STATUS.md, show before/after output.
- PASS/FAIL only from tool output (gates.py, kicad-cli DRC, fp_table.py, order_files.py).
- Log each decision in the STATUS.md decision table (next number: D32).
- Accepted DRC exceptions: only (1) J1 notch-edge items, (2) J3 pad-to-cut-out copper_edge_clearance items (D28).
  Log each one by name and position. Check both in JLCPCB DFM (G10).
- Do not change mote/04-pcb/out (rev 4d). Work in mote/04-pcb/rev4e.
- If the same gate fails 3 times with no gain, stop and tell Samrat.

## Done (pushed to main)
- Step 1 (read), Step 2 (G11 footprints: J1, J3, J5, SW2-SW4, U9 all fp_table PASS, commit d106b29).
- Step 3 (J1/J3 vendor notches, case + packer, J1 2.0 mm lower, edge.py, commit 562a4b9).
- Step 4 part (commit "Step 4 (part)"): TP9/TP15/TP32/R16 moved (courtyards 0), gridroute rule-area obstacles, tune.py + test.

## Set-up on the PC (each new session)
1. `git checkout main && git pull`. (The 11 Dec session ran on a worker branch; main has all of it.)
2. KiCad python: `PY=C:/Users/sayan/AppData/Local/Programs/KiCad/9.0/bin/python.exe`. Put `import wx; wx.DisableAsserts()` after `import pcbnew`.
3. gridroute.py needs matplotlib + scipy (not in KiCad python). Install once into a scratch folder:
   `"$PY" -m pip install --target <scratch>/kipylib matplotlib scipy ezdxf`.
   PYTHONPATH is ignored by the KiCad python. Run scripts through a 3-line runner `run.py`:
   `import sys, runpy; sys.path.append(r"<scratch>/kipylib"); sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name="__main__")`
   Then: `"$PY" run.py scripts/gridroute.py ...`. Same runner for 02-case/layout.py.
4. CadQuery (case.py, render.py) needs a py3.11 venv with cadquery, shapely, ezdxf, matplotlib. Only if the case changes again.
5. Freerouting 1.9.0 jar: github.com/freerouting/freerouting/releases/download/v1.9.0/freerouting-1.9.0.jar. Java 24 is installed.
6. Hooks: `rm` is blocked (use mv to scratch). gates.py needs its outdir made first. Filter stderr with `grep -v "image handler"`.

## Next steps (in order)
Commands run from mote/mote/04-pcb. B = rev4e/mote.kicad_pcb. Work on copies in a scratch folder; copy back only a better board.

### Step 4: routing (the main open work)
1. `"$PY" scripts/drc.py B <s>/drc0.txt` (fills zones, writes the report; expect ~253 errors, 69 unconnected).
2. `REPAIR=1 GRID=0.05 "$PY" run.py scripts/gridroute.py B <s>/drc0.txt <s>/gr1.kicad_pcb` (~15-30 min; run with
   `python ~/.claude/delegate/track.py "gridroute" -- <full exe path> ...` in the background). Last test: 72 -> 26 open after round 1.
3. `drc.py <s>/gr1.kicad_pcb <s>/drc1.txt`. Count errors per type and unconnected. Repeat gridroute without REPAIR on the output while
   the open count goes down. If gridroute stalls: Freerouting 1.9 (`redsn.py` -> `java -jar freerouting-1.9.0.jar -de x.dsn -do x.ses -mp 15`
   -> `imp.py`), then gridroute again, then `finish.py` steps as in STATUS.md "Next step" (line: place -> prep_route -> Freerouting -> imp -> gridroute -> finish -> GNDSTUB -> widen).
4. Nets to check by name: R42, R43, C41, CC_SENSE (keep >= 1 mm from BUCK_SW, BOOST_SW, I2S_BCLK), J1, J5, SW2-SW4.
5. Keep-outs: 0 items in ANT_KEEPOUT (G8) and J5_NOPAT_L/R. gridroute now treats them as obstacles.
   Old offenders: +13V_OLED, SD_SW_CT, SPK_P_OUT, 4 GND vias at KiCad (136..142, 170); GND tracks in J5_NOPAT_L; SD_VDD in J5_NOPAT_R.
6. Old clearance items: KEY_S3 vs SW3 pad 2; VBUS track vs J1 pad A7. Old hole_clearance: SD_CMD x3, PDM_DATA_RXD0, PDM_CLK_TXD0 on In2 at the SW2/SW3 holes.
7. Check the J5 card overhang (1.35 mm, F.Fab) and the J5/SW courtyards (DRC courtyards_overlap = 0 now).
8. `widen.py` for G5 (inner-layer 0.8 mm F1 rule). Copy the best board back to B. Commit "Step 4: routing".

### Step 5: DRC 0 errors
- kicad-cli DRC with mote.kicad_dru: 0 errors except the 2 accepted exception groups. Write each exception (name, position) in STATUS.md.
- Explain each warning type left (via_dangling, silk_over_copper, silk_overlap, track_dangling) in STATUS.md. Fix the dangling ones if easy.

### Step 6: G7 USB pair < 0.15 mm
- gates.py prints the 4 lengths. Total D+ = USB_DP + USB_C_DP, D- = USB_DN + USB_C_DN. Last mismatch 1.46 mm (D- shorter).
- `"$PY" scripts/tune.py B <s>/t.kicad_pcb USB_DN <mismatch>` (exit 2 = no room: try USB_C_DN, or 2 smaller bumps on 2 nets).
- U2 stays next to J1. DRC again after the tune.

### Step 7: gates
- `mkdir -p <s>/g && "$PY" scripts/gates.py rev4e/mote.kicad_pcb ../01-schematic/mote.net <s>/g` + kicad-cli DRC.
- Need PASS: G1-G9, G11, G12. G8 = 0 ANT_KEEPOUT items (gates.py has no G8 line: count from the DRC report, or add a G8 line to gates.py and log it).
  G9 2D (3D if models load). G11 = 06-check/FOOTPRINT-CHECK.md (all PASS now). G10 = open, order day.

### Step 8: order pack
- `order_files.py` (G12 PASS), `export.py` (Gerbers, drill, BOM, CPL) into rev4e output folder (not out/).
- ORDER-PACK.md: stencil 0.12 mm (J5 asks t = 0.12, SW asks 0.10-0.12); SW2-SW4 consigned; J5 card detect LOW = card in;
  G10 DFM items to check on order day: J1 R0.25 relief mill (0.5 mm tool or drill), J1 notch-edge and J3 pad-to-cut-out exceptions.

### Step 9: finish
- Commit + push each step to main (`git push origin HEAD:main`). Final reply: one table of gate, PASS/FAIL, the tool line, and the exception list.

## Risks / open points
- The J1/J3 exceptions do not show in the KiCad DRC at this time; log only what the tool reports.
- Copper-edge items (223) come mostly from old CC1, CHG_INT, HP_L_JACK, +3V3 tracks at the new notches; REPAIR rips them.
- A1_PETG case fault "wheel wall 3.20 mm > 3 mm" is old (not from rev 4e).
- The 16 Jan DFM check date clashes with the mocks: move it to the first PCB session after the mocks.
- Worker (opencode) note: it must not write in /tmp; a /tmp/inspect.py hid the stdlib module once.

## Step 4b: hand-route method (added 12 Dec, after research)
Sources: Anthropic Fable 5.2 electronics write-up; KiCad forum "two months of testing LLMs on PCB autorouting"; atomic14/KiCadRoutingTools.
1. Tools (Worker, free): opens.py, area_png.py, edit.py (SPEC.md); probe.py (plans/spec-probe.md); KiCadRoutingTools trial (plans/spec-krt.md).
2. Observe in TEXT first (probe.py grid + blockers + via sites). PNG only as a spot check (study: text 0.82 vs image 0.03).
3. Fixed order, not chosen on feel: GND islands (via to In1 plane) > power (VBAT, SYS) > USB/CC > rest, longest first inside a group.
4. Free space by blocker analysis: rip up the named blocking nets as a SET, route the target, re-route the blockers; do not let them take back the freed corridor. Then: move a part, pin swap (allowed, log D-number + schematic + firmware map), via to other layer.
5. Accept an edit only when drc.py shows unconnected down AND no new error type. Else undo (keep each step's board).
6. Never trust my own "done": only drc.py output counts. Partial = not done.
7. Also check In1.Cu GND plane: 3 fill islands seen 12 Dec; find the via rows that split it and space them.
8. (KiCad Like a Pro sample) Before order (Step 8): export Gerbers, render each layer to PNG and check outline, drills, fills, silk by eye + script (Gerber Viewer QC). Check widen.py widths against the KiCad track-width calculator (IPC-2221) for each power net's current.
