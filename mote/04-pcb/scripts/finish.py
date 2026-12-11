#!/usr/bin/env python3
"""P4 step B5-B8: import Freerouting SES, add pours (In2 +3V3, B/F GND), GND stitching vias, project
net classes + custom DRC rules, refs to Fab. Run: finish.py routed_in.kicad_pcb in.ses out.kicad_pcb"""
import sys, os, json, math, subprocess, pcbnew
import wx; wx.DisableAsserts()  # KiCad 9: a wxDateTime assert dialog in WriteDRCReport blocks unattended runs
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
# every B/F GND fill fragment without a GND via gets candidate vias deep inside it (shapely erode, best first:
# far from its edge), then DRC removes bad ones; 4 rounds, each round tries the next candidates.
import re, tempfile
from shapely.geometry import Polygon, Point
def gvias(): return [t.GetPosition() for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
def spoly(o): return Polygon([(o.CPoint(i).x, o.CPoint(i).y) for i in range(o.PointCount())]).buffer(0)
tried = set()
from shapely.geometry import LineString, box
from shapely.ops import unary_union
KO = mm(0.225 + 0.11 + 0.05)                       # via radius + Power clearance + margin
obs = []
for t in b.GetTracks():
    if t.GetNetname() == "GND": continue
    if t.Type() == pcbnew.PCB_VIA_T: obs.append(Point(t.GetPosition().x, t.GetPosition().y).buffer(t.GetWidth() / 2 + KO + mm(0.05)))
    else: obs.append(LineString([(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)]).buffer(t.GetWidth() / 2 + KO))
for p in b.GetPads():
    bb = p.GetBoundingBox(); g = mm(0.15) if p.GetNetname() == "GND" else 0   # GND pads: keep vias off pads (no via-in-pad)
    obs.append(box(bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom()).buffer(KO + g if p.GetNetname() != "GND" else mm(0.3)))
OBS = unary_union(obs)
for rnd in range(4):
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    in1 = [spoly(z.GetFilledPolysList(pcbnew.In1_Cu).Outline(k)) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.GetLayer() == pcbnew.In1_Cu for k in range(z.GetFilledPolysList(pcbnew.In1_Cu).OutlineCount())]
    vs = gvias(); added = []
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != "GND" or z.GetLayer() not in (pcbnew.B_Cu, pcbnew.F_Cu): continue
        fp = z.GetFilledPolysList(z.GetLayer())
        for k in range(fp.OutlineCount()):
            frag = fp.Outline(k)
            if any(frag.PointInside(v) for v in vs): continue
            sp = spoly(frag)
            for hk in range(fp.HoleCount(k)): sp = sp.difference(spoly(fp.Hole(k, hk)))
            core = sp.buffer(-mm(0.33))
            if core.is_empty: continue
            core = core.intersection(__import__("shapely.ops", fromlist=["unary_union"]).unary_union([q.buffer(-mm(0.33)) for q in in1]))
            core = core.difference(OBS)
            if core.is_empty: continue
            x0, y0, x1, y1 = core.bounds; cand = []
            st = mm(0.1); x = x0
            while x <= x1:
                y = y0
                while y <= y1:
                    pt = Point(x, y)
                    if core.contains(pt) and (int(x), int(y)) not in tried: cand.append((-core.boundary.distance(pt), int(x), int(y)))
                    y += st
                x += st
            cand.sort(); pick = []
            for _, x, y in cand:
                if len(pick) < 3 and all((x - p[0]) ** 2 + (y - p[1]) ** 2 > mm(0.6) ** 2 for p in pick): pick.append((x, y))
            for x, y in pick:
                tried.add((x, y)); v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(x, y)); v.SetWidth(mm(0.45)); v.SetDrill(mm(0.2)); v.SetNet(b.FindNet("GND")); b.Add(v); new.append(v); added.append(v)
    rp = tempfile.mktemp(suffix=".txt"); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pcbnew.WriteDRCReport(b, rp, pcbnew.EDA_UNITS_MM, False)
    bad = set(re.findall(r"@\((\S+) mm, (\S+) mm\): Via \[GND\]", open(rp).read()))
    keep = []
    for v in new:
        q = v.GetPosition(); key = (f"{pcbnew.ToMM(q.x):.4f}", f"{pcbnew.ToMM(q.y):.4f}")
        if key in bad: b.Remove(v)
        else: keep.append(v)
    print("stitch round", rnd, "added", len(added), "removed", len(new) - len(keep), "kept", len(keep)); new = keep
    if not added and rnd: break
# GND pads in fill fragments that still have no GND via: a short stub track (0.25 mm) from the pad to a via
# within 1.6 mm; via clear of all other-net copper (OBS), stub clear of other-net copper on the pad layer. DRC check.
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
vs = gvias(); gnd = b.FindNet("GND"); stubs = []
in1u = unary_union([spoly(z.GetFilledPolysList(pcbnew.In1_Cu).Outline(k)).buffer(-mm(0.33)) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.GetLayer() == pcbnew.In1_Cu for k in range(z.GetFilledPolysList(pcbnew.In1_Cu).OutlineCount())])
def lobs(L):
    o = []
    for t in b.GetTracks():
        if t.GetNetname() == "GND": continue
        if t.Type() == pcbnew.PCB_VIA_T: o.append(Point(t.GetPosition().x, t.GetPosition().y).buffer(t.GetWidth() / 2 + mm(0.125 + 0.17)))
        elif t.GetLayer() == L: o.append(LineString([(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)]).buffer(t.GetWidth() / 2 + mm(0.125 + 0.17)))
    for p in b.GetPads():
        if p.GetNetname() != "GND" and p.IsOnLayer(L):
            bb = p.GetBoundingBox(); o.append(box(bb.GetX(), bb.GetY(), bb.GetRight(), bb.GetBottom()).buffer(mm(0.125 + 0.17)))
    return unary_union(o)
LOBS = {L: lobs(L) for L in (pcbnew.F_Cu, pcbnew.B_Cu)}
for z in b.Zones():
    if z.GetIsRuleArea() or z.GetNetname() != "GND" or z.GetLayer() not in (pcbnew.B_Cu, pcbnew.F_Cu): continue
    L = z.GetLayer(); fp = z.GetFilledPolysList(L)
    for k in range(fp.OutlineCount()):
        frag = fp.Outline(k)
        if any(frag.PointInside(v) for v in vs): continue
        for p in b.GetPads():
            if p.GetNetname() != "GND" or not p.IsOnLayer(L) or not frag.PointInside(p.GetPosition()): continue
            c = p.GetPosition(); best = None
            for i in range(-32, 33):
                for j in range(-32, 33):
                    d2 = i * i + j * j
                    if d2 < 64 or d2 > 1024 or (best and d2 >= best[0]): continue
                    x, y = c.x + mm(0.05) * i, c.y + mm(0.05) * j; pt = Point(x, y)
                    if OBS.contains(pt) or not in1u.contains(pt): continue
                    if LineString([(c.x, c.y), (x, y)]).intersects(LOBS[L]): continue
                    best = (d2, x, y)
            if not best: continue
            _, x, y = best; v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(int(x), int(y))); v.SetWidth(mm(0.45)); v.SetDrill(mm(0.2)); v.SetNet(gnd); b.Add(v)
            t = pcbnew.PCB_TRACK(b); t.SetStart(c); t.SetEnd(pcbnew.VECTOR2I(int(x), int(y))); t.SetWidth(mm(0.25)); t.SetLayer(L); t.SetNet(gnd); b.Add(t)
            stubs.append((v, t)); vs.append(v.GetPosition()); break
rp = tempfile.mktemp(suffix=".txt"); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.WriteDRCReport(b, rp, pcbnew.EDA_UNITS_MM, False); rep = open(rp).read()
bad = set(re.findall(r"@\((\S+) mm, (\S+) mm\): Via \[GND\]", rep)); nb = 0
for v, t in stubs:
    q = v.GetPosition()
    if (f"{pcbnew.ToMM(q.x):.4f}", f"{pcbnew.ToMM(q.y):.4f}") in bad: b.Remove(v); b.Remove(t); nb += 1
print("GND pad stubs: added", len(stubs), "removed by DRC", nb)
b.Save(OUT)
print("finished", OUT)
