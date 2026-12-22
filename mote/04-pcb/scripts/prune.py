#!/usr/bin/env python3
"""Remove dangling tracks and vias that KiCad DRC names, repeat until none remain. A track that joins other copper is cut back to the last joint.
Run: prune.py in.kicad_pcb out.kicad_pcb"""
import sys, os, re, math, tempfile
import pcbnew
import wx; wx.DisableAsserts()  # KiCad 9: a wxDateTime assert dialog in WriteDRCReport blocks unattended runs

TOL_MM = 0.002
MAX_PASSES = 10
TRK = re.compile(r"@\((\S+) mm, (\S+) mm\): Track \[(.+?)\] on (\S+), length (\S+) mm")
VIA = re.compile(r"@\((\S+) mm, (\S+) mm\): Via \[(.+?)\]")


def _report(board):
    fd, path = tempfile.mkstemp(suffix=".txt")
    os.close(fd)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pcbnew.WriteDRCReport(board, path, pcbnew.EDA_UNITS_MM, True)
    try:
        return open(path, encoding="utf-8", errors="replace").read()
    finally:
        os.remove(path)


def _blocks(text, kind):
    return re.findall(r"^\[" + kind + r"\].*?(?=^\[|\Z)", text, re.M | re.S)


def _near_end(tr, x, y):
    for p in (tr.GetStart(), tr.GetEnd()):
        if math.hypot(pcbnew.ToMM(p.x) - x, pcbnew.ToMM(p.y) - y) <= TOL_MM:
            return True
    return False


def _unconnected_count(board):
    board.BuildConnectivity()
    return board.GetConnectivity().GetUnconnectedCount(True)


def _trim(board, t, base):
    """Cut the loose end(s) of track t back to the outermost joint with copper of its net. True if t got shorter."""
    a, b = pcbnew.VECTOR2I(t.GetStart()), pcbnew.VECTOR2I(t.GetEnd())     # copies: GetStart gives a live reference
    dx, dy = b.x - a.x, b.y - a.y
    l2 = dx * dx + dy * dy
    if not l2:
        return False
    joints = []
    for o in list(board.GetTracks()) + list(board.GetPads()):
        if o.GetNetname() != t.GetNetname() or not o.IsOnLayer(t.GetLayer()) or o.m_Uuid == t.m_Uuid:
            continue
        joints += [f for f, p in ((0.0, a), (1.0, b)) if o.HitTest(p)]
        for p in ([o.GetStart(), o.GetEnd()] if o.Type() == pcbnew.PCB_TRACE_T else [o.GetPosition()]):
            if t.HitTest(p):
                joints.append(min(1.0, max(0.0, ((p.x - a.x) * dx + (p.y - a.y) * dy) / l2)))
    if not joints:
        return False
    lo, hi = min(joints), max(joints)
    if (hi - lo) * math.sqrt(l2) < pcbnew.FromMM(0.01) or (1 - hi + lo) * math.sqrt(l2) < pcbnew.FromMM(0.01):
        return False
    t.SetStart(pcbnew.VECTOR2I(round(a.x + lo * dx), round(a.y + lo * dy)))
    t.SetEnd(pcbnew.VECTOR2I(round(a.x + hi * dx), round(a.y + hi * dy)))
    if _unconnected_count(board) > base:
        t.SetStart(a)
        t.SetEnd(b)
        return False
    return True


def _prune_pass(board, text):
    tracks = [t for t in board.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]
    vias = [t for t in board.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
    named = set()
    for blk in _blocks(text, "track_dangling"):
        m = TRK.search(blk)
        if not m:
            continue
        x, y = float(m.group(1)), float(m.group(2))
        net, layer, L = m.group(3), m.group(4), round(float(m.group(5)), 3)
        pool = [t for t in tracks if not t.IsLocked() and t.GetNetname() == net
                and t.GetLayerName() == layer and round(pcbnew.ToMM(t.GetLength()), 3) == L]
        near = [t for t in pool if _near_end(t, x, y)]
        for t in (near or pool):
            named.add(id(t))
    vdead = set()
    for blk in _blocks(text, "via_dangling"):
        m = VIA.search(blk)
        if not m:
            continue
        x, y, net = float(m.group(1)), float(m.group(2)), m.group(3)
        for v in vias:
            if v.IsLocked() or v.GetNetname() != net:
                continue
            p = v.GetPosition()
            if math.hypot(pcbnew.ToMM(p.x) - x, pcbnew.ToMM(p.y) - y) <= TOL_MM:
                vdead.add(id(v))
    n_t = n_v = 0
    kept = []
    for item in [t for t in tracks if id(t) in named] + [v for v in vias if id(v) in vdead]:
        if item.IsLocked():
            continue
        before = _unconnected_count(board)
        board.Remove(item)
        after = _unconnected_count(board)
        if after > before:
            board.Add(item)
            n_t += item.Type() == pcbnew.PCB_TRACE_T and _trim(board, item, before)
        else:
            kept.append(item)
            if item.Type() == pcbnew.PCB_VIA_T:
                n_v += 1
            else:
                n_t += 1
    for item in kept:
        board.Delete(item)  # Remove leaves GetTracks() un-iterable on the next pass; Delete clears it
    return n_t, n_v


def prune(board):
    """Remove DRC-named dangling tracks and vias. Return (n_tracks_removed, n_vias_removed)."""
    tot_t = tot_v = 0
    for n in range(1, MAX_PASSES + 1):
        nt, nv = _prune_pass(board, _report(board))
        print(f"pass {n}: tracks {nt} vias {nv}")
        tot_t += nt
        tot_v += nv
        if not (nt or nv):
            break
    return tot_t, tot_v


def _unconnected(board):
    return len(_blocks(_report(board), "unconnected_items"))


def main():
    if len(sys.argv) != 3:
        print("usage: prune.py in.kicad_pcb out.kicad_pcb")
        return 2
    board = pcbnew.LoadBoard(sys.argv[1])
    u0 = _unconnected(board)
    prune(board)
    fd, tmp = tempfile.mkstemp(suffix=".kicad_pcb")  # reload so DRC sees a clean board, not one edited in memory
    os.close(fd)
    board.Save(tmp)
    u1 = _unconnected(pcbnew.LoadBoard(tmp))
    os.remove(tmp)
    print(f"unconnected before {u0} after {u1}")
    if u1 > u0:
        return 1
    board.Save(sys.argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main())
