# Try KiCadRoutingTools (atomic14) on a COPY of the rev4e board

## Goal
github.com/atomic14/KiCadRoutingTools has A* routing with blocker rip-up + reroute queue, plane routing
(route_planes.py) and repair of disconnected plane regions with pad taps (route_disconnected_planes.py).
Our board has 23 opens, 6 of them GND pads cut off from the In1.Cu GND plane. Measure if these tools help.
Measurement only: do not change rev4e/.

## Files to create
- mote/04-pcb/tmp_test/krt/ (clone here; tmp_test is git-excluded). Pin the commit hash.
- mote/04-pcb/scripts/krt_eval.md (results, <= 60 lines). REPORT.md as usual.

## Steps
1. `git clone --depth 1` the repo into tmp_test/krt/repo. Record commit hash and LICENSE type.
   If the licence is not permissive open source (MIT/BSD/Apache/GPL), stop and report.
2. Read its README and the scripts you will run. List every dependency it needs. Install nothing system-wide:
   if it needs Python packages not in KiCad 9 python, use a venv in tmp_test/krt/venv, or stop and report.
   Use the pure-Python path if the Rust part needs a build toolchain that is not installed (report which).
   Do not run any script that uses the network (other than the clone), or reads files outside tmp_test/.
3. Copy rev4e/mote.kicad_pcb (+ .kicad_pro/.kicad_dru) to tmp_test/krt/b0.kicad_pcb.
4. Run, each on a fresh copy, outputs b1..b4:
   b1: plane-region repair for GND on In1.Cu (route_disconnected_planes.py or the README equivalent).
   b2: its connectivity checker on b0 (list what it says is open; compare with rev4e/drc-step4.txt).
   b3: its router on only the open nets from rev4e/drc-step4.txt (use opens.py read_opens for the net list),
       with rip-up enabled, our board rules (read clearance from .kicad_pro; never smaller values).
   b4: b1 then b3.
5. For b0..b4 run `"<kicad python>" mote/04-pcb/scripts/drc.py <board> <out.txt>` and count per DRC type.

## Done check
krt_eval.md has: commit, licence, deps, exact commands, and a table board | unconnected | clearance |
hole_clearance | track_dangling | copper_edge_clearance | other new types, vs b0. Any run that failed: the error.
Done = the table is filled from drc.py output only (no guesses).

## Constraints
No edits to rev4e/, out/, scripts other than new files named above. No secrets. No new global installs.
Do not weaken any rule. If a tool needs a smaller clearance to run, report it; do not use it.

## Out of scope
Merging the result into rev4e (Opus decides after review).
