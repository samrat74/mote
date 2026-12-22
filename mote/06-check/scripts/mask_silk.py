"""JLCPCB limits that KiCad DRC does not find: solder mask opening to other copper, copper round holes without metal, silkscreen.
Run with the KiCad python: mask_silk.py board.kicad_pcb [-v]   Prints PASS or FAIL for each limit.
Limits: jlcpcb.com/capabilities/pcb-capabilities, read 22 Dec 2026."""
import sys
import wx, pcbnew
wx.DisableAsserts()
MM, NM = pcbnew.ToMM, pcbnew.FromMM
MASK, NPTH, LINE, SILK = 0.09, 0.20, 0.15, 0.15
REACH = NM(0.30)   # gaps larger than this are not measured
SIDES = ((pcbnew.F_Cu, pcbnew.F_Mask, pcbnew.F_SilkS), (pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.B_SilkS))


def poly(item, layer, grow=0):
    p = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(p, layer, grow, NM(0.002), pcbnew.ERROR_INSIDE)
    return p


def gap(a, b):
    """Distance in mm between two polygons, None if it is larger than REACH."""
    if not a.Collide(b, REACH):
        return None
    if a.Collide(b, 0):
        return 0.0
    lo, hi = 0, REACH
    while hi - lo > 500:
        m = (lo + hi) // 2
        lo, hi = (lo, m) if a.Collide(b, m) else (m, hi)
    return round(MM(hi), 3)


BOX = {}


def box(i):
    k = i.m_Uuid.AsString()
    if k not in BOX:
        b = i.GetBoundingBox(); BOX[k] = b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom()
    return BOX[k]


def near(a, b, r=NM(0.6)):
    (l, t, x, y), (l2, t2, x2, y2) = box(a), box(b)
    return l - r < x2 and l2 < x + r and t - r < y2 and t2 < y + r


def openings(board, cu, mask):
    """(pad, mask opening polygon) on one side."""
    return [(p, poly(p, cu, p.GetSolderMaskExpansion(mask))) for p in board.GetPads() if p.IsOnLayer(mask)]


def hole(pad):
    p = pcbnew.SHAPE_POLY_SET()
    pad.TransformHoleToPolygon(p, 0, NM(0.002), pcbnew.ERROR_INSIDE)
    return p


def name(i):
    return f"{i.GetParentFootprint().GetReference()}.{i.GetNumber() or '-'}" if i.GetClass() == "PAD" else i.GetClass()[4:].lower()


def mask_gaps(board):
    out = []
    for cu, mask, _ in SIDES:
        copper = [i for i in list(board.GetTracks()) + list(board.GetPads()) if i.IsOnLayer(cu)]
        for pad, op in openings(board, cu, mask):
            for i in copper:
                if i.GetNetCode() != pad.GetNetCode() and near(pad, i):
                    d = gap(op, poly(i, cu))
                    if d is not None:
                        out.append((d, f"{name(pad)} ({pad.GetNetname()}) to {name(i)} ({i.GetNetname()})", pad.GetPosition()))
            for z in board.Zones():
                if not z.GetIsRuleArea() and z.IsOnLayer(cu) and z.GetNetCode() != pad.GetNetCode() and near(pad, z):
                    cut = pcbnew.SHAPE_POLY_SET(op); cut.Inflate(REACH, pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, NM(0.002))
                    cut.BooleanIntersection(z.GetFilledPolysList(cu))   # only the part near the pad: the full zone is very slow
                    d = gap(op, cut) if cut.OutlineCount() else None
                    if d is not None:
                        out.append((d, f"{name(pad)} ({pad.GetNetname()}) to zone ({z.GetNetname()})", pad.GetPosition()))
    return out


def npth_gaps(board):
    out, copper = [], list(board.GetTracks()) + list(board.GetPads())
    for h in (p for p in board.GetPads() if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH):
        hp = hole(h)
        for cu in board.GetEnabledLayers().CuStack():
            for i in copper:
                if near(h, i) and i.IsOnLayer(cu) and i.m_Uuid.AsString() != h.m_Uuid.AsString():
                    d = gap(hp, poly(i, cu))
                    if d is not None:
                        out.append((d, f"hole in {name(h)} to {name(i)} {board.GetLayerName(cu)}", h.GetPosition()))
            if h.IsOnLayer(cu) and h.GetShape(cu) == pcbnew.PAD_SHAPE_CUSTOM:   # its own land goes round the hole
                out.append((0.0, f"hole in {name(h)} is inside its own land", h.GetPosition()))
    return out


def silk_items(board, layer):
    for f in board.GetFootprints():
        for g in list(f.GraphicalItems()) + [t for t in f.GetFields() if t.IsVisible()]:
            if g.GetLayer() == layer:
                yield f.GetReference(), g
    for g in board.GetDrawings():
        if g.GetLayer() == layer:
            yield "board", g


def silk_gaps(board):
    thin, close = [], []
    for cu, mask, silk in SIDES:
        ops = openings(board, cu, mask)
        holes = [(p, hole(p)) for p in board.GetPads() if p.HasHole()]
        for ref, g in silk_items(board, silk):
            w = g.GetWidth() if g.GetClass() == "PCB_SHAPE" else g.GetTextThickness()
            if w < NM(LINE):
                thin.append((MM(w), f"{ref} line", g.GetPosition()))
            s = poly(g, silk)
            ds = [(gap(s, q), p) for p, q in ops + holes if near(p, g)]
            ds = [(d, name(p)) for d, p in ds if d is not None]
            if ds:
                close.append((min(ds)[0], f"{ref} line to {min(ds)[1]}", g.GetPosition()))
    return thin, close


def main():
    board = pcbnew.LoadBoard(sys.argv[1]); ok = True
    thin, close = silk_gaps(board)
    for title, limit, rows in (("mask opening to other copper", MASK, mask_gaps(board)), ("copper to hole without metal", NPTH, npth_gaps(board)),
                               ("silkscreen line width", LINE, thin), ("silkscreen to mask opening or hole", SILK, close)):
        rows.sort(key=lambda r: r[:2]); bad = [r for r in rows if r[0] < limit - 0.0011]   # 0.001 mm is the search step and the arc error
        ok &= not bad
        print("FAIL" if bad else "PASS", f"{title}: limit {limit}, {len(bad)} items below it, smallest {rows[0][0] if rows else '-'}")
        for d, what, at in rows[:12] if "-v" in sys.argv else bad[:8]:
            print(f"      {d:.3f} {what} at {MM(at.x):.2f}, {MM(at.y):.2f}")
    print("PASS" if ok else "FAIL")
    return not ok


if __name__ == "__main__":
    sys.exit(main())
