#!/usr/bin/env python3
"""Check a board against the limits that JLCPCB publishes (multilayer, 1 oz), before the upload.
Run (kicad-cli on PATH): jlc_limits.py board.kicad_pcb   Uses a copy, so the stricter project rules do not change.
Each rule also runs with a limit that the board must break, to show that the rule works. Solder mask, silkscreen and holes inside a pad: mask_silk.py. Not a replacement for their own DFM check.
Limits: jlcpcb.com/capabilities/pcb-capabilities, read 22 Dec 2026."""
import json, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

PTH = "A.Type == 'Pad' && A.Pad_Type == 'Through-hole'"
RULES = [  # name, condition, constraint, limit in mm, limit for the control run
    ("PTH pad ring", PTH, "annular_width", 0.15, 0.2),
    ("via ring", "A.Type == 'Via'", "annular_width", 0.05, 0.11),
    ("hole size", None, "hole_size", 0.15, 0.21),
    ("via hole to other copper", "A.Type == 'Via'", "hole_clearance", 0.2, 0.25),
    ("NPTH to copper", "A.Pad_Type == 'NPTH, mechanical'", "hole_clearance", 0.2, 0.25),
    ("PTH to track", PTH + " && B.Type == 'Track'", "hole_clearance", 0.28, 0.9),
    ("PTH to inner copper", PTH, "hole_clearance", 0.3, 0.5),
    ("hole to hole", None, "hole_to_hole", 0.2, 0.3),
    ("pad hole to pad hole", "A.Type == 'Pad' && B.Type == 'Pad'", "hole_to_hole", 0.45, 1.1),
    ("SMD pad to SMD pad", "A.Pad_Type == 'SMD' && B.Pad_Type == 'SMD'", "clearance", 0.15, 0.21),
    ("track width", "A.Type == 'Track'", "track_width", 0.1, 0.11),
]
TYPE = {"edge": "copper_edge_clearance", "hole_size": "drill_out_of_range"}   # KiCad item type, if not the constraint name
EDGE = ("copper to routed edge", None, "edge", 0.2, 0.31)


def drc(board, rules, edge):
    pro = json.load(open(os.path.splitext(board)[0] + ".kicad_pro", encoding="utf-8"))
    pro["board"]["design_settings"]["rules"].update(min_copper_edge_clearance=edge)
    with tempfile.TemporaryDirectory() as t:
        f = os.path.join(t, "b.kicad_pcb"); shutil.copy(board, f)
        with open(os.path.join(t, "b.kicad_pro"), "w", encoding="utf-8") as p:
            json.dump(pro, p)
        with open(os.path.join(t, "b.kicad_dru"), "w") as d:
            d.write("(version 1)\n")
            for name, cond, kind, mm in rules:
                layer = "(layer inner) " if "inner" in name else ""
                d.write(f'(rule "{name}" {layer}' + (f'(condition "{cond}") ' if cond else "") + f"(constraint {kind} (min {mm}mm)))\n")
        out = os.path.join(t, "d.json")
        subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-error", "-o", out, f], check=True, stdout=subprocess.DEVNULL)
        return json.load(open(out, encoding="utf-8"))["violations"]


def test(board, rule):
    """One rule alone (a later rule would hide an earlier one): items at the JLCPCB limit, items at the control limit."""
    name, cond, kind, limit, control = rule
    out = []
    for mm in (limit, control):
        v = drc(board, [], mm) if kind == "edge" else drc(board, [(name, cond, kind, mm)], EDGE[3])
        out.append([x for x in v if x["type"] == TYPE.get(kind, kind)])   # not by rule name: KiCad often names the board setup instead
    return out


def main():
    ok = True
    with ThreadPoolExecutor(4) as ex:
        for r, (real, ctl) in zip(RULES + [EDGE], ex.map(lambda r: test(sys.argv[1], r), RULES + [EDGE])):
            low = min((float(m) for v in ctl for m in re.findall(r"actual (-?[\d.]+)", v["description"])), default=None)
            ok &= not real and bool(ctl)
            print("FAIL" if real else "PASS" if ctl else "DEAD", f"{r[0]}: limit {r[3]}, {len(real)} items; control {r[4]}: {len(ctl)} items, smallest seen {low}")
            for v in real[:5]:
                print("     ", "; ".join(f"{i['description'][:60]} at {i['pos']['x']:.2f}, {i['pos']['y']:.2f}" for i in v["items"]))
    print("PASS" if ok else "FAIL")
    return not ok


if __name__ == "__main__":
    sys.exit(main())
