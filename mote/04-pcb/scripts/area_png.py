#!/usr/bin/env python3
"""Render a board area to PNG for hand-routing.
Run: area_png.py board.kicad_pcb out.png x0 y0 x1 y1 [--px 40] [--layers F.Cu,In2.Cu,B.Cu]
                 [--drc drc.txt] [--net N]..."""
import sys, os, math, argparse
import pcbnew
import wx
wx.DisableAsserts()  # KiCad 9 raises dialog asserts on some via/fill getters

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from opens import read_opens

MARGIN = 40     # left/top/right margin in px
LEGEND = 30     # bottom legend height in px
COLS = {"F.Cu": (214, 39, 40), "In1.Cu": (214, 180, 20),
        "In2.Cu": (30, 160, 70), "B.Cu": (40, 80, 200)}
_APP = None


def _rgba(rgb, a):
    return wx.Colour(rgb[0], rgb[1], rgb[2], a)


def _poly(gc, pts, fill, pen, w=1):
    if len(pts) < 2:
        return
    path = gc.CreatePath()
    path.MoveToPoint(pts[0][0], pts[0][1])
    for p in pts[1:]:
        path.AddLineToPoint(p[0], p[1])
    path.CloseSubpath()
    gc.SetBrush(gc.CreateBrush(wx.Brush(fill)) if fill else wx.TRANSPARENT_BRUSH)
    gc.SetPen(wx.Pen(pen, w) if pen else wx.TRANSPARENT_PEN)
    gc.DrawPath(path)


def _chain(gc, ch, sx, sy):
    return [(sx(pcbnew.ToMM(ch.CPoint(j).x)), sy(pcbnew.ToMM(ch.CPoint(j).y)))
            for j in range(ch.PointCount())]


def _hatch(gc, pts, col):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    h = max(y1 - y0, 1)
    gc.SetPen(wx.Pen(col, 1))
    off = x0 - h
    while off < x1:
        gc.StrokeLine(max(off, x0), y0 + max(x0 - off, 0), min(off + h, x1), y1 - max(off + h - x1, 0))
        off += 8


def render(board, out, box, px=40, layers=None, drc=None, nets=()):
    if isinstance(board, str):
        board = pcbnew.LoadBoard(board)
    x0, y0, x1, y1 = (float(v) for v in box)
    names = ["F.Cu", "In2.Cu", "B.Cu"] if layers is None else list(layers)
    ids = {pcbnew.LayerName(i): i for i in board.GetEnabledLayers().Seq()}
    lsel = [(nm, ids[nm]) for nm in names if nm in ids]
    lid_set = {lid for _, lid in lsel}
    nets = set(nets or ())
    sx = lambda x: MARGIN + (x - x0) * px
    sy = lambda y: MARGIN + (y - y0) * px
    W, H = int(round((x1 - x0) * px)) + 2 * MARGIN, int(round((y1 - y0) * px)) + MARGIN + LEGEND

    global _APP
    if wx.GetApp() is None:
        _APP = wx.App(False)
    bmp = wx.Bitmap(W, H)
    dc = wx.MemoryDC(bmp)
    dc.SetBackground(wx.Brush(wx.Colour(255, 255, 255)))
    dc.Clear()
    gc = wx.GraphicsContext.Create(dc)
    full = (MARGIN, MARGIN, MARGIN + (x1 - x0) * px, MARGIN + (y1 - y0) * px)

    glyph = wx.Font(wx.FontInfo(7))
    tag = wx.Font(wx.FontInfo(8))
    gc.SetFont(glyph, wx.Colour(150, 150, 150))
    gc.SetPen(wx.Pen(wx.Colour(228, 228, 228), 1))
    for gx in range(math.ceil(x0), math.floor(x1) + 1):
        gc.StrokeLine(sx(gx), full[1], sx(gx), full[3])
    for gy in range(math.ceil(y0), math.floor(y1) + 1):
        gc.StrokeLine(full[0], sy(gy), full[2], sy(gy))

    for z in board.Zones():
        if z.GetIsRuleArea():
            for lid in z.GetLayerSet().Seq():
                ol = z.Outline()
                for i in range(ol.OutlineCount()):
                    pts = _chain(gc, ol.Outline(i), sx, sy)
                    _poly(gc, pts, None, wx.Colour(220, 30, 30, 180), 2)
                    _hatch(gc, pts, wx.Colour(220, 30, 30, 90))
            nm = z.GetZoneName()
            if nm:
                bb = z.Outline().BBox()
                gc.SetFont(tag, wx.Colour(200, 20, 20))
                gc.DrawText(nm, sx(pcbnew.ToMM(bb.GetX())), sy(pcbnew.ToMM(bb.GetY())) - 10)
            continue
        sel = (not nets) or (z.GetNetname() in nets)
        for nm, lid in lsel:
            if not z.HasFilledPolysForLayer(lid):
                continue
            polys = z.GetFilledPolysList(lid)
            c = COLS.get(nm, (120, 120, 120))
            fill, pen = _rgba(c, 60 if sel else 20), _rgba(c, 110 if sel else 40)
            for i in range(polys.OutlineCount()):
                _poly(gc, _chain(gc, polys.Outline(i), sx, sy), fill, pen, 1)

    gc.SetPen(wx.Pen(wx.Colour(60, 60, 60), 1))
    for d in board.GetDrawings():
        if d.GetLayer() != pcbnew.Edge_Cuts or d.GetShape() != pcbnew.SHAPE_T_SEGMENT:
            continue
        s, e = d.GetStart(), d.GetEnd()
        gc.StrokeLine(sx(pcbnew.ToMM(s.x)), sy(pcbnew.ToMM(s.y)),
                      sx(pcbnew.ToMM(e.x)), sy(pcbnew.ToMM(e.y)))

    for fp in board.GetFootprints():
        for pad in fp.Pads():
            p = pad.GetPosition()
            mx, my = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
            if not (x0 - 2 <= mx <= x1 + 2 and y0 - 2 <= my <= y1 + 2):
                continue
            drawn = False
            sel = (not nets) or (pad.GetNetname() in nets)
            for nm, lid in lsel:
                if not pad.IsOnLayer(lid):
                    continue
                try:
                    poly = pad.GetEffectivePolygon(lid)
                except Exception:
                    continue
                c = COLS[nm]
                for i in range(poly.OutlineCount()):
                    _poly(gc, _chain(gc, poly.Outline(i), sx, sy),
                          _rgba(c, 200 if sel else 60), _rgba(c, 230 if sel else 80), 1)
                drawn = True
            if drawn and px >= 30:
                gc.SetFont(tag, wx.Colour(20, 20, 20))
                gc.DrawText(f"{fp.GetReference()}:{pad.GetNumber()} {pad.GetNetname()}",
                            sx(mx) + 2, sy(my) - 6)

    for t in board.GetTracks():
        if t.Type() != pcbnew.PCB_TRACE_T or t.GetLayer() not in lid_set:
            continue
        nm = pcbnew.LayerName(t.GetLayer())
        c = COLS.get(nm, (120, 120, 120))
        sel = (not nets) or (t.GetNetname() in nets)
        w = max(1, int(round(pcbnew.ToMM(t.GetWidth()) * px)))
        gc.SetPen(wx.Pen(_rgba(c, 150 if sel else 45), w))
        s, e = t.GetStart(), t.GetEnd()
        gc.StrokeLine(sx(pcbnew.ToMM(s.x)), sy(pcbnew.ToMM(s.y)),
                      sx(pcbnew.ToMM(e.x)), sy(pcbnew.ToMM(e.y)))

    for t in board.GetTracks():
        if t.Type() != pcbnew.PCB_VIA_T:
            continue
        p = t.GetPosition()
        cx, cy = sx(pcbnew.ToMM(p.x)), sy(pcbnew.ToMM(p.y))
        rw = pcbnew.ToMM(t.GetWidth()) / 2 * px
        rd = pcbnew.ToMM(t.GetDrillValue()) / 2 * px
        gc.SetPen(wx.TRANSPARENT_PEN)
        gc.SetBrush(gc.CreateBrush(wx.Brush(wx.Colour(70, 70, 70, 200))))
        gc.DrawEllipse(cx - rw, cy - rw, rw * 2, rw * 2)
        gc.SetBrush(gc.CreateBrush(wx.Brush(wx.Colour(255, 255, 255))))
        gc.DrawEllipse(cx - rd, cy - rd, rd * 2, rd * 2)

    if drc:
        for o in read_opens(drc):
            bx0, by0, bx1, by1 = o["box"]
            if bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1:
                continue
            ax, ay = sx(o["a"]["x"]), sy(o["a"]["y"])
            bx, by = sx(o["b"]["x"]), sy(o["b"]["y"])
            gc.SetPen(wx.Pen(wx.Colour(255, 0, 255), 4))
            gc.StrokeLine(ax, ay, bx, by)
            gc.SetFont(tag, wx.Colour(180, 0, 180))
            gc.DrawText(o["net"], (ax + bx) / 2 + 2, (ay + by) / 2 - 6)

    gc.SetFont(glyph, wx.Colour(40, 40, 40))
    gc.SetPen(wx.Pen(wx.Colour(80, 80, 80), 1))
    for gx in range(math.ceil(x0), math.floor(x1) + 1):
        gc.StrokeLine(sx(gx), MARGIN - 4, sx(gx), MARGIN)
        if gx % 5 == 0:
            gc.DrawText(str(gx), sx(gx) - 6, 2)
    for gy in range(math.ceil(y0), math.floor(y1) + 1):
        gc.StrokeLine(MARGIN - 4, sy(gy), MARGIN, sy(gy))
        if gy % 5 == 0:
            gc.DrawText(str(gy), 2, sy(gy) - 5)

    lx = MARGIN
    ly = MARGIN + (y1 - y0) * px + 6
    for nm, lid in lsel:
        c = COLS[nm]
        gc.SetBrush(gc.CreateBrush(wx.Brush(c)))
        gc.SetPen(wx.Pen(wx.Colour(40, 40, 40), 1))
        gc.DrawRectangle(lx, ly, 14, 10)
        gc.SetFont(glyph, wx.Colour(40, 40, 40))
        gc.DrawText(nm, lx + 18, ly - 1)
        lx += 26 + len(nm) * 6 + 10

    dc.SelectObject(wx.NullBitmap)
    bmp.SaveFile(out, wx.BITMAP_TYPE_PNG)
    return W, H


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("out")
    ap.add_argument("box", nargs=4, type=float)
    ap.add_argument("--px", type=int, default=40)
    ap.add_argument("--layers", default="F.Cu,In2.Cu,B.Cu")
    ap.add_argument("--drc")
    ap.add_argument("--net", action="append", default=[])
    a = ap.parse_args(argv)
    render(a.board, a.out, a.box, a.px, a.layers.split(","), a.drc, a.net)
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
