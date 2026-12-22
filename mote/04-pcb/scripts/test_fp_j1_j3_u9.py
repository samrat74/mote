#!/usr/bin/env python3
"""Check fp_j1_j3_u9.py writes J1, J3 and U9 to the vendor land. Prints ALL TESTS PASS or exits 1."""
import os, sys, tempfile, shutil
import pcbnew
import wx; wx.DisableAsserts()

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "06-check", "scripts"))
import fp_table as ft
import fp_j1_j3_u9

DRAWINGS = os.path.join(ROOT, "06-check", "footprint-drawings")
NAMES = ["SameSky_UJ20-C-H-G-MSMT-P16-67", "SameSky_SJ-3552B-MSMT-TR-67", "Infineon_LLGA-5_4x3mm", "GCT_USB4730-GF-A"]


def main():
    td = tempfile.mkdtemp()
    fails = []

    def ck(cond, msg):
        if not cond:
            fails.append(msg)

    try:
        fp_j1_j3_u9.write_all(td)
        groups = {}
        groups.update(ft.read_drawing(os.path.join(DRAWINGS, "J1_UJ20.csv")))
        groups.update(ft.read_drawing(os.path.join(DRAWINGS, "J1_USB4730.csv")))
        groups.update(ft.read_drawing(os.path.join(DRAWINGS, "J3_U9_vendor.csv")))

        pads = {}
        for name in NAMES:
            ck(pcbnew.FootprintLoad(td, name) is not None, f"{name}: KiCad cannot load")
            pads[name] = ft.read_pads(os.path.join(td, name + ".kicad_mod"))
            ok, rows = ft.compare(ft.match(pads[name], groups[name]))
            ck(ok, f"{name}: " + ", ".join(r["num"] + " " + r["result"]
                                           for r in rows if r["result"] != "PASS"))

        j1, j3, u9 = pads[NAMES[0]], pads[NAMES[1]], pads[NAMES[2]]
        ck(sum(1 for p in j1 if p["num"] == "S1") == 8, "J1: expected 8 S1 pads")
        order = lambda ps: [p["num"] for p in sorted(ps, key=lambda p: (round(p["x"], 1), p["num"])) if p["num"][:1] in ("A", "B")]
        ck(order(pads[NAMES[3]]) == order(j1), "USB4730: pin order differs from UJ20")
        ck(sum(1 for p in u9 if p["cls"] == "paste") == 10, "U9: expected 10 F.Paste-only pads")
        ck(sorted(p["num"] for p in j3) == [str(i) for i in range(1, 7)], "J3: pad numbers != 1..6")

        # rev 4f lands: all copper >= 0.30 (J1) / 0.21 mm (J3) from the cut-out and the PCB edge, same pad numbers
        for name, sfx, gap, full, cut, edge in ((NAMES[0], "_E30", 0.3, j1, lambda p: max(abs(p["x"]) - p["w"] / 2 - 4.86, -2.325 - p["y"] - p["h"] / 2),
                                       lambda p: 3.525 - p["y"] - p["h"] / 2),
                                      (NAMES[1], "_E20", 0.21, j3, lambda p: abs(p["y"]) - p["h"] / 2 - 4.15, lambda p: p["x"] - p["w"] / 2 + 6.8)):
            t = [p for p in ft.read_pads(os.path.join(td, name + sfx + ".kicad_mod")) if p["cls"] != "paste"]
            ck(sorted(p["num"] for p in t) == sorted(p["num"] for p in full if p["cls"] != "paste"), f"{name}{sfx}: pad numbers differ")
            for p in t:
                ck(min(cut(p), edge(p)) >= gap - 1e-4, f"{name}{sfx} pad {p['num']}: {cut(p):.3f}/{edge(p):.3f} mm to the edges")

        # J3 slots: ring >= 0.15 mm on the cut-out side (JLCPCB), foot (p2: centre, thickness) >= 0.09 mm from both slot sides
        for p in pcbnew.FootprintLoad(td, NAMES[1] + "_E20").Pads():
            y, off = abs(pcbnew.ToMM(p.GetPosition().y)), abs(pcbnew.ToMM(p.GetOffset().y))
            foot, t = (4.725, 0.15) if p.GetNumber() in "156" else (4.70, 0.20)
            ck(pcbnew.ToMM(p.GetSize().y) / 2 - off - 0.25 >= 0.15 - 1e-4, f"J3 pad {p.GetNumber()}: ring too narrow")
            ck(0.25 - t / 2 - abs(foot - y) >= 0.09 - 1e-4, f"J3 pad {p.GetNumber()}: foot too near the slot side")

        slots = 0
        for d, k in ft.match(u9, groups[NAMES[2]]):
            if d is not None and k is not None and k["cls"] == "paste" and k["shape"] == "custom":
                slots += 1
                ck(abs(k["w"] - d["w"]) <= 0.02 and abs(k["h"] - d["h"]) <= 0.02,
                   f"U9 slot {k['x']:.3f},{k['y']:.3f}: bbox {k['w']:.3f}x{k['h']:.3f} "
                   f"vs {d['w']}x{d['h']}")
        ck(slots == 6, f"U9: expected 6 slot pads, got {slots}")
    finally:
        shutil.rmtree(td, ignore_errors=True)

    if fails:
        print("\n".join(fails))
        return 1
    print("ALL TESTS PASS")
    return 0


sys.exit(main())
