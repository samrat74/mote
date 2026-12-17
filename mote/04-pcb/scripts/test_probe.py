#!/usr/bin/env python3
"""Test probe.py on opens 1, 2 and one GND open. Prints ALL TESTS PASS or exits 1."""
import os, sys, math, shutil, subprocess
import pcbnew
import wx
wx.DisableAsserts()

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REV = os.path.join(ROOT, "04-pcb", "rev4e")
OUT = os.path.join(ROOT, "04-pcb", "tmp_test")
CLI = os.path.join(HERE, "probe.py")
BOARD = os.path.join(OUT, "mote.kicad_pcb")
DRC = os.path.join(OUT, "drc-step4.txt")
COPPER = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
LNAME = {l: pcbnew.LayerName(l) for l in COPPER}
# known free segment: deleting it leaves a clear F.Cu path between its ends
SYNTH_NET, SYNTH_LAYER = "ALS_INT", "F.Cu"
SYNTH_A, SYNTH_B = (140.182, 102.605), (140.786, 102.0)
sys.path.insert(0, HERE)
import opens, probe


def pt(v):
    return (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))


def near(a, b, tol=0.01):
    return math.hypot(a[0] - b[0], a[1] - b[1]) <= tol


def main():
    fails = []

    def ck(cond, msg):
        if not cond:
            fails.append(msg)

    os.makedirs(OUT, exist_ok=True)
    for fn in ("mote.kicad_pcb", "mote.kicad_pro", "mote.kicad_dru"):
        src = os.path.join(REV, fn)
        if os.path.isfile(src):
            shutil.copyfile(src, os.path.join(OUT, fn))
    # board + report frozen at the 16-open commit: the live board has 0 opens
    for fn, dst in (("mote.kicad_pcb", BOARD), ("drc-step4.txt", DRC)):
        with open(dst, "wb") as f:
            subprocess.run(["git", "show", f"ef59482:./{fn}"], cwd=REV, stdout=f, check=True)

    ops = opens.read_opens(DRC)
    ck(len(ops) >= 2, f"read {len(ops)} opens")
    gnd = next((i for i, o in enumerate(ops, 1) if o["net"] == "GND"), None)
    ck(gnd is not None, "no GND open found")
    idxs = [1, 2] + ([gnd] if gnd else [])

    for n in idxs:
        p = subprocess.run([sys.executable, CLI, BOARD, DRC, str(n)],
                           capture_output=True, text=True)
        ck(p.returncode == 0, f"open {n}: CLI exited {p.returncode}: {p.stderr[-300:]}")
        for sec in ("Endpoints:", "Map ", "Path check:", "Blockers:", "Via sites:"):
            ck(sec in p.stdout, f"open {n}: section {sec!r} missing")

    board = pcbnew.LoadBoard(BOARD)
    reps = {}
    for n in idxs:
        r = probe.probe(board, ops[n - 1])
        reps[n] = r
        ck(r["map_info"]["cols"] <= 100, f"open {n}: {r['map_info']['cols']} cols > 100")
        for name, rows in r["maps"].items():
            ck(all(len(row) == r["map_info"]["cols"] for row in rows),
               f"open {n}: {name} row width mismatch")
        for side, letter in (("a", "A"), ("b", "B")):
            ep = r["endpoints"][side]
            if ep["kind"] != "pad":
                continue
            for lay in ep["layers"]:
                cnt = sum(row.count(letter) for row in r["maps"][lay])
                ck(cnt == 1, f"open {n}: {letter} appears {cnt} times on {lay}, expected 1")

    if gnd:
        vs = reps[gnd]["via_sites"]
        sites = vs["a"] + vs["b"]
        if sites:
            ck(any(s["plane_hit"] for s in sites), "GND open: no via site marked plane hit")
        else:
            ck(vs["reason_a"] or vs["reason_b"], "GND open: no via site and no reason")

    # synthetic: delete one routed segment of a 2-pad net, then route between its ends
    b = pcbnew.LoadBoard(BOARD)
    target = None
    for t in b.GetTracks():
        if (t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == SYNTH_NET
                and LNAME.get(t.GetLayer()) == SYNTH_LAYER):
            s, e = pt(t.GetStart()), pt(t.GetEnd())
            if (near(s, SYNTH_A) and near(e, SYNTH_B)) or (near(s, SYNTH_B) and near(e, SYNTH_A)):
                target = t
                break
    ck(target is not None, f"synthetic: no {SYNTH_NET} {SYNTH_LAYER} segment at {SYNTH_A}->{SYNTH_B}")
    if target is not None:
        b.Remove(target)
        op = {"net": SYNTH_NET,
              "a": {"desc": f"Track [{SYNTH_NET}] on {SYNTH_LAYER}", "x": SYNTH_A[0],
                    "y": SYNTH_A[1], "net": SYNTH_NET},
              "b": {"desc": f"Track [{SYNTH_NET}] on {SYNTH_LAYER}", "x": SYNTH_B[0],
                    "y": SYNTH_B[1], "net": SYNTH_NET},
              "box": [min(SYNTH_A[0], SYNTH_B[0]) - 3, min(SYNTH_A[1], SYNTH_B[1]) - 3,
                      max(SYNTH_A[0], SYNTH_B[0]) + 3, max(SYNTH_A[1], SYNTH_B[1]) + 3]}
        r = probe.probe(b, op, 0.1)
        ck(r["paths"][SYNTH_LAYER]["path"], "synthetic: path check did not say yes")

    if fails:
        print("\n".join(fails))
        return 1
    print(f"probe: opens {idxs} run, maps <= 100 cols, A/B once, GND via ok, synthetic path yes")
    print("ALL TESTS PASS")
    return 0


sys.exit(main())
