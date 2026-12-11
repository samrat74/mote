#!/usr/bin/env python3
"""Rev 4e prep (11 Dec 2026, cloud): rev 4d board + F1 fast-charge parts + antenna copper keep-out.
NO routing. The PC (KiCad 9) session routes R42/R43/C41 by hand.
Run (pcbnew Python, KiCad 7 or 9):  python3 add_f1.py <in.kicad_pcb> <board_outline.json> <out.kicad_pcb>
- Net IO3_SPARE -> CC_SENSE (U1 pad 15, TP31, any copper on it).
- Adds R42 (CC1-CC_SENSE), R43 (CC2-CC_SENSE) 100k 0402, C41 (CC_SENSE-GND) 10 nF 0402 on the back,
  in free spots near U1 pad 15 (0.3 mm from other courtyards/pads, 0.5 mm from the edge).
- Adds rule area ANT_KEEPOUT on all copper layers from board_outline.json `antenna_copper_keepout` (CR-P2-8),
  then refills zones."""
import sys, json, math, pcbnew
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import unary_union
IN, OUTL, OUT = sys.argv[1:4]
OX, OY, H = 100.0, 100.0, 72.0
mm = pcbnew.FromMM
def kp(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + H - y))
b = pcbnew.LoadBoard(IN)
K = json.load(open(OUTL))["keepouts"]

def net(name):
    n = b.FindNet(name)
    if not n:
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n
old = b.FindNet("IO3_SPARE"); cc = net("CC_SENSE")
if old:
    for p in b.GetPads():
        if p.GetNetname() == "IO3_SPARE": p.SetNet(cc)
    for t in b.GetTracks():
        if t.GetNetname() == "IO3_SPARE": t.SetNet(cc)

KI = "/usr/share/kicad/footprints" if len(sys.argv) < 5 else sys.argv[4]
NEW = {"R42": ("100k 1%", "Resistor_SMD", "R_0402_1005Metric", "C25741", ("CC1", "CC_SENSE")),
       "R43": ("100k 1%", "Resistor_SMD", "R_0402_1005Metric", "C25741", ("CC2", "CC_SENSE")),
       "C41": ("10nF", "Capacitor_SMD", "C_0402_1005Metric", "C15195", ("CC_SENSE", "GND"))}
u1 = b.FindFootprintByReference("U1")
p15 = [p for p in u1.Pads() if p.GetNumber() == "15"][0].GetPosition()
ax, ay = pcbnew.ToMM(p15.x) - OX, OY + H - pcbnew.ToMM(p15.y)

def boxes(skip):
    r = []
    for m in b.GetFootprints():
        if not m.IsFlipped() or m.GetReference() == skip: continue
        bb = m.GetBoundingBox(False, False)
        for p in m.Pads(): bb.Merge(p.GetBoundingBox())
        r.append((pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
    return r
outline = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(outline)
# B.Cu tracks and all vias of other nets (new pads must not land on existing copper)
def T(v): return pcbnew.ToMM(v.x), pcbnew.ToMM(v.y)
cu = []
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA": cu.append(Point(*T(t.GetPosition())).buffer(pcbnew.ToMM(t.GetWidth()) / 2))
    elif t.GetLayer() == pcbnew.B_Cu: cu.append(LineString([T(t.GetStart()), T(t.GetEnd())]).buffer(pcbnew.ToMM(t.GetWidth()) / 2))
cu = unary_union(cu)
def ok(bb, others):
    x0, y0, x1, y1 = bb
    if cu.intersects(sbox(x0 - 0.15, y0 - 0.15, x1 + 0.15, y1 + 0.15)): return False
    for (a0, b0, a1, b1) in others:
        if not (x1 + 0.3 <= a0 or a1 + 0.3 <= x0 or y1 + 0.3 <= b0 or b1 + 0.3 <= y0): return False
    return all(outline.Contains(pcbnew.VECTOR2I(mm(x + dx), mm(y + dy))) for x, y in ((x0, y0), (x1, y1), (x0, y1), (x1, y0))
               for dx, dy in ((-0.5, 0), (0.5, 0), (0, -0.5), (0, 0.5)))
for ref, (val, lib, fpn, lcsc, nets) in NEW.items():
    if b.FindFootprintByReference(ref): continue
    m = pcbnew.FootprintLoad(f"{KI}/{lib}.pretty", fpn)
    m.SetReference(ref); m.SetValue(val); m.SetField("LCSC", lcsc) if hasattr(m, "SetField") else None
    b.Add(m); m.Flip(m.GetPosition(), True)
    for p in m.Pads(): p.SetNet(net(nets[int(p.GetNumber()) - 1]))
    others, done = boxes(ref), False
    for rad in [i * 0.3 for i in range(1, 120)]:
        for k in range(max(8, int(2 * math.pi * rad / 0.4))):
            a = 2 * math.pi * k / max(8, int(2 * math.pi * rad / 0.4))
            for rot in (0, 90):
                m.SetOrientationDegrees(rot); m.SetPosition(kp(ax + rad * math.cos(a), ay + rad * math.sin(a)))
                bb = m.GetBoundingBox(False, False)
                for p in m.Pads(): bb.Merge(p.GetBoundingBox())
                me = (pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom()))
                if ok(me, others): done = True; break
            if done: break
        if done: break
    pos = m.GetPosition()
    print(ref, "placed" if done else "NOT PLACED", round(pcbnew.ToMM(pos.x) - OX, 2), round(OY + H - pcbnew.ToMM(pos.y), 2))

r = K["antenna_copper_keepout"]["rect"]; x, y, w, h = r
z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName("ANT_KEEPOUT")
ls = pcbnew.LSET(); [ls.AddLayer(l) for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)]
z.SetLayerSet(ls)
z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowCopperPour(True)
z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
ol = z.Outline(); ol.NewOutline()
for px, py in ((x, y), (x + w, y), (x + w, y + h), (x, y + h)): ol.Append(kp(px, py))
b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(OUT)
print("saved", OUT)
