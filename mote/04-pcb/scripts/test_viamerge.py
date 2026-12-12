#!/usr/bin/env python3
"""Test viamerge.py on in-memory boards and on the tmp_test/gr2 board. Prints ALL TESTS PASS or exits 1."""
import os, sys, re, math, subprocess, tempfile, shutil
import pcbnew
import wx; wx.DisableAsserts()

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CLI = os.path.join(HERE, "viamerge.py")
SRC = os.path.join(ROOT, "04-pcb", "tmp_test", "gr2.kicad_pcb")
sys.path.insert(0, HERE)
import viamerge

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


def vias(b):
    return [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]


def near(p, x, y):
    return math.hypot(pcbnew.ToMM(p.x) - x, pcbnew.ToMM(p.y) - y) <= 0.011


def drc_counts(board, rp):
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.WriteDRCReport(board, rp, pcbnew.EDA_UNITS_MM, False)
    txt = open(rp, encoding="utf-8", errors="replace").read()
    return len(re.findall(r"^\[hole_to_hole\]", txt, re.M)), \
        len(re.findall(r"^\[unconnected_items\]", txt, re.M))


def main():
    td = tempfile.mkdtemp(prefix="viamerge_test_")
    fails = []

    def ck(cond, msg):
        if not cond:
            fails.append(msg)

    try:
        b = pcbnew.BOARD()
        n1 = add_net(b, "N1")
        add_via(b, n1, 10.0, 10.0)
        add_via(b, n1, 10.1, 10.0)
        add_track(b, n1, 9.0, 10.0, 10.0, 10.0)
        add_track(b, n1, 11.1, 10.0, 10.1, 10.0)
        add_track(b, n1, 10.1, 11.0, 10.1, 10.0, pcbnew.B_Cu)
        merges = viamerge.merge_close_vias(b)
        vv = vias(b)
        ck(len(merges) == 1, f"test1: {len(merges)} merges, expected 1")
        ck(len(vv) == 1, f"test1: {len(vv)} vias left, expected 1")
        if vv:
            kp = vv[0].GetPosition()
            ck(near(kp, 10.1, 10.0), f"test1: kept via at ({pcbnew.ToMM(kp.x):.3f}, {pcbnew.ToMM(kp.y):.3f}), expected (10.100, 10.000)")
            fars = [(9.0, 10.0), (11.1, 10.0), (10.1, 11.0)]
            for t in b.GetTracks():
                if t.Type() != pcbnew.PCB_TRACE_T:
                    continue
                for e in (t.GetStart(), t.GetEnd()):
                    ck(near(e, pcbnew.ToMM(kp.x), pcbnew.ToMM(kp.y)) or any(near(e, x, y) for x, y in fars),
                       "test1: track end not at kept via or its far end")
            ck(len([t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]) == 3,
               "test1: track count changed")

        b = pcbnew.BOARD()
        n1 = add_net(b, "N1")
        add_via(b, n1, 10.0, 10.0)
        add_via(b, n1, 11.0, 10.0)
        merges = viamerge.merge_close_vias(b)
        ck(merges == [], f"test2: merged {merges}, expected none")
        ck(len(vias(b)) == 2, f"test2: {len(vias(b))} vias, expected 2")

        b = pcbnew.BOARD()
        n1 = add_net(b, "N1")
        n2 = add_net(b, "N2")
        add_via(b, n1, 10.0, 10.0)
        add_via(b, n2, 10.1, 10.0)
        merges = viamerge.merge_close_vias(b)
        ck(merges == [], f"test3: merged {merges}, expected none")
        ck(len(vias(b)) == 2, f"test3: {len(vias(b))} vias, expected 2")

        b = pcbnew.BOARD()
        n1 = add_net(b, "N1")
        add_via(b, n1, 10.0, 10.0)
        add_via(b, n1, 10.15, 10.0)
        add_via(b, n1, 10.3, 10.0)
        viamerge.merge_close_vias(b)
        ck(len(vias(b)) == 1, f"test4: {len(vias(b))} vias left, expected 1")

        b = pcbnew.BOARD()
        n1 = add_net(b, "N1")
        v1 = add_via(b, n1, 10.0, 10.0)
        v2 = add_via(b, n1, 10.01, 10.0)
        skip = {v1.m_Uuid.AsString(), v2.m_Uuid.AsString()}
        merges = viamerge.merge_close_vias(b, skip=skip)
        ck(merges == [], f"test6: merged {merges} with skip, expected none")
        ck(len(vias(b)) == 2, f"test6: {len(vias(b))} vias, expected 2")

        if not os.path.isfile(SRC):
            print("SKIP: test5, file missing:", SRC)
        else:
            inp = os.path.join(td, "src", "gr2.kicad_pcb")
            out = os.path.join(td, "gr2_merged.kicad_pcb")
            shutil.copytree(os.path.dirname(SRC), os.path.join(td, "src"))
            p = subprocess.run([sys.executable, CLI, inp, out], capture_output=True, text=True)
            ck(p.returncode == 0, f"test5: CLI exited {p.returncode}: {p.stdout}{p.stderr}")
            ck(os.path.isfile(out), "test5: CLI wrote no output file")
            if p.returncode == 0:
                h2h_in, unr_in = drc_counts(pcbnew.LoadBoard(inp), os.path.join(td, "drc_in.txt"))
                h2h_out, unr_out = drc_counts(pcbnew.LoadBoard(out), os.path.join(td, "drc_out.txt"))
                ck(h2h_out == 0, f"test5: output has {h2h_out} [hole_to_hole], expected 0")
                ck(unr_out <= unr_in, f"test5: unconnected items {unr_in} -> {unr_out}")
                print(f"test5: hole_to_hole {h2h_in} -> {h2h_out}, unconnected {unr_in} -> {unr_out}")
    finally:
        shutil.rmtree(td, ignore_errors=True)

    if fails:
        print("\n".join(fails))
        return 1
    print("ALL TESTS PASS")
    return 0


sys.exit(main())
