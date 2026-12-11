#!/usr/bin/env python3
"""Test upd_fp.py on rev4e J5 + SW2-SW4. Prints ALL TESTS PASS or exits 1."""
import os, sys, subprocess, tempfile, shutil
import pcbnew
import wx; wx.DisableAsserts()

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BOARD = "04-pcb/rev4e/mote.kicad_pcb"
LIB = "04-pcb/lib/Mote.pretty"
REFS = ["J5", "SW2", "SW3", "SW4"]
TOL = pcbnew.FromMM(0.001)


def same(a, b):
    return abs(a.x - b.x) <= TOL and abs(a.y - b.y) <= TOL


def main():
    td = tempfile.mkdtemp()
    out = os.path.join(td, "out.kicad_pcb")
    fails = []

    def ck(cond, msg):
        if not cond:
            fails.append(msg)

    try:
        p = subprocess.run([sys.executable, os.path.join(HERE, "upd_fp.py"), BOARD,
                            LIB, out, ",".join(REFS)],
                           cwd=ROOT, capture_output=True, text=True)
        if p.returncode:
            print(p.stdout)
            print(p.stderr)
            return 1
        before = pcbnew.LoadBoard(os.path.join(ROOT, BOARD))
        after = pcbnew.LoadBoard(out)
        old = {f.GetReference(): f for f in before.GetFootprints()}
        new = {f.GetReference(): f for f in after.GetFootprints()}
        ck(set(old) == set(new), "footprint set changed")

        for ref in REFS:
            o, n = old[ref], new[ref]
            lib = pcbnew.FootprintLoad(os.path.join(ROOT, LIB), o.GetFPID().GetLibItemName())
            ck(same(o.GetPosition(), n.GetPosition()), f"{ref}: position moved")
            ck(abs(o.GetOrientationDegrees() - n.GetOrientationDegrees()) < 1e-4,
               f"{ref}: orientation changed")
            ck(o.GetLayer() == n.GetLayer() and o.IsFlipped() == n.IsFlipped(),
               f"{ref}: layer changed")
            ck(len(n.Pads()) == len(lib.Pads()), f"{ref}: pad count != lib")
            ck(sorted(x.GetNumber() for x in n.Pads())
               == sorted(x.GetNumber() for x in lib.Pads()), f"{ref}: pad numbers != lib")
            om = {}
            for pad in o.Pads():
                om.setdefault(pad.GetNumber(), pad)
            nm = {}
            for pad in n.Pads():
                nm.setdefault(pad.GetNumber(), pad)
            for num, pad in nm.items():
                if num and num in om:
                    ck(pad.GetNetname() == om[num].GetNetname(),
                       f"{ref}: pad {num} net {pad.GetNetname()} != {om[num].GetNetname()}")
            ck(n.GetPath().AsString() == o.GetPath().AsString(), f"{ref}: path changed")

        ck(len(new["J5"].Zones()) == 3, "J5: expected 3 zones")

        for ref in set(old) - set(REFS):
            o, n = old[ref], new[ref]
            ck(same(o.GetPosition(), n.GetPosition()), f"{ref}: unrelated footprint moved")
            ck(abs(o.GetOrientationDegrees() - n.GetOrientationDegrees()) < 1e-4,
               f"{ref}: unrelated footprint rotated")
            ck(o.GetLayer() == n.GetLayer(), f"{ref}: unrelated footprint layer changed")
            ck(sorted((x.GetNumber(), x.GetNetname()) for x in o.Pads())
               == sorted((x.GetNumber(), x.GetNetname()) for x in n.Pads()),
               f"{ref}: unrelated footprint pad nets changed")

        clr = pcbnew.FromMM(0.10) - 1
        pads = [pad for ref in REFS for pad in new[ref].Pads()]
        for t in after.GetTracks():
            for pad in pads:
                if pad.GetNetCode() == t.GetNetCode():
                    continue
                for layer in pad.GetLayerSet().CuStack():
                    if (t.IsOnLayer(layer)
                            and pad.GetEffectiveShape(layer).Collide(t.GetEffectiveShape(layer), clr)):
                        fails.append(f"track/via {t.GetNetname()} within 0.10 mm of "
                                     f"{pad.GetParentFootprint().GetReference()} pad {pad.GetNumber()}")
                        break

        p = subprocess.run([sys.executable, os.path.join(HERE, "upd_fp.py"), BOARD, LIB, out, "R5@139;148;90"],
                           cwd=ROOT, capture_output=True, text=True)
        r5 = pcbnew.LoadBoard(out).FindFootprintByReference("R5")
        ck(p.returncode == 0 and same(r5.GetPosition(), pcbnew.VECTOR2I(pcbnew.FromMM(139), pcbnew.FromMM(148)))
           and abs(r5.GetOrientationDegrees() - 90) < 1e-4, "R5@: move failed")
        ck(sorted(x.GetNetname() for x in r5.Pads()) == sorted(x.GetNetname() for x in old["R5"].Pads()),
           "R5@: nets changed")
    finally:
        shutil.rmtree(td, ignore_errors=True)

    if fails:
        print("\n".join(fails))
        return 1
    print("ALL TESTS PASS")
    return 0


sys.exit(main())
