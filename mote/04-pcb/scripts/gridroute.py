#!/usr/bin/env python3
"""Finish open connections that Freerouting left: A* on a 0.1 mm grid, layers F.Cu / In2.Cu / B.Cu (In1 is the GND plane).
Obstacles = all copper of other nets inflated by clearance + half width; F.Cu is closed in the wheel; vias need room on all
three layers. Run: gridroute.py in.kicad_pcb drc.txt out.kicad_pcb"""
import sys, os, re, math, heapq, time, random, numpy as np, pcbnew
import wx; wx.DisableAsserts()  # KiCad 9: a wxDateTime assert dialog in WriteDRCReport blocks unattended runs
from matplotlib.path import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import viamerge
IN, DRC, OUT = sys.argv[1:4]
b = pcbnew.LoadBoard(IN)
FPS = list(b.GetFootprints()); PADS = [p for m in FPS for p in m.Pads()]; TR = list(b.GetTracks())   # KiCad 7 swig lists break after Remove(); keep our own
G = float(os.environ.get("GRID", "0.1")); NX, NY = int(46.7 / G) + 1, int(72.1 / G) + 1; OX, OY = 100.0, 100.0            # grid origin = board corner (KiCad mm)
CLR = 0.11 + 0.8 * G;   # +0.08: grid quantisation (cell diagonal / 2)
VIA_R = 0.225; VIA_D, VIA_DR = 0.45, 0.2
LAYERS = [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]; LI = {l: i for i, l in enumerate(LAYERS)}
POWER = {"VBUS", "SYS", "VBAT", "+3V3", "GND", "SPK_P", "SPK_M", "+13V_OLED", "BOOST_SW", "BUCK_SW", "AVDD_3V3", "+1V8_CODEC"}
WX, WY, WR = 23.3, 18.3, 17.0
gx = OX + G * np.arange(NX); gy = OY + G * np.arange(NY)     # cell centres, KiCad mm (y down)
XX, YY = np.meshgrid(gx, gy, indexing="ij")
mm = pcbnew.ToMM
# board inside (edge clearance 0.3 + margin)
ol = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ol)
inside = np.zeros((NX, NY), bool)
for k in range(ol.OutlineCount()):
    o = ol.Outline(k); pts = [(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]
    cp_ = Path(pts).contains_points(np.c_[XX.ravel(), YY.ravel()]).reshape(NX, NY)
    inside = cp_ if k == 0 else (inside & ~cp_)      # outlines after the first are cut-outs (the FPC slot)
    for h in range(ol.HoleCount(k)):
        hh = ol.Hole(k, h); hp = [(mm(hh.CPoint(i).x), mm(hh.CPoint(i).y)) for i in range(hh.PointCount())]
        inside &= ~Path(hp).contains_points(np.c_[XX.ravel(), YY.ravel()]).reshape(NX, NY)
from scipy import ndimage
def erode(mask, r): return ndimage.binary_erosion(mask, structure=disk(r)) if r > 0 else mask
def disk(r):
    n = int(math.ceil(r / G)); a = np.arange(-n, n + 1); return (a[:, None] ** 2 + a[None, :] ** 2) * G * G <= r * r + 1e-9
# per-net copper raster per layer (exact-ish: pads by polygon, tracks by capsule, vias by circle)
nets = sorted({p.GetNetname() for m in b.GetFootprints() for p in m.Pads()} | {t.GetNetname() for t in b.GetTracks()})
NI = {n: i + 1 for i, n in enumerate(nets)}
def cells_box(x0, y0, x1, y1, pad=0.0):
    i0 = max(0, int((x0 - pad - OX) / G)); i1 = min(NX, int((x1 + pad - OX) / G) + 2)
    j0 = max(0, int((y0 - pad - OY) / G)); j1 = min(NY, int((y1 + pad - OY) / G) + 2)
    return i0, i1, j0, j1
def paint_poly(L, poly, v, tgt=None):
    tgt = own if tgt is None else tgt
    for k in range(poly.OutlineCount()):
        o = poly.Outline(k); pts = [(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]
        xs, ys = zip(*pts); i0, i1, j0, j1 = cells_box(min(xs), min(ys), max(xs), max(ys))
        if i1 <= i0 or j1 <= j0: continue
        sub = Path(pts).contains_points(np.c_[XX[i0:i1, j0:j1].ravel(), YY[i0:i1, j0:j1].ravel()], radius=0.05).reshape(i1 - i0, j1 - j0)
        tgt[L, i0:i1, j0:j1][sub] = v
def paint_seg(L, a, c, r, v, tgt=None):
    tgt = own if tgt is None else tgt
    (x0, y0), (x1, y1) = a, c
    i0, i1, j0, j1 = cells_box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), r)
    X = XX[i0:i1, j0:j1]; Y = YY[i0:i1, j0:j1]; dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy or 1e-12
    t = np.clip(((X - x0) * dx + (Y - y0) * dy) / L2, 0, 1)
    d = np.hypot(X - (x0 + t * dx), Y - (y0 + t * dy)); tgt[L, i0:i1, j0:j1][d <= r] = v
own = np.zeros((3, NX, NY), np.int16)        # net index of copper in each cell (0 none, -1 no-net copper)
PADR0 = None
HARD = None
def build():
    global own, padr, PADR0
    own = np.zeros((3, NX, NY), np.int16)
    if PADR0 is not None: own[:] = PADR0
    else:
      for p in PADS:
            v = NI.get(p.GetNetname(), -1) if p.GetNetname() else -1
            for L in LAYERS:
                if p.IsOnLayer(L) or (p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)):
                    ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, L, pcbnew.FromMM(0.1) if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else 0, pcbnew.FromMM(0.005))
                    paint_poly(LI[L], ps, v)
    padr = own.copy()                          # pads only (hard obstacles in rip-up mode)
    if PADR0 is None: PADR0 = own.copy()
    for t in TR:
        v = NI[t.GetNetname()]
        if t.Type() == pcbnew.PCB_VIA_T:
            c = (mm(t.GetPosition().x), mm(t.GetPosition().y))
            for L in range(3): paint_seg(L, c, c, mm(t.GetWidth()) / 2, v)
        elif t.GetLayer() in LI:
            paint_seg(LI[t.GetLayer()], (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y)), mm(t.GetWidth()) / 2, v)
# fixed blocks: outside board; F.Cu wheel (no tracks, but vias allowed); F.Cu mic seat (nothing)
wheel = np.hypot(XX - (OX + WX), YY - (OY + 72 - WY)) < WR + 1.0 + 0.35
mic = np.hypot(XX - (OX + 4.6), YY - (OY + 72 - 7.6)) < 1.8 + 0.5
# rule areas (ANT_KEEPOUT, footprint keep-outs such as J5_NOPAT_*): no tracks / vias on their layers
keep_t = np.zeros((3, NX, NY), bool); keep_v = np.zeros((3, NX, NY), bool)
for z in list(b.Zones()) + [z for m in FPS for z in m.Zones()]:
    for l in (z.GetLayerSet().Seq() if z.GetIsRuleArea() else []):
        if l in LI and z.GetDoNotAllowTracks(): paint_poly(LI[l], z.Outline(), True, keep_t)
        if z.GetDoNotAllowVias(): paint_poly(LI.get(l, 0), z.Outline(), True, keep_v)   # a via crosses every layer
def masks(net, w, soft=False):
    clr = CLR + (0.04 if net.startswith("USB") else 0.0)
    """free-for-track[L] and free-for-via for this net and half width w"""
    v = NI[net]; ft = []; fv = np.ones((NX, NY), bool)
    usb = [] if net.startswith("USB") else [i for n, i in NI.items() if n.startswith("USB")]   # USB class 0.15 mm applies from either side
    edge_t = erode(inside, 0.3 + w + 0.8 * G); edge_v = erode(inside, 0.3 + VIA_R + 0.8 * G)
    for L in range(3):
        if soft:
            other = ((padr[L] != 0) | np.isin(own[L], HARD)) & (own[L] != v)
        else:
            other = (own[L] != 0) & (own[L] != v)
        ft.append(edge_t & ~ndimage.binary_dilation(other, structure=disk(clr + w)))
        fv &= ~ndimage.binary_dilation(other, structure=disk(clr + VIA_R))
        if usb:
            ou = other & np.isin(own[L], usb)
            ft[-1] &= ~ndimage.binary_dilation(ou, structure=disk(clr + 0.04 + w)); fv &= ~ndimage.binary_dilation(ou, structure=disk(clr + 0.04 + VIA_R))
    ft[0] &= ~wheel & ~mic; fv &= edge_v & ~mic
    for L in range(3): ft[L] &= ~ndimage.binary_dilation(keep_t[L], structure=disk(w + 0.8 * G))
    fv &= ~ndimage.binary_dilation(keep_v.any(0), structure=disk(VIA_R + 0.8 * G))
    return ft, fv
def astar(net, starts, goals, ft, fv, cm=None):
    goal = set(goals); gl = np.array([(i, j) for L, i, j in goals])
    if ISLAND and len(goal) >= 50:
        gm = np.zeros((NX, NY), bool)
        for L, i, j in goals: gm[i, j] = True
        lutedt = ndimage.distance_transform_edt(~gm)
        def h(i, j): return float(lutedt[i, j])
        hc = None
    else:
        hc = {}
        def h(i, j): return np.min(np.abs(gl[:, 0] - i) + np.abs(gl[:, 1] - j)) * 0.8 if len(gl) < 50 else 0
    openq = []; came = {}; cost = {}
    for s in starts:
        if ft[s[0]][s[1], s[2]] or True:
            cost[s] = 0; heapq.heappush(openq, (0, s))
    D = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    n = 0
    while openq:
        f, cur = heapq.heappop(openq)
        if cur in goal: break
        n += 1
        if n > int(os.environ.get("MAXN", "600000")): return None
        L, i, j = cur; c0 = cost[cur]
        for di, dj, dc in D:
            nb = (L, i + di, j + dj)
            if not (0 <= nb[1] < NX and 0 <= nb[2] < NY): continue
            if not ft[L][nb[1], nb[2]] and nb not in goal: continue
            nc = c0 + dc + (0.3 if L == 1 else 0) + (cm[L][nb[1], nb[2]] * dc if cm is not None else 0)
            if nc < cost.get(nb, 1e18):
                cost[nb] = nc; came[nb] = cur
                if hc is None: hv = h(nb[1], nb[2])
                else:
                    key = (nb[1] // 10, nb[2] // 10); hv = hc.get(key)
                    if hv is None: hv = hc[key] = h(nb[1], nb[2])
                heapq.heappush(openq, (nc + hv, nb))
        if fv[i, j]:
            for L2 in range(3):
                if L2 == L: continue
                nb = (L2, i, j); nc = c0 + 25 + (cm[L2][i, j] * 25 if cm is not None else 0)
                if (ft[L2][i, j] or nb in goal) and nc < cost.get(nb, 1e18):
                    hv = h(i, j) if hc is None else hc.get((i // 10, j // 10), 0)
                    cost[nb] = nc; came[nb] = cur; heapq.heappush(openq, (nc + hv, nb))
    else:
        return None
    path = [cur]
    while path[-1] in came: path.append(came[path[-1]])
    return path[::-1]
def item_cells(net, desc, x, y):
    """grid cells (layer, i, j) of the copper item named in a DRC line near (x, y)"""
    v = NI[net]; i0, j0 = int(round((x - OX) / G)), int(round((y - OY) / G))
    cells = []
    for L in range(3):
        if "Zone" in desc: continue
        sub = own[L, max(0, i0 - 6):i0 + 7, max(0, j0 - 6):j0 + 7]
        for (a, c) in zip(*np.nonzero(sub == v)): cells.append((L, max(0, i0 - 6) + a, max(0, j0 - 6) + c))
    return cells
def island_cells(net, seeds):
    """all cells of the copper island of net holding seeds (layers join only at vias / PTH pads)"""
    if not seeds: return []
    v = NI[net]
    labels = [ndimage.label(own[L] == v)[0] for L in range(3)]
    parent = {}
    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x]); x = parent[x]
        return x
    def union(a, c):
        ra, rc = find(a), find(c)
        if ra != rc: parent[ra] = rc
    def key(L, lab): return (L, int(lab))
    bridges = []
    for t in TR:
        if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == net:
            p = t.GetPosition(); bridges.append((int(round((mm(p.x) - OX) / G)), int(round((mm(p.y) - OY) / G))))
    for p in PADS:
        if p.GetNetname() == net and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
            p0 = p.GetPosition(); bridges.append((int(round((mm(p0.x) - OX) / G)), int(round((mm(p0.y) - OY) / G))))
    for i, j in bridges:
        if not (0 <= i < NX and 0 <= j < NY): continue
        ls = [key(L, labels[L][i, j]) for L in range(3) if labels[L][i, j]]
        for a in ls[1:]: union(ls[0], a)
    roots = set()
    for L, i, j in seeds:
        if 0 <= i < NX and 0 <= j < NY and labels[L][i, j]:
            roots.add(find(key(L, labels[L][i, j])))
    if not roots: return []
    out = []
    for L in range(3):
        lab = labels[L]; ul = np.unique(lab)
        keep = [int(l) for l in ul if l and find(key(L, l)) in roots]
        if not keep: continue
        for i, j in zip(*np.nonzero(np.isin(lab, keep))): out.append((L, int(i), int(j)))
    return out
def end_cells(net, d0, x0, y0, d1, x1, y1):
    s_ = item_cells(net, d0, float(x0), float(y0)); g_ = item_cells(net, d1, float(x1), float(y1))
    if ISLAND and s_ and g_:
        si = island_cells(net, s_); gi = island_cells(net, g_)
        if not (set(si) & set(gi)): return si, gi
    return s_, g_
import tempfile, os
def pairs_now():
    rp = tempfile.mktemp(suffix=".txt"); pcbnew.WriteDRCReport(b, rp, pcbnew.EDA_UNITS_MM, False); t = open(rp).read(); os.remove(rp)
    pr = re.findall(r"\[unconnected_items\].*\n.*\n\s+@\((\S+) mm, (\S+) mm\): (.*?\[(.+?)\].*)\n\s+@\((\S+) mm, (\S+) mm\): (.*)", t)
    pr = [q for q in pr if q[3] != "GND" and "Zone" not in q[2] and "Zone" not in q[6]]
    return sorted(pr, key=lambda q: math.hypot(float(q[0]) - float(q[4]), float(q[1]) - float(q[5])))
def P(c): return pcbnew.VECTOR2I(pcbnew.FromMM(float(OX + int(c[1]) * G)), pcbnew.FromMM(float(OY + int(c[2]) * G)))
def commit(net, p, w):
    v = NI[net]; nn = b.FindNet(net); added = []
    for a, c in zip(p, p[1:]):
        if a[0] != c[0]:
            vi = pcbnew.PCB_VIA(b); vi.SetPosition(P(a)); vi.SetWidth(pcbnew.FromMM(VIA_D)); vi.SetDrill(pcbnew.FromMM(VIA_DR)); vi.SetNet(nn); b.Add(vi); TR.append(vi); added.append(vi)
            for L in range(3): paint_seg(L, (OX + a[1] * G, OY + a[2] * G), (OX + a[1] * G, OY + a[2] * G), VIA_R, v)
    segs = []; k = 0
    while k < len(p) - 1:
        if p[k][0] != p[k + 1][0]: k += 1; continue
        a = p[k]; dirn = (p[k + 1][1] - a[1], p[k + 1][2] - a[2]); e = k + 1
        while e + 1 < len(p) and p[e + 1][0] == a[0] and (p[e + 1][1] - p[e][1], p[e + 1][2] - p[e][2]) == dirn: e += 1
        segs.append((a, p[e])); k = e
    for a, c in segs:
        tr = pcbnew.PCB_TRACK(b); tr.SetStart(P(a)); tr.SetEnd(P(c)); tr.SetLayer(LAYERS[a[0]]); tr.SetWidth(pcbnew.FromMM(2 * w)); tr.SetNet(nn); b.Add(tr); TR.append(tr); added.append(tr)
        paint_seg(a[0], (OX + a[1] * G, OY + a[2] * G), (OX + c[1] * G, OY + c[2] * G), w, v)
    return added
DEAD = []
T0 = time.time()
SEED = os.environ.get("SEED"); rng = random.Random(int(SEED)) if SEED is not None else None
RIPPOWER = os.environ.get("RIPPOWER") == "1"; ISLAND = os.environ.get("ISLAND") == "1"; PLATEAU = os.environ.get("PLATEAU") == "1"
MAXSEC = float(os.environ.get("MAXSEC", "0") or 0)
def time_up(): return MAXSEC > 0 and time.time() - T0 >= MAXSEC
if RIPPOWER: HARDN = {"GND"} | {n for n in nets if n.startswith("USB")}
else: HARDN = POWER | {"USB_DP", "USB_DN", "USB_C_DP", "USB_C_DN"}
POWERRIP = (POWER - {"GND"}) if RIPPOWER else set()
ROUNDS = int(os.environ.get("ROUNDS", "8")); log = []; ripped = {}
HARD = np.array([NI[n] for n in HARDN if n in NI], np.int16)
best = None
def merge_vias():   # same-net vias closer than hole-to-hole: keep one, move track ends
    m = viamerge.merge_close_vias(b, skip={t.m_Uuid.AsString() for t in DEAD})
    if m:
        live = {t.m_Uuid.AsString() for t in b.GetTracks()}
        TR[:] = [t for t in TR if t.m_Uuid.AsString() in live]
        for net, rm, kp in m: print(f"viamerge {net}: {rm} -> {kp}", flush=True)
def clean(path):   # drop parked (ripped) items from a saved file
    t = open(path).read().split("\n")
    t = [l for l in t if not (l.lstrip().startswith("(segment") and '(layer "Dwgs.User")' in l) and not (l.lstrip().startswith("(via") and re.search(r"\(at 20 20(\.\d+)?\)", l))]
    open(path, "w").write("\n".join(t))
def park(t):
    st = (t.GetNetCode(), t.GetLayer(), t.GetPosition() if t.Type() == pcbnew.PCB_VIA_T else None)
    t.SetNet(b.FindNet("")); TR.remove(t); DEAD.append(t)
    if t.Type() == pcbnew.PCB_VIA_T: t.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(20.0), pcbnew.FromMM(20.0 + len(DEAD) * 0.01)))
    else: t.SetLayer(pcbnew.Dwgs_User)
    return (t, st)
def unpark(rec):
    t, (nc, lay, pos) = rec
    t.SetNetCode(nc); DEAD.remove(t); TR.append(t)
    if pos is not None: t.SetPosition(pos)
    else: t.SetLayer(lay)
def width(net): return 0.1 if os.environ.get("NECKALL") == "1" else (0.4 if net in ("SYS", "VBAT", "VBUS") else 0.3 if net in POWER else (0.2 if net.startswith("USB") else 0.15)) / 2
def strict(pr):
    out = []
    pr = list(pr)
    if rng is not None: rng.shuffle(pr)
    for x0, y0, d0, net, x1, y1, d1 in pr:
        if time_up(): break
        w = width(net); s_, g_ = end_cells(net, d0, x0, y0, d1, x1, y1)
        if not s_ or not g_: continue
        ft, fv = masks(net, w); path = astar(net, s_, g_, ft, fv)
        if not path and w > 0.1 and os.environ.get("NECK") == "1":      # power neck-down 0.2 mm (dru power min)
            w = 0.1; ft, fv = masks(net, w); path = astar(net, s_, g_, ft, fv)
        if not path and os.environ.get("NECK") == "1" and net in POWER:
            w = 0.075; ft, fv = masks(net, w); path = astar(net, s_, g_, ft, fv)
            if path: log.append(f"{net}: 0.15 mm path (below dru power min)")
        if path: out += commit(net, path, w)
    return out
if os.environ.get("GNDSTUB") == "1":
    # finished board: GND pads in B/F GND fill fragments with no GND via get an A* path to the nearest GND via
    # (stitching vias reach the In1 GND plane). Pours of other nets refill round the new copper.
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); build(); vG = NI["GND"]
    gv = [t for t in TR if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
    todo = []
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != "GND" or z.GetLayer() not in (pcbnew.B_Cu, pcbnew.F_Cu): continue
        fp = z.GetFilledPolysList(z.GetLayer())
        for k in range(fp.OutlineCount()):
            o = fp.Outline(k)
            if any(o.PointInside(v.GetPosition()) for v in gv): continue
            ps = [p for p in PADS if p.GetNetname() == "GND" and p.IsOnLayer(z.GetLayer()) and o.PointInside(p.GetPosition())]
            if ps: todo.append((ps[0], LI[z.GetLayer()]))
    print("GNDSTUB: fragments to join", len(todo), flush=True); done = 0
    in1r = np.zeros((NX, NY), bool)
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != "GND" or z.GetLayer() != pcbnew.In1_Cu: continue
        fp = z.GetFilledPolysList(pcbnew.In1_Cu)
        for k in range(fp.OutlineCount()):
            o = fp.Outline(k); m_ = Path([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())]).contains_points(np.c_[XX.ravel(), YY.ravel()]).reshape(NX, NY)
            for h in range(fp.HoleCount(k)):
                hh = fp.Hole(k, h); m_ &= ~Path([(mm(hh.CPoint(i).x), mm(hh.CPoint(i).y)) for i in range(hh.PointCount())]).contains_points(np.c_[XX.ravel(), YY.ravel()]).reshape(NX, NY)
            in1r |= m_
    in1r = erode(in1r, VIA_R + 0.1)
    for p, LZ in todo:
        build(); gv = [t for t in TR if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
        goals = []
        for t in gv:
            i, j = int(round((mm(t.GetPosition().x) - OX) / G)), int(round((mm(t.GetPosition().y) - OY) / G))
            goals += [(L, i, j) for L in range(3)]
        L0 = LZ
        x, y = mm(p.GetPosition().x), mm(p.GetPosition().y); i0, j0 = int(round((x - OX) / G)), int(round((y - OY) / G))
        st = [(L, i0 + a, j0 + c) for L in ([L0] if L0 is not None else range(3)) for a in range(-2, 3) for c in range(-2, 3)
              if 0 <= i0 + a < NX and 0 <= j0 + c < NY and own[L, i0 + a, j0 + c] == vG]
        if not st: log.append(f"GNDSTUB: no start {p.GetParentFootprint().GetReference()}:{p.GetNumber()} L0={L0} v={own[:, i0, j0]} vG={vG}"); continue
        for w in (0.15, 0.125):
          ft, fv = masks("GND", w); old = set(goals)
          ii, jj = np.nonzero(fv & in1r); near = (np.abs(ii - i0) < 80) & (np.abs(jj - j0) < 80)
          g2 = goals + [(L0, int(a), int(c)) for a, c in zip(ii[near], jj[near]) if abs(a - i0) + abs(c - j0) > 8]
          path = astar("GND", st, g2, ft, fv)
          if path:
            commit("GND", path, w); done += 1; e = path[-1]
            if e not in old:
                vi = pcbnew.PCB_VIA(b); vi.SetPosition(P(e)); vi.SetWidth(pcbnew.FromMM(VIA_D)); vi.SetDrill(pcbnew.FromMM(VIA_DR)); vi.SetNet(b.FindNet("GND")); b.Add(vi); TR.append(vi)
            break
        if not path: log.append(f"GNDSTUB: no path for {p.GetParentFootprint().GetReference()}:{p.GetNumber()}")
    print("GNDSTUB: joined", done, flush=True)
    merge_vias(); b.Save(OUT); print("\n".join(log)); sys.exit(0)
if os.environ.get("REPAIR") == "1":
    rp = tempfile.mktemp(suffix=".txt"); pcbnew.WriteDRCReport(b, rp, pcbnew.EDA_UNITS_MM, False); t = open(rp).read()
    keys = set()
    for blk in re.findall(r"^\[(?:clearance|copper_edge_clearance|hole_clearance|items_not_allowed|holes_co_located|hole_to_hole)\].*?(?=^\[|\Z)", t, re.M | re.S):
        for m_ in re.finditer(r"@\((\S+) mm, (\S+) mm\): Track \[(.+?)\] on (\S+), length (\S+) mm", blk): keys.add(("T", m_.group(3), m_.group(4), round(float(m_.group(5)), 3)))
        for m_ in re.finditer(r"@\((\S+) mm, (\S+) mm\): Via \[(.+?)\]", blk): keys.add(("V", m_.group(3), round(float(m_.group(1)), 3), round(float(m_.group(2)), 3)))
    bad = []
    for tr in TR:
        if tr.IsLocked(): continue
        if tr.Type() == pcbnew.PCB_VIA_T: k = ("V", tr.GetNetname(), round(mm(tr.GetPosition().x), 3), round(mm(tr.GetPosition().y), 3))
        else: k = ("T", tr.GetNetname(), tr.GetLayerName(), round(mm(tr.GetLength()), 3))
        if k in keys: bad.append(tr)
    for tr in bad: park(tr)
    print("repair: parked", len(bad), "items named in DRC", flush=True)
for rnd in range(ROUNDS):
    if time_up(): break
    build(); pr = pairs_now(); print(f"strict round {rnd}: {len(pr)} open", flush=True)
    n0 = len(pr); strict(pr); build()
    if len(pairs_now()) >= n0: break
build(); pr = pairs_now(); print("after strict:", len(pr), flush=True)
TRIES = int(os.environ.get("TRIES", "30")); tries = 0
while pr and tries < TRIES and not time_up():
    improved = False
    tgt = list(pr)
    if rng is not None: rng.shuffle(tgt)
    for x0, y0, d0, net, x1, y1, d1 in tgt:
        if time_up(): break
        tries += 1
        if tries > TRIES: break
        w = width(net); s_, g_ = end_cells(net, d0, x0, y0, d1, x1, y1)
        if not s_ or not g_: continue
        fts, fvs = masks(net, w, soft=True); v = NI[net]; cm = []
        if rng is not None or RIPPOWER:
            fac = np.ones(len(nets) + 2, np.float32)
            fac[0] = 0.0
            for nname, nid in NI.items():
                if nid == v: fac[nid] = 0.0; continue
                f = rng.uniform(0.5, 2.0) if rng is not None else 1.0
                if RIPPOWER and nname in POWERRIP: f *= 3.0
                fac[nid] = f
            for L in range(3):
                trk = (own[L] != 0) & (own[L] != v) & (padr[L] == 0) & ~np.isin(own[L], HARD)
                idx = np.where(own[L] == -1, len(nets) + 1, np.where(own[L] > 0, own[L], 0))
                wmap = np.where(trk, fac[idx], 0).astype(np.float32)
                cm.append(ndimage.grey_dilation(wmap, footprint=disk(CLR + w)) * 30)
        else:
            for L in range(3):
                trk = (own[L] != 0) & (own[L] != v) & (padr[L] == 0) & ~np.isin(own[L], HARD)
                cm.append(ndimage.binary_dilation(trk, structure=disk(CLR + w)).astype(np.float32) * 30)
        path = astar(net, s_, g_, fts, fvs, cm)
        if not path: log.append(f"{net}: no soft path"); continue
        pm = np.zeros((3, NX, NY), bool)
        for L, i, j in path: pm[L, i, j] = True
        for L in range(3): pm[L] = ndimage.binary_dilation(pm[L], structure=disk(CLR + w + 0.2))
        pmv = pm[0] | pm[1] | pm[2]; cut = []
        for t in TR:
            if t.IsLocked() or t.GetNetname() == net or t.GetNetname() in HARDN: continue
            if t.Type() == pcbnew.PCB_VIA_T:
                c = t.GetPosition(); ii, jj = int((mm(c.x) - OX) / G), int((mm(c.y) - OY) / G)
                if 0 <= ii < NX and 0 <= jj < NY and pmv[ii, jj]: cut.append(t)
            elif t.GetLayer() in LI:
                L = LI[t.GetLayer()]; a_, c_ = t.GetStart(), t.GetEnd()
                for f in np.linspace(0, 1, max(2, int(mm(t.GetLength()) / (G / 2)) + 1)):
                    ii = int((mm(a_.x) + f * (mm(c_.x) - mm(a_.x)) - OX) / G); jj = int((mm(a_.y) + f * (mm(c_.y) - mm(a_.y)) - OY) / G)
                    if 0 <= ii < NX and 0 <= jj < NY and pm[L, ii, jj]: cut.append(t); break
        n0 = len(pr); vict = sorted({t.GetNetname() for t in cut})
        recs = [park(t) for t in cut]; build()
        ft, fv = masks(net, w); p2 = astar(net, s_, g_, ft, fv)
        added = commit(net, p2, w) if p2 else []
        build(); added += strict(pairs_now()); build(); pr2 = pairs_now()
        if len(pr2) < n0 or (PLATEAU and len(pr2) == n0):
            strict_gain = len(pr2) < n0
            log.append(f"{net}: rip-up of {vict} accepted ({n0} -> {len(pr2)})"); print(log[-1], flush=True); pr = pr2; improved = True
            merge_vias()
            if strict_gain: b.Save(OUT + ".best"); clean(OUT + ".best")
            break
        for t in added: park(t)
        for r_ in recs: unpark(r_)
        build(); log.append(f"{net}: rip-up of {vict} rejected ({n0} -> {len(pr2)})"); print(log[-1], flush=True)
    if not improved and not PLATEAU: break
build(); pr = pairs_now()
for t in DEAD: b.Remove(t)
merge_vias(); b.Save(OUT); print("left open (no GND):", len(pr)); print("\n".join(log[-60:]))
