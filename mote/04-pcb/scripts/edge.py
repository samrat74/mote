#!/usr/bin/env python3
"""Edge.Cuts from 02-case/board_outline.json (front-view board frame, KiCad = (100 + x, 172 - y)).
place.py calls draw(); alone it replaces the Edge.Cuts of a board:
python edge.py <in.kicad_pcb> <board_outline.json> <out.kicad_pcb>"""
import sys, json
import pcbnew
OX, OY, H = 100.0, 100.0, 72.0


def kp(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + H - y))


def poly(board, pts, layer=pcbnew.Edge_Cuts):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (x0, y0) == (x1, y1):
            continue
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(kp(x0, y0)); s.SetEnd(kp(x1, y1)); s.SetLayer(layer); s.SetWidth(pcbnew.FromMM(0.1))
        board.Add(s)


def draw(board, o):
    poly(board, [tuple(p) for p in o["outline"]])
    for h in o["holes"]:
        poly(board, [tuple(p) for p in h[:-1]])


if __name__ == "__main__":
    import wx; wx.DisableAsserts()
    b = pcbnew.LoadBoard(sys.argv[1])
    old = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts]
    for d in old:
        b.Delete(d)
    draw(b, json.load(open(sys.argv[2])))
    pcbnew.SaveBoard(sys.argv[3], b)
    print(f"Edge.Cuts: {len(old)} old shapes replaced")
