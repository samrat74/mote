#!/usr/bin/env python3
"""G5 helper: widen power segments (> 1 mm long) below the G5 width (SYS/VBAT/VBUS 0.4, other power 0.3); DRC after,
and put back every segment that the wider copper puts into a DRC item. Run: widen.py in.kicad_pcb out.kicad_pcb"""
import sys, re, tempfile, pcbnew
import wx; wx.DisableAsserts()  # KiCad 9: a wxDateTime assert dialog in WriteDRCReport blocks unattended runs
mm = pcbnew.FromMM
HI = {"SYS", "VBAT", "VBUS"}; POW = HI | {"+3V3", "GND", "SPK_P", "SPK_M", "+13V_OLED", "BOOST_SW", "BUCK_SW", "AVDD_3V3", "+1V8_CODEC"}
b = pcbnew.LoadBoard(sys.argv[1]); ch = []
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T or t.GetNetname() not in POW or t.GetLength() <= mm(1.0): continue
    w = mm(0.4) if t.GetNetname() in HI else mm(0.3)
    if t.GetWidth() < w: ch.append((t, t.GetWidth())); t.SetWidth(w)
for rnd in range(3):
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); rp = tempfile.mktemp(); pcbnew.WriteDRCReport(b, rp, pcbnew.EDA_UNITS_MM, False)
    t_ = open(rp).read(); bad = set()
    for blk in re.findall(r"^\[(?:clearance|copper_edge_clearance|hole_clearance|track_width)\].*?(?=^\[|\Z)", t_, re.M | re.S):
        for m in re.finditer(r"Track \[(.+?)\] on (\S+), length (\S+) mm", blk): bad.add((m.group(1), m.group(2), m.group(3)))
    back = [(t, w0) for t, w0 in ch if (t.GetNetname(), t.GetLayerName(), f"{pcbnew.ToMM(t.GetLength()):.4f}") in bad]
    for t, w0 in back: t.SetWidth(w0)
    ch = [c for c in ch if c not in back]
    print("round", rnd, "kept wide", len(ch), "put back", len(back))
    if not back: break
b.Save(sys.argv[2])
