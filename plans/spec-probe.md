# probe.py: text report of one open connection (blockers, free space, via sites)

## Goal
Research (KiCad forum LLM-routing study) found an LLM diagnoses routing from a structured TEXT grid far
better than from a picture (0.82 vs 0.03). Give Opus a text report per open: what blocks it and where room is.

## Files to create
- mote/04-pcb/scripts/probe.py, mote/04-pcb/scripts/test_probe.py (outputs to mote/04-pcb/tmp_test/)

## Interfaces
`probe.py board.kicad_pcb drc.txt N [--grid 0.2] [--margin 3] [--json]` (N = 1-based open index from
opens.read_opens). Import read_opens from opens.py. Function `probe(board, open, grid, margin) -> dict`.
Clearance per item = net's netclass track width/2 + clearance of the board rules (read from the board:
board.GetDesignSettings(), netclass of the open's net). Never use a smaller value than KiCad's.
Prints, in this order:
1. Endpoints: ref:pad, pad layers (SMD F/B or through), net, x y.
2. Per copper layer (F.Cu, In1.Cu, In2.Cu, B.Cu) an ASCII map of the box (box from opens + margin; if wider
   than 100 columns, grow --grid until it fits). Row 0 = top. Header row with x mm every 10 cols, left column y mm.
   Cells: `.` free for this net's track; `#` other-net copper (inflated by clearance); `=` same-net copper;
   `Z` zone fill of this net; `K` keep-out rule area; `X` outside board edge; `A`/`B` the endpoints; `o` via (any net).
3. Path check on the grid (BFS, 4+diagonal moves): per layer: path A->B yes/no + length mm; two-layer path with
   one via (via site must be free on all copper layers, via size/drill of the net's class, + hole clearance):
   best pair of layers + via position + length. Report "none" honestly.
4. Blockers: route a BFS that ignores other-net copper but adds a cost per blocked cell; list the items its path
   crosses, grouped by net: net, layer, item kind (track/via/pad/zone), count, locked yes/no, footprint ref for pads.
5. Via sites: up to 5 free via positions within 1.5 mm of each endpoint (distance sorted). If the net has a zone
   fill on an inner layer (e.g. GND on In1.Cu), mark sites whose via lands inside that fill (`plane hit`).
`--json` prints the dict instead (maps as lists of strings).

## Tests (done check)
Fixture: copy mote/04-pcb/rev4e/mote.kicad_pcb (+ .kicad_pro/.kicad_dru) and rev4e/drc-step4.txt to tmp_test/.
- every open 1..23 runs without error and prints all 5 sections; maps <= 100 columns.
- A and B appear exactly once in the map of a layer where that pad exists.
- synthetic case: a copy of the board where you delete one existing routed track segment of a 2-pad net
  (edit.py delete op or pcbnew), run DRC-free: build an open dict by hand for its 2 ends -> path check says "yes".
- a GND open: at least one via site marked `plane hit` (or the report says why none).
Add `"<kicad python>" mote/04-pcb/scripts/test_probe.py` to TEST_COMMAND in AGENTS.md. Done = TEST_COMMAND exits 0;
REPORT.md lists results.

## Constraints
KiCad 9 python, numpy allowed, no new dependencies, <= 300 lines, simple English comments.
Do not change other scripts, rev4e/, out/, STATUS.md.

## Out of scope
Making any edit to the board; choosing routes; DRC.
