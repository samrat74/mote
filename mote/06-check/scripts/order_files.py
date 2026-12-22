#!/usr/bin/env python3
"""P6 check: make JLCPCB BOM + CPL from bom.csv and the board, and run gate G12 (P6 rule).
Rule: every part that JLCPCB places has an LCSC number or consign=yes. Parts with consign=n/a
(copper only, PCB pads, hand-wired or hand-fit) are left out of BOM and CPL.
Run: python3 order_files.py <board.kicad_pcb> <bom.csv> <outdir>"""
import sys, csv, os
sys.path.insert(0, "/usr/lib/python3/dist-packages")
import pcbnew
BRD, BOM, OD = sys.argv[1:4]
# JLCPCB turns parts as seen from above: bottom = 180 - KiCad angle, then an offset per package
# (offsets from bennymeg/Fabrication-Toolkit, read 2026-12-17; the three below agree with the JLCPCB placement picture of 2026-12-22)
OFFSET = {"TSSOP-": 270, "SOT-23": 180, "VSSOP-10": 270}
# The zero angle belongs to the JLCPCB part, not to the package (U2 and U14 are both SOT-23-6): these come from the same picture, by pin 1.
PART = {"DM3CS-SF": 180, "USBLC6-2SC6": 270, "BQ25186DLHR": 270, "MAX17260SETD+T": 270, "TPS62840DLCR": 270,
        "TLV320DAC3100IRHBR": 270, "IM72D128VV01XTMA1": 90, "TPS61046YFFR": 270, "LTR-303ALS-01": 270,
        # no JLCPCB picture: from the maker's tape drawing with the JLCPCB rule (zero = part in its tape, tape holes on the left,
        # jlcpcb.com/help/article/pcb-assembly-faqs-part-2). Opening or button in the tape: J1 UJ20 down (0), J3 left (0), these two up.
        "Panasonic EVP-AKE31A": 90, "USB4730-GF-A-KIT": 180}
NO_PICTURE = {"J1", "J3", "SW2", "SW3", "SW4"}
def cpl_rot(value, fp, rot, bottom):
    off = PART.get(value, next((o for k, o in OFFSET.items() if fp.startswith(k)), 0))
    return round((180 - rot if bottom else rot) + off) % 360
assert [cpl_rot(*a) for a in (("1uF", "C_0402", 0, True), ("TPS22917DBVR", "SOT-23-6", 90, True), ("USBLC6-2SC6", "SOT-23-6", 90, True),
        ("AT42QT2120-XU", "TSSOP-20", 90, True), ("LTR-303ALS-01", "X", 0, False), ("X", "X", 90, False),
        ("Panasonic EVP-AKE31A", "X", 0, True), ("USB4730-GF-A-KIT", "X", -90, True))] == [180, 270, 0, 0, 270, 90, 270, 90]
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
        m = fps[ref]; box = m.Pads()[0].GetBoundingBox()
        for q in m.Pads(): box.Merge(q.GetBoundingBox())
        p = box.GetCenter()      # the same tools use the middle of the pads, not the KiCad anchor
        # same zero point as the Gerber files: with another one, JLCPCB offers to align the parts and then also turns some of them
        w.writerow([ref, f"{pcbnew.ToMM(p.x):.3f}mm", f"{-pcbnew.ToMM(p.y):.3f}mm", "Bottom" if m.IsFlipped() else "Top",
                    cpl_rot(info[ref]["value"], str(m.GetFPID().GetLibItemName()), m.GetOrientationDegrees(), m.IsFlipped())])
with open(os.path.join(OD, "pin1_check.csv"), "w", newline="") as f:     # for the check in the JLCPCB viewer
    w = csv.writer(f); w.writerow(["Designator", "Part", "Side", "CPL rotation", "Angle checked with", "Pin 1 is at (seen from that side, board top edge up)"])
    for ref in placed:
        m = fps[ref]; name = str(m.GetFPID().GetLibItemName()); pads = [p for p in m.Pads() if p.GetNumber()]
        if ref[0] in "RCL" or ref[:2] == "FB" or not pads: continue
        one = next((p for p in pads if p.GetNumber() in ("1", "A1")), pads[0]).GetPosition()
        bb = [p.GetPosition() for p in pads]; mid = lambda v: (min(v) + max(v)) / 2
        dx, dy = pcbnew.ToMM(one.x - mid([p.x for p in bb])), pcbnew.ToMM(mid([p.y for p in bb]) - one.y)
        if m.IsFlipped(): dx = -dx
        where = " ".join(t for t in ("" if abs(dy) < 0.2 else "top" if dy > 0 else "bottom", "" if abs(dx) < 0.2 else "right" if dx > 0 else "left") if t)
        w.writerow([ref, info[ref]["value"], "Bottom" if m.IsFlipped() else "Top", cpl_rot(info[ref]["value"], name, m.GetOrientationDegrees(), m.IsFlipped()),
                    "tape drawing" if ref in NO_PICTURE else "JLCPCB picture", f"{where} ({dx:+.1f}, {dy:+.1f} mm from the middle)"])
sides = {"Top": [r for r in placed if not fps[r].IsFlipped()], "Bottom": [r for r in placed if fps[r].IsFlipped()]}
ok = not missing
print(("PASS" if ok else "FAIL") + f" G12 (P6 rule): {len(groups)} BOM lines, {len(placed)} JLCPCB-placed parts, missing LCSC/consign: {missing or 'none'}")
print("consign (send to JLCPCB):", " ".join(consign))
print("hand-fit / no part (not in BOM/CPL):", " ".join(handfit))
print("placed on Top:", " ".join(sides["Top"]) or "none", "| on Bottom:", len(sides["Bottom"]))
print("CPL rotation: tested in the JLCPCB picture (22 Dec 2026);", " ".join(r for r in placed if r in NO_PICTURE), "have no picture there, angle from the tape drawing")
