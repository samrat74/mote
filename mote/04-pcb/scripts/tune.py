#!/usr/bin/env python3
"""Lengthen one net by ADD_MM with one rectangular bump on a straight track.
Run: tune.py in.kicad_pcb out.kicad_pcb NET ADD_MM"""
import sys, math, pcbnew
import wx; wx.DisableAsserts()
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union

CLR = pcbnew.FromMM(0.15)
EDGE = pcbnew.FromMM(0.35)
RULE = pcbnew.FromMM(0.05)


def ring(chain):
    return [(pcbnew.ToMM(chain.CPoint(i).x), pcbnew.ToMM(chain.CPoint(i).y))
            for i in range(chain.PointCount())]


def poly_union(ps):
    polys = []
    for i in range(ps.OutlineCount()):
        shell = ring(ps.Outline(i))
        holes = [ring(ps.Hole(i, j)) for j in range(ps.HoleCount(i))]
        p = Polygon(shell, holes)
        if not p.is_valid:
            p = p.buffer(0)
        polys.append(p)
    return unary_union(polys) if polys else None


def net_length(board, net):
    return sum(pcbnew.ToMM(t.GetLength()) for t in board.GetTracks()
               if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == net)


def other_copper(board, net):
    """layer -> {(netcode, shape)} for other-net copper (zones are not checked)."""
    out = {}
    for t in board.GetTracks():
        if t.GetNetCode() == net:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            for l in t.GetLayerSet().CuStack():
                out.setdefault(l, []).append((t.GetNetCode(), t.GetEffectiveShape(l)))
        else:
            l = t.GetLayer()
            out.setdefault(l, []).append((t.GetNetCode(), t.GetEffectiveShape(l)))
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if p.GetNetCode() == net:
                continue
            for l in p.GetLayerSet().CuStack():
                out.setdefault(l, []).append((p.GetNetCode(), p.GetEffectiveShape(l)))
    return out


def main():
    in_path, out_path, net, add = sys.argv[1:5]
    add = float(add)
    board = pcbnew.LoadBoard(in_path)

    ps = pcbnew.SHAPE_POLY_SET()
    if not board.GetBoardPolygonOutlines(ps):
        print("tune: no room")
        return 2
    edge = poly_union(ps).boundary

    rules = []
    for z in list(board.Zones()) + [z for m in board.GetFootprints() for z in m.Zones()]:
        if not z.GetIsRuleArea() or not z.GetDoNotAllowTracks():
            continue
        geom = poly_union(z.Outline())
        if geom is not None:
            rules.append(({l for l in z.GetLayerSet().Seq()}, geom))

    copper = other_copper(board, board.FindNet(net).GetNetCode())
    before = net_length(board, net)

    tracks = [t for t in board.GetTracks()
              if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() == net]
    tracks.sort(key=lambda t: t.GetLength(), reverse=True)

    h = int(round(pcbnew.FromMM(add / 2.0)))
    chosen = None
    for t in tracks:
        a, b, w, ly = t.GetStart(), t.GetEnd(), t.GetWidth(), t.GetLayer()
        L = math.hypot(b.x - a.x, b.y - a.y)
        s = max(3 * w, pcbnew.FromMM(0.5))
        if L <= s or h <= 0:
            continue
        ux, uy = (b.x - a.x) / L, (b.y - a.y) / L
        mx, my = (a.x + b.x) / 2.0, (a.y + b.y) / 2.0
        p1 = (mx - ux * s / 2.0, my - uy * s / 2.0)
        p2 = (mx + ux * s / 2.0, my + uy * s / 2.0)
        for side in (1, -1):
            nx, ny = -uy * side, ux * side
            o1 = (p1[0] + nx * h, p1[1] + ny * h)
            o2 = (p2[0] + nx * h, p2[1] + ny * h)
            pts = [(a.x, a.y), p1, o1, o2, p2, (b.x, b.y)]
            segs = [(pts[i], pts[i + 1]) for i in range(5)]
            if all(new_seg_ok(seg, w, ly, copper, edge, rules) for seg in segs):
                chosen = (t, segs)
                break
        if chosen:
            break

    if not chosen:
        print("tune: no room")
        return 2

    t, segs = chosen
    ly, w, net_obj, layer_name = t.GetLayer(), t.GetWidth(), t.GetNet(), t.GetLayerName()
    board.Delete(t)
    for p0, p1 in segs:
        nt = pcbnew.PCB_TRACK(board)
        nt.SetStart(pcbnew.VECTOR2I(int(round(p0[0])), int(round(p0[1]))))
        nt.SetEnd(pcbnew.VECTOR2I(int(round(p1[0])), int(round(p1[1]))))
        nt.SetLayer(ly); nt.SetWidth(w); nt.SetNet(net_obj)
        board.Add(nt)

    after = net_length(board, net)
    x, y = pcbnew.ToMM(segs[1][0][0]), pcbnew.ToMM(segs[1][0][1])
    print(f"tune: {net} +{add:.3f} mm on {layer_name} at ({x:.3f}, {y:.3f}) "
          f"h={pcbnew.ToMM(h):.3f}; length before {before:.3f} after {after:.3f}")
    pcbnew.SaveBoard(out_path, board)
    return 0


def new_seg_ok(seg, w, ly, copper, edge, rules):
    p0, p1 = seg
    ax, ay = int(round(p0[0])), int(round(p0[1]))
    bx, by = int(round(p1[0])), int(round(p1[1]))
    shape = pcbnew.SHAPE_SEGMENT(pcbnew.VECTOR2I(ax, ay), pcbnew.VECTOR2I(bx, by))
    shape.SetWidth(w)
    for nc, other in copper.get(ly, []):
        if shape.Collide(other, CLR):
            return False
    line = LineString([(pcbnew.ToMM(ax), pcbnew.ToMM(ay)),
                       (pcbnew.ToMM(bx), pcbnew.ToMM(by))])
    half = pcbnew.ToMM(w) / 2.0
    if edge.distance(line) - half < pcbnew.ToMM(EDGE) - 1e-9:
        return False
    for layers, geom in rules:
        if ly in layers and geom.distance(line) < pcbnew.ToMM(RULE) + half - 1e-9:
            return False
    return True


sys.exit(main())
