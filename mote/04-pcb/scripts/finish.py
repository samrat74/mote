#!/usr/bin/env python3
"""P4 step B5-B8: import Freerouting SES, add pours (In2 +3V3, B/F GND), GND stitching vias, project
net classes + custom DRC rules, refs to Fab. Run: finish.py routed_in.kicad_pcb in.ses out.kicad_pcb"""
import sys, os, json, math, subprocess, pcbnew
IN, SES, OUT = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
if SES == "-":                               # board already has its tracks (imp.py + gridroute.py done)
    import shutil; shutil.copy(IN, OUT)
else:
    subprocess.run([sys.executable, os.path.join(HERE, "imp.py"), IN, SES, OUT], check=True)

POWER = ["VBUS", "SYS", "VBAT", "+3V3", "GND", "SPK_P", "SPK_M", "+13V_OLED", "BOOST_SW", "BUCK_SW", "AVDD_3V3", "+1V8_CODEC"]
USB = ["USB_DP", "USB_DN", "USB_C_DP", "USB_C_DN"]
base = OUT[:-len(".kicad_pcb")]
src = IN[:-len(".kicad_pcb")] + ".kicad_pro"
pro = json.load(open(src)) if os.path.exists(src) else json.load(open(os.path.join(os.path.dirname(IN), "mote.kicad_pro")))
cl0 = pro["net_settings"]["classes"][0]
CLR = float(os.environ.get("CLR", "0.13")); cl0.update(clearance=CLR, track_width=0.15, via_diameter=0.45, via_drill=0.2)
pro["net_settings"]["classes"] = [cl0, dict(cl0, name="Power", track_width=0.3, clearance=max(CLR, 0.11)), dict(cl0, name="USB", clearance=0.15, track_width=0.2)]
pro["net_settings"]["netclass_patterns"] = [{"netclass": "Power", "pattern": n} for n in POWER] + [{"netclass": "USB", "pattern": n} for n in USB]
json.dump(pro, open(base + ".kicad_pro", "w"), indent=2)
open(base + ".kicad_dru", "w").write('''(version 1)
# JLCPCB 4-layer limits with margin (P4 rules, rev 4). Power min 0.2 mm = neck-down at fine-pitch pads; gate G5 checks 0.3 mm on every power segment longer than 1 mm.
(rule "power track width" (condition "A.NetClass == 'Power' && A.Type == 'track'") (constraint track_width (min 0.2mm)))
(rule "usb track width" (condition "A.NetClass == 'USB' && A.Type == 'track'") (constraint track_width (min 0.2mm)))
(rule "min via" (condition "A.Type == 'via'") (constraint hole_size (min 0.2mm)) (constraint via_diameter (min 0.4mm)))
(rule "annular" (constraint annular_width (min 0.1mm)))
''')

mm = pcbnew.FromMM; OX, OY, H = 100.0, 100.0, 72.0
b = pcbnew.LoadBoard(OUT)
def kp(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + H - y))
WX, WY, WR = 23.3, 18.3, 17.0
def keyhole(R):   # board minus the wheel circle, as one outline (zone holes crash KiCad 7 on load)
    a0 = math.asin(0.05 / R); n = 96
    arc = [(WX + R * math.cos(-math.pi / 2 - a0 - (2 * math.pi - 2 * a0) * i / n), WY + R * math.sin(-math.pi / 2 - a0 - (2 * math.pi - 2 * a0) * i / n)) for i in range(n + 1)]
    return [(0, 0), (WX - 0.05, 0)] + arc + [(WX + 0.05, 0), (46.6, 0), (46.6, 72), (0, 72)]
def pour(layer, net, prio=0, pts=((0, 0), (46.6, 0), (46.6, 72), (0, 72))):
    z = pcbnew.ZONE(b); z.SetLayer(layer); o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(mm(OX + x), mm(OY + H - y))
    z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio); z.SetLocalClearance(mm(0.2)); z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if net == "GND" else pcbnew.ZONE_CONNECTION_THERMAL)   # reflow only: solid GND joins (no starved thermals)
    z.SetThermalReliefGap(mm(0.2)); z.SetThermalReliefSpokeWidth(mm(0.3)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z); return z
pour(pcbnew.In2_Cu, "+3V3"); pour(pcbnew.B_Cu, "GND"); pour(pcbnew.F_Cu, "GND", pts=keyhole(WR + 1.5))   # no front GND near the electrodes (QTAN0079)
for m in b.GetFootprints():                      # refs to Fab: JLCPCB assembly needs no silk refs; clears silk DRC noise
    m.Reference().SetLayer(pcbnew.B_Fab if m.IsFlipped() else pcbnew.F_Fab)
# GND stitching vias: 2 mm grid where B.Cu GND fill and In1 GND fill overlap, outside the electrode ring;
# then DRC, and remove every new via that has any DRC item (clearance, hole, edge). Repeat once.
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
fills = {}
for z in b.Zones():
    if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.GetAssignedPriority() == 0:
        fills[z.GetLayer()] = z.GetFilledPolysList(z.GetLayer())
new = []
for i in range(1, 24):
    for j in range(1, 36):
        x, y = i * 2.0, j * 2.0
        r = math.hypot(x - WX, y - WY)
        if 5.0 < r < WR + 1.0: continue
        p = kp(x, y)
        if all(fills[L].Contains(p) for L in (pcbnew.B_Cu, pcbnew.In1_Cu) if L in fills):
            v = pcbnew.PCB_VIA(b); v.SetPosition(p); v.SetWidth(mm(0.45)); v.SetDrill(mm(0.2)); v.SetNet(b.FindNet("GND")); b.Add(v); new.append(v)
# every B/F GND fill fragment without a via gets candidates on a 0.4 mm grid (best first: far from its edge)
def gvias(): return [t.GetPosition() for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"] + [v.GetPosition() for v in new]
in1all = [z.GetFilledPolysList(pcbnew.In1_Cu) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.GetLayer() == pcbnew.In1_Cu]
for L in (pcbnew.B_Cu, pcbnew.F_Cu):
    if L not in fills: continue
    fp = fills[L]; vs = gvias()
    for k in range(fp.OutlineCount()):
        frag = fp.Outline(k)
        if any(frag.PointInside(v) for v in vs): continue
        bb = frag.BBox(); cand = []
        x = bb.GetX()
        while x < bb.GetRight():
            y = bb.GetY()
            while y < bb.GetBottom():
                p = pcbnew.VECTOR2I(int(x), int(y))
                if frag.PointInside(p) and any(f.Contains(p) for f in in1all):
                    cand.append(p)        # in the wheel ring too: the electrode zone makes a 0.2 mm void round it
                y += mm(0.4)
            x += mm(0.4)
        pick = []
        for p in cand:                                   # up to 6 tries per fragment, >= 1 mm apart; DRC keeps the good ones
            if len(pick) < 6 and all((p.x - q.x) ** 2 + (p.y - q.y) ** 2 > mm(1.0) ** 2 for q in pick + vs): pick.append(p)
        for p in pick:
            v = pcbnew.PCB_VIA(b); v.SetPosition(p); v.SetWidth(mm(0.45)); v.SetDrill(mm(0.2)); v.SetNet(b.FindNet("GND")); b.Add(v); new.append(v)
import re, tempfile
for rnd in range(2):
    rp = tempfile.mktemp(suffix=".txt"); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.WriteDRCReport(b, rp, pcbnew.EDA_UNITS_MILLIMETRES, False)
    bad = set(re.findall(r"@\((\S+) mm, (\S+) mm\): Via \[GND\]", open(rp).read()))
    keep = []
    for v in new:
        q = v.GetPosition(); key = (f"{pcbnew.ToMM(q.x):.4f}", f"{pcbnew.ToMM(q.y):.4f}")
        if key in bad: b.Remove(v)
        else: keep.append(v)
    print("stitch round", rnd, "removed", len(new) - len(keep), "kept", len(keep)); new = keep
b.Save(OUT)
print("finished", OUT)
