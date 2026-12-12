#!/usr/bin/env python3
"""Merge same-net through vias whose holes are closer than the board hole-to-hole minimum.
Run: viamerge.py in.kicad_pcb out.kicad_pcb"""
import sys, math, pcbnew
import wx; wx.DisableAsserts()  # KiCad 9: a wxDateTime assert dialog in WriteDRCReport blocks unattended runs

TOL = pcbnew.FromMM(0.01)


def _near(p, q):
    return math.hypot(p.x - q.x, p.y - q.y) <= TOL


def _through(v):
    return (v.Type() == pcbnew.PCB_VIA_T and v.GetViaType() == pcbnew.VIATYPE_THROUGH
            and v.TopLayer() == pcbnew.F_Cu and v.BottomLayer() == pcbnew.B_Cu)


def _tracks_on(board, via):
    c = via.GetPosition(); n = 0
    for t in board.GetTracks():
        if t.Type() != pcbnew.PCB_TRACE_T or t.GetNetCode() != via.GetNetCode():
            continue
        if _near(t.GetStart(), c) or _near(t.GetEnd(), c):
            n += 1
    return n


def _move_tracks(board, net_code, old, new):
    for t in list(board.GetTracks()):
        if t.Type() != pcbnew.PCB_TRACE_T or t.GetNetCode() != net_code:
            continue
        moved = False
        if _near(t.GetStart(), old):
            t.SetStart(new); moved = True
        if _near(t.GetEnd(), old):
            t.SetEnd(new); moved = True
        if moved and t.GetLength() == 0:
            board.Remove(t)


def merge_close_vias(board, h2h_mm=None, skip=None):
    """Remove same-net through vias closer than (drill1 + drill2) / 2 + hole-to-hole minimum.
    skip: m_Uuid strings to leave alone (gridroute parks ripped items on top of each other).
    Returns [(net, (removed x_mm, y_mm), (kept x_mm, y_mm))]."""
    h2h = board.GetDesignSettings().m_HoleToHoleMin if h2h_mm is None else pcbnew.FromMM(h2h_mm)
    skip = set() if skip is None else skip
    out = []
    while True:
        vias = [t for t in board.GetTracks() if _through(t) and t.m_Uuid.AsString() not in skip]
        vias.sort(key=lambda v: (v.GetNetCode(), v.GetPosition().x, v.GetPosition().y, v.m_Uuid.AsString()))
        pair = None
        for i, a in enumerate(vias):
            for c in vias[i + 1:]:
                if a.GetNetCode() != c.GetNetCode():
                    continue
                pa, pc = a.GetPosition(), c.GetPosition()
                d = math.hypot(pa.x - pc.x, pa.y - pc.y)
                lim = (a.GetDrillValue() + c.GetDrillValue()) / 2 + h2h
                if d < lim:
                    if a.IsLocked() and c.IsLocked():
                        continue
                    pair = (a, c); break
            if pair:
                break
        if pair is None:
            break
        a, c = pair
        if a.IsLocked():
            keep, lose = a, c
        elif c.IsLocked():
            keep, lose = c, a
        else:
            na, nc = _tracks_on(board, a), _tracks_on(board, c)
            keep, lose = (a, c) if na >= nc else (c, a)
        rp, kp = lose.GetPosition(), keep.GetPosition()
        _move_tracks(board, keep.GetNetCode(), rp, kp)
        board.Remove(lose)
        out.append((keep.GetNetname(), (pcbnew.ToMM(rp.x), pcbnew.ToMM(rp.y)),
                    (pcbnew.ToMM(kp.x), pcbnew.ToMM(kp.y))))
    return out


def main():
    board = pcbnew.LoadBoard(sys.argv[1])
    merges = merge_close_vias(board)
    for net, rm, kp in merges:
        print(f"merge {net}: ({rm[0]:.3f}, {rm[1]:.3f}) -> ({kp[0]:.3f}, {kp[1]:.3f})")
    board.Save(sys.argv[2])
    print(f"merged {len(merges)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
