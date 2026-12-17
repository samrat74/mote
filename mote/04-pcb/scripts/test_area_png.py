#!/usr/bin/env python3
"""Test area_png.py rendering. Prints ALL TESTS PASS or exits 1."""
import os, sys
import pcbnew
import wx
wx.DisableAsserts()

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BOARD = os.path.join(ROOT, "04-pcb", "rev4e", "mote.kicad_pcb")
DRC = os.path.join(HERE, "fixtures", "drc-9-open.txt")  # frozen: the live board has 0 opens
OUT = os.path.join(ROOT, "04-pcb", "tmp_test")
sys.path.insert(0, HERE)
import area_png


def colours(path):
    img = wx.Bitmap(path).ConvertToImage()
    seen = set()
    for x in range(0, img.GetWidth(), 2):
        for y in range(0, img.GetHeight(), 2):
            seen.add((img.GetRed(x, y), img.GetGreen(x, y), img.GetBlue(x, y)))
    return seen


def magenta(path):
    img = wx.Bitmap(path).ConvertToImage()
    n = 0
    for x in range(img.GetWidth()):
        for y in range(img.GetHeight()):
            if img.GetRed(x, y) > 200 and img.GetGreen(x, y) < 80 and img.GetBlue(x, y) > 200:
                n += 1
    return n


def main():
    fails = []

    def ck(cond, msg):
        if not cond:
            fails.append(msg)

    os.makedirs(OUT, exist_ok=True)
    board = pcbnew.LoadBoard(BOARD)
    fp = next((f for f in board.GetFootprints() if f.GetReference() == "J1"), None)
    ck(fp is not None, "J1 not found")
    if fp is None:
        print("\n".join(fails))
        return 1
    p = fp.GetPosition()
    cx, cy = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
    box = (cx - 5, cy - 4, cx + 5, cy + 4)
    png = os.path.join(OUT, "area_png_test.png")
    w, h = area_png.render(board, png, box, 40)
    ck(os.path.isfile(png), "render wrote no PNG")
    ew = int(round(10 * 40 + 2 * area_png.MARGIN))
    eh = int(round(8 * 40 + area_png.MARGIN + area_png.LEGEND))
    ck(abs(w - ew) <= 2 and abs(h - eh) <= 2,
       f"size {w}x{h}, expected about {ew}x{eh}")
    ck(len(colours(png)) > 3, "image uses 3 or fewer colours")

    import opens
    first = opens.read_opens(DRC)[0]
    dpng = os.path.join(OUT, "area_png_drc.png")
    area_png.render(board, dpng, first["box"], 40, None, DRC, ())
    ck(magenta(dpng) > 0, "no magenta pixels for DRC open")

    if fails:
        print("\n".join(fails))
        return 1
    print(f"area_png: {w}x{h}, {len(colours(png))} colours, DRC magenta present")
    print("ALL TESTS PASS")
    return 0


sys.exit(main())
