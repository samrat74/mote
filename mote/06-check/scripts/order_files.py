#!/usr/bin/env python3
"""P6 check: make JLCPCB BOM + CPL from bom.csv and the board, and run gate G12 (P6 rule).
Rule: every part that JLCPCB places has an LCSC number or consign=yes. Parts with consign=n/a
(copper only, PCB pads, hand-wired or hand-fit) are left out of BOM and CPL.
Run: python3 order_files.py <board.kicad_pcb> <bom.csv> <outdir>"""
import sys, csv, os
sys.path.insert(0, "/usr/lib/python3/dist-packages")
import pcbnew
BRD, BOM, OD = sys.argv[1:4]
rows = list(csv.DictReader(open(BOM)))
info = {}
for r in rows:
    for ref in r["refs"].split():
        info[ref] = r
b = pcbnew.LoadBoard(BRD)
fps = {m.GetReference(): m for m in b.GetFootprints() if not m.GetReference().startswith("TP")}
placed, consign, handfit, missing = [], [], [], []
for ref in sorted(fps):
    r = info.get(ref)
    if r is None: missing.append(ref + " (not in bom.csv)"); continue
    c = r["consign"].strip().lower()
    if c == "n/a": handfit.append(ref); continue
    if c.startswith("yes"): consign.append(ref)
    elif not r["lcsc"]: missing.append(ref)
    placed.append(ref)
os.makedirs(OD, exist_ok=True)
groups = {}
for ref in placed:
    r = info[ref]; v = "JST SM03B-SRSS-TB" if ref == "J2" else r["value"]
    groups.setdefault((v, r["footprint"].split(":")[-1], r["lcsc"]), []).append(ref)
with open(os.path.join(OD, "jlcpcb_bom.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (v, fp, l), refs in sorted(groups.items(), key=lambda g: g[1][0]): w.writerow([v, ",".join(refs), fp, l])
with open(os.path.join(OD, "jlcpcb_cpl.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for ref in placed:
        m = fps[ref]; p = m.GetPosition()
        w.writerow([ref, f"{pcbnew.ToMM(p.x) - 100:.3f}mm", f"{172 - pcbnew.ToMM(p.y):.3f}mm",
                    "Bottom" if m.IsFlipped() else "Top", f"{m.GetOrientationDegrees() % 360:.0f}"])
sides = {"Top": [r for r in placed if not fps[r].IsFlipped()], "Bottom": [r for r in placed if fps[r].IsFlipped()]}
ok = not missing
print(("PASS" if ok else "FAIL") + f" G12 (P6 rule): {len(groups)} BOM lines, {len(placed)} JLCPCB-placed parts, missing LCSC/consign: {missing or 'none'}")
print("consign (send to JLCPCB):", " ".join(consign))
print("hand-fit / no part (not in BOM/CPL):", " ".join(handfit))
print("placed on Top:", " ".join(sides["Top"]) or "none", "| on Bottom:", len(sides["Bottom"]))
print("CPL rotation: KiCad values, NOT checked in the JLCPCB viewer")
