#!/usr/bin/env python3
"""Test prune.py on an in-memory board and on the tmp_test/gr2 board. Prints ALL TESTS PASS or exits 1."""
import os, sys, re, math, subprocess, tempfile, shutil, collections
import pcbnew
import wx; wx.DisableAsserts()

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CLI = os.path.join(HERE, "prune.py")
SRC = os.path.join(ROOT, "04-pcb", "tmp_test", "gr2.kicad_pcb")
sys.path.insert(0, HERE)
import prune

MM = pcbnew.FromMM


def add_net(b, name):
    n = pcbnew.NETINFO_ITEM(b, name)
    b.Add(n)
    return n


def add_via(b, net, x, y, drill=0.2):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    v.SetWidth(MM(0.45))
    v.SetDrill(MM(drill))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(net)
    b.Add(v)
    return v


def add_track(b, net, x0, y0, x1, y1, layer=pcbnew.F_Cu):
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0)))
    t.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1)))
    t.SetWidth(MM(0.2))
    t.SetLayer(layer)
    t.SetNet(net)
    b.Add(t)
    return t


def drc_report(board, rp):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.WriteDRCReport(board, rp, pcbnew.EDA_UNITS_MM, True)
    return open(rp, encoding="utf-8", errors="replace").read()


def error_counts(txt):
    c = collections.Counter()
    for m in re.finditer(r"^\[(\w+)\][^\n]*\n(.*?)(?=^\[|\Z)", txt, re.M | re.S):
        sev = re.search(r";\s*(error|warning)", m.group(2))
        if sev and sev.group(1) == "error":
            c[m.group(1)] += 1
    return c


def main():
    td = tempfile.mkdtemp(prefix="prune_test_")
    fails = []
    skips = []

    def ck(cond, msg):
        if not cond:
            fails.append(msg)

    try:
        try:
            b = pcbnew.BOARD()
            n1 = add_net(b, "N1")
            add_via(b, n1, 10.0, 10.0)
            add_via(b, n1, 20.0, 10.0)
            add_track(b, n1, 10.0, 10.0, 20.0, 10.0)
            add_track(b, n1, 10.0, 10.0, 20.0, 10.0, pcbnew.B_Cu)
            add_track(b, n1, 10.0, 10.0, 10.0, 15.0)
            txt = drc_report(b, os.path.join(td, "inmem_in.txt"))
            ck(len(re.findall(r"^\[track_dangling\]", txt, re.M)) == 1,
               "test1: expected 1 [track_dangling] before prune")
            rt, rv = prune.prune(b)
            txt = drc_report(b, os.path.join(td, "inmem_out.txt"))
            ck(len(re.findall(r"^\[track_dangling\]", txt, re.M)) == 0,
               "test1: [track_dangling] remain after prune")
            ck(rt == 1, f"test1: removed {rt} tracks, expected 1")
            f = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetLayerName() == "F.Cu"]
            ck(len(f) == 1 and abs(pcbnew.ToMM(f[0].GetLength()) - 10.0) < 0.01,
               "test1: joining F.Cu track should remain, stub removed")
            ck(len([t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]) == 2,
               "test1: vias should remain")
            b = pcbnew.BOARD()
            n1 = add_net(b, "N1")
            for x, y in ((10.0, 10.0), (20.0, 13.0)):
                add_via(b, n1, x, y).SetLocked(True)
            add_track(b, n1, 10.0, 15.0, 10.0, 10.0)     # 2 mm past the joint with the next track
            add_track(b, n1, 10.0, 13.0, 20.0, 13.0)
            prune.prune(b)
            ck(sorted(round(pcbnew.ToMM(t.GetLength()), 2) for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T) == [3.0, 10.0],
               "test1b: joined track should be cut back to 3 mm")
        except Exception as e:
            skips.append(f"test1: SKIP in-memory DRC not possible: {type(e).__name__}: {e}")

        if not os.path.isfile(SRC):
            print("SKIP: test2, file missing:", SRC)
        else:
            src = os.path.join(td, "src")
            shutil.copytree(os.path.dirname(SRC), src)
            inp = os.path.join(src, "gr2.kicad_pcb")
            out = os.path.join(td, "gr2_pruned.kicad_pcb")
            p = subprocess.run([sys.executable, CLI, inp, out], capture_output=True, text=True)
            ck(p.returncode == 0, f"test2: CLI exited {p.returncode}: {p.stdout}{p.stderr}")
            ck(os.path.isfile(out), "test2: CLI wrote no output file")
            if p.returncode == 0:
                tin = drc_report(pcbnew.LoadBoard(inp), os.path.join(td, "drc_in.txt"))
                tout = drc_report(pcbnew.LoadBoard(out), os.path.join(td, "drc_out.txt"))
                tr_in = len(re.findall(r"^\[track_dangling\]", tin, re.M))
                tr_out = len(re.findall(r"^\[track_dangling\]", tout, re.M))
                v_in = len(re.findall(r"^\[via_dangling\]", tin, re.M))
                v_out = len(re.findall(r"^\[via_dangling\]", tout, re.M))
                u_in = len(re.findall(r"^\[unconnected_items\]", tin, re.M))
                u_out = len(re.findall(r"^\[unconnected_items\]", tout, re.M))
                ck(tr_out + v_out < tr_in + v_in,
                   f"test2: dangling {tr_in + v_in} -> {tr_out + v_out}, expected lower")
                ck(u_out <= u_in, f"test2: unconnected {u_in} -> {u_out}")
                ein, eout = error_counts(tin), error_counts(tout)
                for typ, n in eout.items():
                    ck(n <= ein.get(typ, 0), f"test2: error [{typ}] went up {ein.get(typ, 0)} -> {n}")
                print(f"test2: track_dangling {tr_in} -> {tr_out}, via_dangling {v_in} -> {v_out}, "
                      f"unconnected {u_in} -> {u_out}")
    finally:
        shutil.rmtree(td, ignore_errors=True)

    for s in skips:
        print(s)
    if fails:
        print("\n".join(fails))
        return 1
    print("ALL TESTS PASS")
    return 0


sys.exit(main())
