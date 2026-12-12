#!/usr/bin/env python3
"""Test edit.py operations. Prints ALL TESTS PASS or exits 1."""
import os, sys, json, math, shutil, subprocess
import pcbnew
import wx
wx.DisableAsserts()

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REV = os.path.join(ROOT, "04-pcb", "rev4e")
OUT = os.path.join(ROOT, "04-pcb", "tmp_test")
CLI = os.path.join(HERE, "edit.py")
HR = os.path.join(OUT, "hr.kicad_pcb")
MM = pcbnew.FromMM


def near(a, b, tol=0.011):
    return math.hypot(a[0] - b[0], a[1] - b[1]) <= tol


def pt(v):
    return (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))


def run(ops, tag):
    opf = os.path.join(OUT, f"ops_{tag}.json")
    out = os.path.join(OUT, f"out_{tag}.kicad_pcb")
    json.dump(ops, open(opf, "w"))
    if os.path.isfile(out):
        os.remove(out)
    p = subprocess.run([sys.executable, CLI, HR, opf, out], capture_output=True, text=True)
    return p, out


def main():
    fails = []

    def ck(cond, msg):
        if not cond:
            fails.append(msg)

    os.makedirs(OUT, exist_ok=True)
    for fn in ("mote.kicad_pcb", "mote.kicad_pro", "mote.kicad_dru"):
        src = os.path.join(REV, fn)
        if os.path.isfile(src):
            shutil.copyfile(src, os.path.join(OUT, "hr" + os.path.splitext(fn)[1]))

    track_pts = [(150.0, 105.0), (151.0, 105.0), (151.0, 106.0)]
    p, out = run([{"op": "track", "net": "GND", "layer": "F.Cu", "width": 0.3,
                   "pts": track_pts}], "track")
    ck(p.returncode == 0, f"track: CLI exited {p.returncode}: {p.stderr}")
    ck("unconnected before" in p.stdout, "track: no unconnected line")
    if p.returncode == 0:
        b = pcbnew.LoadBoard(out)
        segs = 0
        for i in range(len(track_pts) - 1):
            want = (track_pts[i], track_pts[i + 1])
            ok = False
            for t in b.GetTracks():
                if (t.Type() == pcbnew.PCB_TRACE_T and t.GetLayerName() == "F.Cu"
                        and t.GetNetname() == "GND"
                        and abs(pcbnew.ToMM(t.GetWidth()) - 0.3) < 0.001):
                    e = (pt(t.GetStart()), pt(t.GetEnd()))
                    if (near(e[0], want[0]) and near(e[1], want[1])) or \
                       (near(e[0], want[1]) and near(e[1], want[0])):
                        ok = True
            ck(ok, f"track: no segment {i + 1} with GND/F.Cu/0.3")
            segs += int(ok)
        ck(segs == 2, f"track: {segs} matching segments, expected 2")

    p, out = run([{"op": "via", "net": "GND", "at": [152.0, 107.0]}], "via")
    ck(p.returncode == 0, f"via: CLI exited {p.returncode}: {p.stderr}")
    if p.returncode == 0:
        b = pcbnew.LoadBoard(out)
        v = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T
             and t.GetNetname() == "GND" and near(pt(t.GetPosition()), (152.0, 107.0))]
        ck(len(v) == 1, f"via: {len(v)} GND vias at point, expected 1")
        if v:
            ck(abs(pcbnew.ToMM(v[0].GetWidth()) - 0.45) < 0.01,
               "via: width is not the netclass default 0.45")

    p, out = run([{"op": "move", "ref": "J1", "dx": 1.0, "dy": 2.0}], "move")
    ck(p.returncode == 0, f"move: CLI exited {p.returncode}: {p.stderr}")
    if p.returncode == 0:
        b = pcbnew.LoadBoard(out)
        j1 = next(f for f in b.GetFootprints() if f.GetReference() == "J1")
        ck(near(pt(j1.GetPosition()), (144.075, 142.33)),
           f"move: J1 at {pt(j1.GetPosition())}, expected (144.075, 142.33)")

    b = pcbnew.LoadBoard(HR)
    net = pcbnew.NETINFO_ITEM(b, "ZZTEST")
    b.Add(net)

    def add_track(x0, y0, x1, y1, locked):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0)))
        t.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        t.SetWidth(MM(0.25))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(net)
        b.Add(t)
        t.SetLocked(locked)

    add_track(160.0, 105.0, 161.0, 105.0, True)
    add_track(160.0, 106.0, 161.0, 106.0, False)
    add_track(165.0, 105.0, 166.0, 105.0, False)
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(MM(160.5), MM(105.5)))
    v.SetWidth(MM(0.45))
    v.SetDrill(MM(0.2))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(net)
    b.Add(v)
    del_in = os.path.join(OUT, "del_in.kicad_pcb")
    b.Save(del_in)

    ops = [{"op": "delete", "net": "ZZTEST", "box": [159.5, 104.5, 161.5, 106.5]}]
    opf = os.path.join(OUT, "ops_delete.json")
    json.dump(ops, open(opf, "w"))
    out = os.path.join(OUT, "out_delete.kicad_pcb")
    p = subprocess.run([sys.executable, CLI, del_in, opf, out], capture_output=True, text=True)
    ck(p.returncode == 0, f"delete: CLI exited {p.returncode}: {p.stderr}")
    ck("skipped 1 locked" in p.stdout, "delete: did not report 1 skipped locked")
    if p.returncode == 0:
        b2 = pcbnew.LoadBoard(out)
        left = [t for t in b2.GetTracks() if t.GetNetname() == "ZZTEST"]
        ck(len(left) == 2, f"delete: {len(left)} ZZTEST items left, expected 2")
        ck(any(t.IsLocked() for t in left), "delete: locked item was removed")
        ck(not any(t.Type() == pcbnew.PCB_VIA_T and near(pt(t.GetPosition()), (160.5, 105.5))
                   for t in left), "delete: via inside box was not removed")
        ck(any(near(pt(t.GetStart()), (165.0, 105.0)) for t in left
               if t.Type() == pcbnew.PCB_TRACE_T), "delete: item outside box was removed")

    bad = os.path.join(OUT, "out_unknown.kicad_pcb")
    if os.path.isfile(bad):
        os.remove(bad)
    opf = os.path.join(OUT, "ops_unknown.json")
    json.dump([{"op": "track", "net": "NOPE", "layer": "F.Cu", "width": 0.3,
                "pts": [[1, 1], [2, 2]]}], open(opf, "w"))
    p = subprocess.run([sys.executable, CLI, HR, opf, bad], capture_output=True, text=True)
    ck(p.returncode == 2, f"unknown net: exited {p.returncode}, expected 2")
    ck(not os.path.isfile(bad), "unknown net: wrote an output file")

    if fails:
        print("\n".join(fails))
        return 1
    print("edit: track, via, move, delete, validation, unconnected line OK")
    print("ALL TESTS PASS")
    return 0


sys.exit(main())
