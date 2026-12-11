#!/usr/bin/env python3
"""Test tune.py on rev4e USB_DN. Prints ALL TESTS PASS or exits 1."""
import os, sys, subprocess, tempfile, shutil
import pcbnew
import wx; wx.DisableAsserts()

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BOARD = "04-pcb/rev4e/mote.kicad_pcb"
TUNE = os.path.join(HERE, "tune.py")
CLR = pcbnew.FromMM(0.15)


def lengths(b):
    d = {}
    for t in b.GetTracks():
        if t.Type() != pcbnew.PCB_TRACE_T:
            continue
        d[t.GetNetname()] = d.get(t.GetNetname(), 0.0) + pcbnew.ToMM(t.GetLength())
    return d


def pad_nets(b):
    return {(m.GetReference(), p.GetNumber()): p.GetNetname()
            for m in b.GetFootprints() for p in m.Pads()}


def key(t):
    a, z = t.GetStart(), t.GetEnd()
    if (a.x, a.y) > (z.x, z.y):
        a, z = z, a
    return (t.GetNetname(), t.GetLayer(), t.GetWidth(), a.x, a.y, z.x, z.y)


def other_copper(b, netcode):
    out = {}
    for t in b.GetTracks():
        if t.GetNetCode() == netcode:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            for l in t.GetLayerSet().CuStack():
                out.setdefault(l, []).append(t.GetEffectiveShape(l))
        else:
            l = t.GetLayer()
            out.setdefault(l, []).append(t.GetEffectiveShape(l))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetCode() == netcode:
                continue
            for l in p.GetLayerSet().CuStack():
                out.setdefault(l, []).append(p.GetEffectiveShape(l))
    return out


def main():
    td = tempfile.mkdtemp(prefix="tune_test_", dir=HERE)
    fails = []

    def ck(cond, msg):
        if not cond:
            fails.append(msg)

    try:
        inp = os.path.join(td, "in.kicad_pcb")
        out = os.path.join(td, "out.kicad_pcb")
        shutil.copy(os.path.join(ROOT, BOARD), inp)

        p = subprocess.run([sys.executable, TUNE, inp, out, "USB_DN", "0.5"],
                           cwd=ROOT, capture_output=True, text=True)
        ck(p.returncode == 0, f"tune 0.5 exited {p.returncode}: {p.stdout}{p.stderr}")
        if p.returncode == 0:
            before = pcbnew.LoadBoard(inp)
            after = pcbnew.LoadBoard(out)
            lb, la = lengths(before), lengths(after)
            delta = la.get("USB_DN", 0.0) - lb.get("USB_DN", 0.0)
            ck(abs(delta - 0.5) <= 0.01, f"USB_DN grew {delta:.4f} mm, expected 0.500")
            for n in set(lb) | set(la):
                if n != "USB_DN":
                    ck(abs(lb.get(n, 0.0) - la.get(n, 0.0)) <= 0.001,
                       f"net {n} length changed {lb.get(n, 0):.4f} -> {la.get(n, 0):.4f}")
            ck(pad_nets(before) == pad_nets(after), "pad nets changed")

            old_keys = {key(t) for t in before.GetTracks()}
            new = [t for t in after.GetTracks() if key(t) not in old_keys]
            ck(len(new) >= 3, f"expected new segments, found {len(new)}")
            ck(all(t.GetNetname() == "USB_DN" for t in new), "new track not on USB_DN")
            cop = other_copper(after, after.FindNet("USB_DN").GetNetCode())
            for t in new:
                sh = t.GetEffectiveShape(t.GetLayer())
                for o in cop.get(t.GetLayer(), []):
                    ck(not sh.Collide(o, CLR),
                       f"new {t.GetNetname()} seg on {t.GetLayerName()} closer than 0.15 mm to other copper")
        else:
            ck(not os.path.exists(out), "tune 0.5 failed but wrote the out file")

        out2 = os.path.join(td, "out_big.kicad_pcb")
        p2 = subprocess.run([sys.executable, TUNE, inp, out2, "USB_DN", "50"],
                            cwd=ROOT, capture_output=True, text=True)
        ck(p2.returncode in (0, 2), f"tune 50 exited {p2.returncode}")
        if p2.returncode == 2:
            ck(not os.path.exists(out2), "tune 50 said no room but wrote the out file")
        elif p2.returncode == 0:
            b2 = pcbnew.LoadBoard(inp)
            a2 = pcbnew.LoadBoard(out2)
            l2b, l2a = lengths(b2), lengths(a2)
            d2 = l2a.get("USB_DN", 0.0) - l2b.get("USB_DN", 0.0)
            ck(abs(d2 - 50.0) <= 0.01, f"tune 50 grew {d2:.4f} mm, expected 50.000")
    finally:
        shutil.rmtree(td, ignore_errors=True)

    if fails:
        print("\n".join(fails))
        return 1
    print("ALL TESTS PASS")
    return 0


sys.exit(main())
