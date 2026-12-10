#!/usr/bin/env python3
"""P4 step 5: build mote.kicad_pcb from 01-schematic/mote.net and 02-case/board_outline.json.
Run (KiCad 7 or later pcbnew Python):  python3 place.py <mote.net> <board_outline.json> <out.kicad_pcb>
Front-view coordinates (x right, y up, origin board lower-left) as in board_outline.json.
KiCad position = (OX + x, OY + 72 - y). Parts on the back are flipped. Status: first pass (est)."""
import sys, json, math, collections
import pcbnew, sexpdata as S
NET, OUTL, OUT = sys.argv[1:4]
KI = "/usr/share/kicad/footprints"; MOTE = __file__.rsplit("/scripts/", 1)[0] + "/lib/Mote.pretty"
OX, OY, H = 100.0, 100.0, 72.0
mm = pcbnew.FromMM
def kp(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + H - y))

# ---------- netlist ----------
d = S.loads(open(NET).read())
def f(t, n): return [x for x in t if isinstance(x, list) and x and x[0] == S.Symbol(n)]
comps = {}
for c in f(f(d, "components")[0], "comp"):
    comps[f(c, "ref")[0][1]] = (f(c, "value")[0][1], f(c, "footprint")[0][1])
padnet = collections.defaultdict(dict)
for n in f(f(d, "nets")[0], "net"):
    nm = f(n, "name")[0][1]
    for nd in f(n, "node"):
        padnet[f(nd, "ref")[0][1]][str(f(nd, "pin")[0][1])] = nm

board = pcbnew.BOARD()
ds = board.GetDesignSettings()
board.SetCopperLayerCount(4)
for lid, nm in ((pcbnew.In1_Cu, "In1.Cu GND"), (pcbnew.In2_Cu, "In2.Cu PWR")):
    board.SetLayerName(lid, nm.split()[0])
ds.SetBoardThickness(mm(1.0))
ds.m_TrackMinWidth = mm(0.1); ds.m_MinClearance = mm(0.1); ds.m_ViasMinSize = mm(0.4)
ds.m_MinThroughDrill = mm(0.2); ds.m_HoleClearance = mm(0.2); ds.m_CopperEdgeClearance = mm(0.3)
ns = ds.m_NetSettings
dc = ns.m_DefaultNetClass
dc.SetClearance(mm(0.1)); dc.SetTrackWidth(mm(0.15)); dc.SetViaDiameter(mm(0.4)); dc.SetViaDrill(mm(0.2))
def netclass(name, track, clr, nets_):
    nc = pcbnew.NETCLASS(name); nc.SetTrackWidth(mm(track)); nc.SetClearance(mm(clr))
    nc.SetViaDiameter(mm(0.5)); nc.SetViaDrill(mm(0.25))
    ns.m_NetClasses[name] = nc
    for n_ in nets_: ns.m_NetClassPatternAssignments.append((n_, name)) if hasattr(ns, "m_NetClassPatternAssignments") else None
    return nc
nets = {}
for nm in sorted({n for p in padnet.values() for n in p.values()}):
    ni = pcbnew.NETINFO_ITEM(board, nm); board.Add(ni); nets[nm] = ni

# ---------- outline ----------
o = json.load(open(OUTL))
def poly(pts, layer=pcbnew.Edge_Cuts):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (x0, y0) == (x1, y1): continue
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(kp(x0, y0)); s.SetEnd(kp(x1, y1)); s.SetLayer(layer); s.SetWidth(mm(0.1)); board.Add(s)
poly([tuple(p) for p in o["outline"]])
for h in o["holes"]: poly([tuple(p) for p in h[:-1]])
K = o["keepouts"]

# ---------- footprints ----------
ALT = {"Inductor_SMD:L_0806_2016Metric": "Inductor_SMD:L_0805_2012Metric"}  # KiCad 7 lib has no 0806 (KiCad 9 has)
def load(fp):
    lib, name = ALT.get(fp, fp).split(":")
    return pcbnew.FootprintLoad(MOTE if lib == "Mote" else f"{KI}/{lib}.pretty", name)
fps = {}
for ref, (val, fp) in comps.items():
    m = load(fp); assert m, fp
    m.SetReference(ref); m.SetValue(val); board.Add(m); fps[ref] = m
    for p in m.Pads():
        nm = padnet[ref].get(p.GetNumber())
        if nm: p.SetNet(nets[nm])

# The KiCad WROOM-1 footprint has a 48 x 41 mm antenna rule area. The 02-case outline already cuts the
# board away under the antenna, so P4 removes that rule area and uses the module body (25.5 x 18) instead.
for z in list(fps["U1"].Zones()): fps["U1"].Remove(z)
for g in list(fps["U1"].GraphicalItems()):
    if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd): fps["U1"].Remove(g)
r_ = pcbnew.FP_SHAPE(fps["U1"]); r_.SetShape(pcbnew.SHAPE_T_RECT); r_.SetLayer(pcbnew.F_CrtYd); r_.SetWidth(mm(0.05))
r_.SetStart0(pcbnew.VECTOR2I(mm(-9.25), mm(-12.95))); r_.SetEnd0(pcbnew.VECTOR2I(mm(9.25), mm(12.95))); fps["U1"].Add(r_)
def bbox(m):
    """front-view bbox (x0, y0, x1, y1) in mm of the courtyard (module: body from its pads, antenna to +x)."""
    ref = m.GetReference()
    if ref == "U1":
        xs = [pcbnew.ToMM(p.GetPosition().x) - OX for p in m.Pads()]
        ys = [OY + H - pcbnew.ToMM(p.GetPosition().y) for p in m.Pads()]
        cy = (min(ys) + max(ys)) / 2; x0 = min(xs) - 0.6
        return (x0, cy - 9.25, x0 + 25.75, cy + 9.25)
    m.BuildCourtyardCaches()
    lay = pcbnew.B_CrtYd if m.IsFlipped() else pcbnew.F_CrtYd
    cy_ = m.GetCourtyard(lay)
    b = cy_.BBox() if cy_.OutlineCount() else m.GetBoundingBox(False, False)
    x0, x1 = pcbnew.ToMM(b.GetX()) - OX, pcbnew.ToMM(b.GetRight()) - OX
    y1, y0 = OY + H - pcbnew.ToMM(b.GetY()), OY + H - pcbnew.ToMM(b.GetBottom())
    return (x0, y0, x1, y1)

def put(ref, x, y, rot=0, back=True):
    m = fps[ref]
    if back and not m.IsFlipped(): m.Flip(m.GetPosition(), True)
    m.SetOrientationDegrees(rot); m.SetPosition(kp(x, y))
def centre(r): x, y, w, h = r; return x + w / 2, y + h / 2

# fixed parts (from 02-case keepouts)
cx, cy = centre(K["module_ESP32S3_WROOM1"]["rect"])
for rot in (0, 90, 180, 270):                  # antenna (side without pads) must point to +x
    put("U1", cx, cy, rot)
    px = sum(pcbnew.ToMM(p.GetPosition().x) for p in fps["U1"].Pads()) / fps["U1"].GetPadCount() - OX
    py = OY + H - sum(pcbnew.ToMM(p.GetPosition().y) for p in fps["U1"].Pads()) / fps["U1"].GetPadCount()
    if px < cx - 2 and abs(py - cy) < 2: break
FIX = {  # ref: (x, y, rot, back)
    "J1": (*centre(K["usbc_UJ20_67_midmount"]["rect"]), 270, True),
    "J3": (*centre(K["jack_SJ3552B_67"]["rect"]), 180, True),
    "J5": (*centre(K["microSD_hinge_DM3CS"]["rect"]), 0, True),
    "J4": (23.8, 33.0, 180, True),
    "LS1": (32.8, 15.4, 0, True), "M1": (10.0, 30.9, 0, True),
    "SW2": (2.2, 43.8, 90, True), "SW3": (2.2, 52.8, 90, True), "SW4": (2.2, 61.8, 90, True),
    "E1": (23.3, 18.3, 0, False), "SW1": (23.3, 18.3, 0, False),
    "U11": (42.2, 44.8, 0, False),
    "U9": (4.6, 7.6, 90, True), "J2": (12.0, 68.6, 180, True), "J6": (9.0, 57.0, 0, True),
    "SW5": (17.5, 69.5, 0, True),
    "U2": (36.4, 35.5, 90, True), "U3": (34.0, 39.5, 0, True), "U5": (30.0, 46.0, 0, True),
    "U4": (22.0, 44.5, 0, True), "U6": (29.0, 24.9, 0, True), "U7": (28.0, 19.5, 90, True),
    "U8": (36.2, 28.8, 90, True), "U12": (22.0, 24.0, 90, True), "U13": (5.5, 27.0, 90, True),
    "U10": (8.0, 39.5, 0, True),
}
for ref, (x, y, r, b) in FIX.items(): put(ref, x, y, r, b)

# ---------- greedy packer for passives / test points ----------
BLOCK = [K[k]["rect"] for k in ("antenna_zone", "speaker_1511", "LRA_VG0832012", "microSD_hinge_DM3CS")]
BLOCK += [[33.8, 20.2, 12.8, 6.2], [40.3, 29.7, 6.3, 11.94], [14.8, 35.4, 18.0, 2.0]]  # notches and FPC slot (outline)
BLOCK += [[s["centre"][0] - 2.2, s["centre"][1] - 2.2, 4.4, 4.4] for s in K["screw_bosses"]]
placed = [bbox(fps[r]) for r in list(FIX) + ["U1"] if fps[r].IsFlipped()]
def ovl(a, b, m=0.25): return not (a[2] + m <= b[0] or b[2] + m <= a[0] or a[3] + m <= b[1] or b[3] + m <= a[1])
def inside(a, m=0.4): return a[0] >= m and a[1] >= m and a[2] <= 46.6 - m and a[3] <= 72 - m
def free(a): return inside(a) and not any(ovl(a, [r[0], r[1], r[0] + r[2], r[1] + r[3]], 0.2) for r in BLOCK) \
                   and not any(ovl(a, p) for p in placed)
ICS = [r for r in FIX if r[0] in "UJ" and r not in ("J2", "J6")] + ["U1"]
POWER = {"GND", "+3V3", "SYS", "VBAT", "VBUS"}
def owner(ref):
    sig = [n for n in padnet[ref].values() if n not in POWER]
    best, score = None, -1
    for ic in ICS:
        s = sum(n in padnet[ic].values() for n in sig) * 3 + sum(n in padnet[ic].values() for n in padnet[ref].values())
        if s > score: best, score = ic, s
    return best
rest = [r for r in fps if r not in FIX and r != "U1"]
rest.sort(key=lambda r: (r.startswith("TP"), r))
log = []
for ref in rest:
    ic = owner(ref) if not ref.startswith("TP") else None
    ax, ay = (centre([*bbox(fps[ic])[:2], bbox(fps[ic])[2] - bbox(fps[ic])[0], bbox(fps[ic])[3] - bbox(fps[ic])[1]]) if ic else (12.0, 50.0))
    done = False
    for rad in [i * 0.35 for i in range(1, 120)]:
        n = max(8, int(2 * math.pi * rad / 0.5))
        for k in range(n):
            a = 2 * math.pi * k / n
            for rot in (0, 90):
                put(ref, ax + rad * math.cos(a), ay + rad * math.sin(a), rot, True)
                b = bbox(fps[ref])
                if free(b):
                    placed.append(b); done = True; break
            if done: break
        if done: break
    log.append(f"{ref} -> {ic or 'free area'} {'OK' if done else 'NOT PLACED'}")
board.Save(OUT)
open(OUT.replace(".kicad_pcb", "_place.log"), "w").write("\n".join(log) + "\n")
print(sum('NOT' in l for l in log), "not placed of", len(log))
