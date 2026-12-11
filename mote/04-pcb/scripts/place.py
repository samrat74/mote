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

# U1 = ESP32-S3-WROOM-1U (Samrat, 10 Dec 23:37). Body 18 x 19.2, u.FL at one end. The u.FL end points to
# +x (right wall); the coax goes down to the FPC antenna on the bottom wall (P2 places it).
def bbox(m):
    """front-view bbox (x0, y0, x1, y1) in mm of the courtyard (module: body from its pads, antenna to +x)."""
    ref = m.GetReference()
    m.BuildCourtyardCaches()
    lay = pcbnew.B_CrtYd if m.IsFlipped() else pcbnew.F_CrtYd
    cy_ = m.GetCourtyard(lay)
    b = cy_.BBox() if cy_.OutlineCount() else m.GetBoundingBox(False, False)
    for p in m.Pads(): b.Merge(p.GetBoundingBox())      # est footprints: some pads lie outside the courtyard
    x0, x1 = pcbnew.ToMM(b.GetX()) - OX, pcbnew.ToMM(b.GetRight()) - OX
    y1, y0 = OY + H - pcbnew.ToMM(b.GetY()), OY + H - pcbnew.ToMM(b.GetBottom())
    return (x0, y0, x1, y1)

def put(ref, x, y, rot=0, back=True):
    m = fps[ref]
    if back and not m.IsFlipped(): m.Flip(m.GetPosition(), True)
    m.SetOrientationDegrees(rot); m.SetPosition(kp(x, y))
def centre(r): x, y, w, h = r; return x + w / 2, y + h / 2

# fixed parts (from 02-case keepouts)
cx, cy = 30.7, 59.2                         # body x 21.1-40.3 (inside the old antenna cut), y 49.6-68.8
for rot in (0, 90, 180, 270):                  # u.FL end (fewer pads) must point to +x
    put("U1", cx, cy, rot)
    pads = [p for p in fps["U1"].Pads() if p.GetNumber().isdigit() and int(p.GetNumber()) <= 40]
    px = sum(pcbnew.ToMM(p.GetPosition().x) for p in pads) / len(pads) - OX
    py = OY + H - sum(pcbnew.ToMM(p.GetPosition().y) for p in pads) / len(pads)
    if px < cx - 0.3 and abs(py - cy) < 0.3: break
FIX = {  # ref: (x, y, rot, back)
    "J1": (*centre(K["usbc_UJ20_67_midmount"]["rect"]), 270, True),
    "J3": (*centre(K["jack_SJ3552B_67"]["rect"]), 180, True),
    "J5": (*centre(K["microSD_hinge_DM3CS"]["rect"]), 0, True),
    "J4": (*centre(K["oled_fpc_connector"]["rect"]), 0, True),   # rev 4: FPC opening faces the slot, pins at the bottom edge
    "LS1": (*centre(K["speaker_1511"]["rect"]), 0, True), "M1": (*centre(K["LRA_VG0832012"]["rect"]), 0, True),
    
    "E1": (23.3, 18.3, 0, False), "SW1": (23.3, 18.3, 0, False),
    "U11": (40.3, 70.0, 0, False),
    "U9": (4.6, 7.6, 90, True), "J2": (12.0, 68.6, 180, True), "J6": (9.0, 57.0, 0, True),
    "SW5": (17.5, 69.5, 0, True),
    "U2": (36.4, 35.5, 90, True), "U3": (30.5, 39.5, 0, True), "U5": (30.0, 46.0, 0, True),
    "U4": (22.0, 44.5, 0, True), "U6": (33.6, 22.2, 0, True), "U7": (28.0, 20.6, 90, True),
    "U8": (36.2, 28.8, 90, True), "U12": (16.6, 22.4, 90, True), "U13": (5.3, 30.4, 90, True),
    "U10": (9.0, 34.2, 0, True), "L2": (11.5, 29.6, 90, True),   # rev 4: out of the left routing channel (y 36-42)
}
for ref, (x, y, r, b) in FIX.items(): put(ref, x, y, r, b)
x4, y4, r4, b4 = FIX["J4"]; y4 += 35.5 - bbox(fps["J4"])[3]; put("J4", x4, y4, r4, b4); FIX["J4"] = (x4, y4, r4, b4)   # body top 0.3 mm below the FPC slot
for i, ref in enumerate(("SW2", "SW3", "SW4")):   # CR-P2-5: push plate face on board edge x=0, body into board
    yk = centre(K[f"side_key_{i+1}"]["rect"])[1]
    for rot in (0, 90, 180, 270):
        put(ref, 0.0, yk, rot, True)
        bb = bbox(fps[ref])
        if bb[2] > 2.0 and abs((bb[1] + bb[3]) / 2 - yk) < 0.3: break
    FIX[ref] = (0.0, yk, rot, True)
def hit(a, b, m=0.3): return not (a[2] + m <= b[0] or b[2] + m <= a[0] or a[3] + m <= b[1] or b[3] + m <= a[1])
for ref, (dx, dy) in {"U12": (0, -0.25), "U13": (0, 0.25)}.items():   # nudge clear of J4 (FH12) and M1 (LRA, rev 3)
    x, y, r, bk = FIX[ref]
    while any(hit(bbox(fps[ref]), bbox(fps[o])) for o in FIX if o != ref and fps[o].IsFlipped() == fps[ref].IsFlipped()):
        x += dx; y += dy; put(ref, x, y, r, bk)
    FIX[ref] = (x, y, r, bk); print("nudge", ref, round(x, 2), round(y, 2))

# ---------- greedy packer for passives / test points ----------
BLOCK = [K[k]["rect"] for k in ("uFL_plug_clearance", "speaker_1511", "LRA_VG0832012", "microSD_hinge_DM3CS")]
BLOCK += [[33.8, 40.7, 12.8, 6.2], [40.3, 27.7, 6.3, 11.94], [14.8, 35.4, 18.0, 2.0]]  # notches and FPC slot (outline)
BLOCK += [[21.3, 16.3, 4.0, 4.0]]                                     # centre-key + dome-leg vias (hand-placed)
BLOCK += [[23.3 + 7 * math.cos(math.radians(a)) - 0.8, 18.3 + 7 * math.sin(math.radians(a)) - 0.8, 1.6, 1.6] for a in (90, 210, 330)]  # electrode anchor vias
BLOCK += [[s["centre"][0] - 2.2, s["centre"][1] - 2.2, 4.4, 4.4] for s in K["screw_bosses"]]
GAP_IC, GAP_P = 0.9, 0.4     # rev 4: routing channels (Freerouting left ~50 nets open with 0.25 mm gaps)
placed = [(bbox(fps[r]), GAP_IC if r[0] in "UJ" else 0.3) for r in list(FIX) + ["U1"] if fps[r].IsFlipped()]
def ovl(a, b, m=0.25): return not (a[2] + m <= b[0] or b[2] + m <= a[0] or a[3] + m <= b[1] or b[3] + m <= a[1])
def inside(a, m=0.4): return a[0] >= m and a[1] >= m and a[2] <= 46.6 - m and a[3] <= 72 - m
def free(a): return inside(a) and not any(ovl(a, [r[0], r[1], r[0] + r[2], r[1] + r[3]], 0.2) for r in BLOCK) \
                   and not any(ovl(a, p, g) for p, g in placed)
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
                    placed.append((b, GAP_P)); done = True; break
            if done: break
        if done: break
    log.append(f"{ref} -> {ic or 'free area'} {'OK' if done else 'NOT PLACED'}")
board.Save(OUT)
open(OUT.replace(".kicad_pcb", "_place.log"), "w").write("\n".join(log) + "\n")
print(sum('NOT' in l for l in log), "not placed of", len(log))
