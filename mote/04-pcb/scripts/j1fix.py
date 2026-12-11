#!/usr/bin/env python3
"""Remove J1 (USB-C, est footprint) pads whose centre is off the board (inside the USB-C notch). The vendor
drawing host is blocked here; the shell legs must be checked against the Same Sky drawing (CR-P4-11).
Run: j1fix.py in.kicad_pcb out.kicad_pcb"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); ol = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ol)
m = b.FindFootprintByReference("J1"); gone = []
for p in list(m.Pads()):
    if not ol.Contains(p.GetPosition()):
        gone.append((p.GetNumber(), round(pcbnew.ToMM(p.GetPosition().x) - 100, 2), round(172 - pcbnew.ToMM(p.GetPosition().y), 2))); m.Remove(p)
b.Save(sys.argv[2]); print("J1 pads removed (off board):", gone)
