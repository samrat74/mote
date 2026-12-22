#!/usr/bin/env python3
"""Negotiated-congestion router (PathFinder style) for the last open connections.
An open net may cross movable tracks at a price; what it crosses is ripped and queued again, and the price there rises.
GND, power, USB, pads, edges and keep-outs never move (+13V_OLED may). Exact clearances on a 0.05 mm grid.
Run with numba on sys.path (tmp_test/kipylib): pfroute.py in.kicad_pcb out.kicad_pcb [seconds] [seed]
Env RIP=ALL or RIP=NET1,NET2 routes those nets afresh. WIDE=NET1,NET2 makes their In2 tracks 0.8 mm wide first. PAIRS=1 joins the parts of decouple.py to their chip pins first. With no signal open it adds vias for loose GND areas. Check the result with drc.py."""
import sys, os, math, random, time, numpy as np, pcbnew, numba as nb
from matplotlib.path import Path
from gndislands import loose
G = 0.05; NX, NY = int(46.7 / G) + 1, int(72.1 / G) + 1; OX = OY = 100.0; EPS = 0.003
VR, VDR = 0.2, 0.1                      # via 0.4 / 0.2 mm = the .kicad_dru minimum
LAY = [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]; LI = {l: i for i, l in enumerate(LAY)}; IN1 = 3   # the few In1 tracks: fixed, they only block vias
POWER = {"VBUS", "SYS", "VBAT", "+3V3", "GND", "SPK_P", "SPK_M", "+13V_OLED", "BOOST_SW", "BUCK_SW", "AVDD_3V3", "+1V8_CODEC", "SPK_P_OUT", "SPK_M_OUT"}
FIXED = POWER - {"+13V_OLED", "SPK_P_OUT", "SPK_M_OUT"} | {"BAT_N"}
mm = pcbnew.ToMM
def clr(net): return 0.15 if net.startswith("USB_") and net != "USB_SHIELD" else 0.11 if net in POWER else 0.1
def fixed(net): return net in FIXED or (net.startswith("USB_") and net != "USB_SHIELD") or not net

@nb.njit(cache=True)
def sd(px, py, x0, y0, x1, y1):
    dx, dy = x1 - x0, y1 - y0; l2 = dx * dx + dy * dy
    t = 0.0 if l2 < 1e-12 else min(1.0, max(0.0, ((px - x0) * dx + (py - y0) * dy) / l2))
    return math.hypot(px - x0 - t * dx, py - y0 - t * dy)
@nb.njit(cache=True)
def paint(a, x0, y0, x1, y1, R, d):
    for i in range(max(0, int((min(x0, x1) - R) / G)), min(NX, int((max(x0, x1) + R) / G) + 2)):
        for j in range(max(0, int((min(y0, y1) - R) / G)), min(NY, int((max(y0, y1) + R) / G) + 2)):
            if sd(i * G, j * G, x0, y0, x1, y1) < R: a[i, j] += d
@nb.njit(cache=True)
def pdist(px, py, P):
    ins = False; m = 1e9; n = len(P)
    for k in range(n):
        x0, y0 = P[k]; x1, y1 = P[(k + 1) % n]
        if (y0 > py) != (y1 > py) and px < (x1 - x0) * (py - y0) / (y1 - y0) + x0: ins = not ins
        m = min(m, sd(px, py, x0, y0, x1, y1))
    return -m if ins else m
@nb.njit(cache=True)
def paintp(a, P, R, d):
    for i in range(max(0, int((P[:, 0].min() - R) / G)), min(NX, int((P[:, 0].max() + R) / G) + 2)):
        for j in range(max(0, int((P[:, 1].min() - R) / G)), min(NY, int((P[:, 1].max() + R) / G) + 2)):
            if pdist(i * G, j * G, P) < R: a[i, j] += d
@nb.njit(cache=True)
def push(hf, hn, n, f, v):
    i = n
    while i > 0:
        p = (i - 1) >> 1
        if hf[p] <= f: break
        hf[i] = hf[p]; hn[i] = hn[p]; i = p
    hf[i] = f; hn[i] = v; return n + 1
@nb.njit(cache=True)
def pop(hf, hn, n):
    n -= 1; f = hf[n]; v = hn[n]; i = 0
    while True:
        c = 2 * i + 1
        if c >= n: break
        if c + 1 < n and hf[c + 1] < hf[c]: c += 1
        if hf[c] >= f: break
        hf[i] = hf[c]; hn[i] = hn[c]; i = c
    hf[i] = f; hn[i] = v; return n
@nb.njit(cache=True)
def astar(HT, HV, ST, SV, H, HVi, src, goal, box, pen, viac, g, came, hf, hn):
    g[:] = 1e18; n = 0; N2 = NX * NY; st = (1, NY, -1, -NY, 1 + NY, NY - 1, 1 - NY, -NY - 1)
    def_h = lambda i, j: 0.0
    for v in src:
        L = v // N2; r = v % N2; i = r // NY; j = r % NY
        if HT[L, i, j]: continue
        dx = max(box[0] - i, i - box[1], 0); dy = max(box[2] - j, j - box[3], 0)
        g[v] = 0; came[v] = -1; n = push(hf, hn, n, max(dx, dy) + 0.414 * min(dx, dy), v)
    while n:
        f = hf[0]; v = hn[0]; n = pop(hf, hn, n); L = v // N2; r = v % N2; i = r // NY; j = r % NY
        dx = max(box[0] - i, i - box[1], 0); dy = max(box[2] - j, j - box[3], 0)
        if f > g[v] + max(dx, dy) + 0.414 * min(dx, dy) + 1e-3: continue
        if goal[L, i, j]: return v
        if n > len(hf) - 16: return -2
        for k in range(8):
            di = (0, 1, 0, -1, 1, 1, -1, -1)[k]; dj = (1, 0, -1, 0, 1, -1, 1, -1)[k]; a = i + di; b = j + dj
            if a < 0 or b < 0 or a >= NX or b >= NY or HT[L, a, b]: continue
            c = 1.0 + (0.1 if L == 1 else 0.0)
            if ST[L, a, b]: c += pen * (1 + H[L, a, b])
            c = g[v] + c * (1.0 if k < 4 else 1.414); w = L * N2 + a * NY + b
            if c < g[w] - 1e-4:
                g[w] = c; came[w] = v
                dx = max(box[0] - a, a - box[1], 0); dy = max(box[2] - b, b - box[3], 0)
                n = push(hf, hn, n, c + max(dx, dy) + 0.414 * min(dx, dy), w)
        if not HV[i, j]:
            c = g[v] + viac + (12 * pen * (1 + HVi[i, j]) if SV[i, j] else 0.0)
            for M in range(3):
                w = M * N2 + r
                if M != L and (not HT[M, i, j] or goal[M, i, j]) and c < g[w] - 1e-4:
                    g[w] = c; came[w] = v; dx = max(box[0] - i, i - box[1], 0); dy = max(box[2] - j, j - box[3], 0)
                    n = push(hf, hn, n, c + max(dx, dy) + 0.414 * min(dx, dy), w)
    return -1
@nb.njit(cache=True)
def walk(bad, i, j, a, b, diag):            # octilinear two-leg line i,j -> a,b clear?
    while (i, j) != (a, b):
        di = (a > i) - (a < i); dj = (b > j) - (b < j); m = abs(a - i) - abs(b - j)
        if not diag and m > 0: dj = 0
        if not diag and m < 0: di = 0
        i += di; j += dj
        if bad[i, j]: return False
    return True
def simplify(bad, run):
    out = [run[0]]; k = 0
    while k < len(run) - 1:
        best, how, miss = k + 1, True, 0
        for q in range(k + 2, len(run)):
            for dg in (True, False):
                if walk(bad, *run[k], *run[q], dg): best, how, miss = q, dg, 0; break
            else:
                miss += 1
                if miss > 40: break
        (i, j), (a, b) = run[k], run[best]; m = min(abs(a - i), abs(b - j)); si, sj = np.sign(a - i), np.sign(b - j)
        mid = (i + si * m, j + sj * m) if how else (a - si * m, b - sj * m)
        for p in (mid, (a, b)):
            if tuple(map(int, p)) != out[-1]: out.append(tuple(map(int, p)))
        k = best
    return out

IN, OUT = sys.argv[1:3]; TMAX = float(sys.argv[3]) if len(sys.argv) > 3 else 600; SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 0
rng = random.Random(SEED); b = pcbnew.LoadBoard(IN); T0 = time.time()
def poly(ps): return [np.array([(mm(o.CPoint(i).x) - OX, mm(o.CPoint(i).y) - OY) for i in range(o.PointCount())]) for o in (ps.Outline(k) for k in range(ps.OutlineCount()))]
# pads: (net, layer, polygon, centre, hole radius or 0, blocks other nets, part.pad)
PADS = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        c = (mm(p.GetPosition().x) - OX, mm(p.GetPosition().y) - OY); hr = mm(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2
        for L in range(3):
            if p.IsOnLayer(LAY[L]) or hr:
                ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, LAY[L], 0, pcbnew.FromMM(0.002), pcbnew.ERROR_OUTSIDE)
                for P in poly(ps): PADS.append((p.GetNetname(), L, P, c, hr, True, f"{fp.GetReference()}.{p.GetNumber()}"))
for z in b.Zones():
    if z.GetNetname().startswith("WHEEL"):
        for l in z.GetLayerSet().Seq():
            for P in poly(z.GetFilledPolysList(l)): PADS.append((z.GetNetname(), LI[l], P, None, 0, False, None))
class It:                                    # one track (L 0-2) or via (L -1)
    __slots__ = ("net", "L", "x0", "y0", "x1", "y1", "r", "src", "mov")
    def __init__(s, net, L, x0, y0, x1, y1, r, src=None, mov=True): s.net, s.L, s.x0, s.y0, s.x1, s.y1, s.r, s.src, s.mov = net, L, x0, y0, x1, y1, r, src, mov
NET = {}
for t in b.GetTracks():
    n = t.GetNetname(); s, e = (t.GetPosition(),) * 2 if t.Type() == pcbnew.PCB_VIA_T else (t.GetStart(), t.GetEnd())
    L = -1 if t.Type() == pcbnew.PCB_VIA_T else IN1 if t.GetLayer() == pcbnew.In1_Cu else LI.get(t.GetLayer())
    if L is None: continue
    w = mm(t.GetWidth(pcbnew.F_Cu) if L < 0 else t.GetWidth())
    NET.setdefault(n, []).append(It(n, L, mm(s.x) - OX, mm(s.y) - OY, mm(e.x) - OX, mm(e.y) - OY, w / 2, t, not fixed(n) and not t.IsLocked() and L != IN1))
BYNET = {}
for p in PADS: BYNET.setdefault(p[0], []).append(p)
ORIG = [i for v in NET.values() for i in v]

class Cls:                                   # blocked maps for one routed width (hw = half width on F.Cu, In2, B.Cu)
    def __init__(s, hw, c):
        s.hw, s.c = hw, c; s.HT = np.zeros((3, NX, NY), np.int16); s.HV = np.zeros((NX, NY), np.int16); s.ST = s.HT.copy(); s.SV = s.HV.copy()
        ol = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ol); ins = None
        xy = np.c_[np.repeat(np.arange(NX) * G, NY), np.tile(np.arange(NY) * G, NX)]
        rings = []
        for k in range(ol.OutlineCount()):
            for o in [ol.Outline(k)] + [ol.Hole(k, h) for h in range(ol.HoleCount(k))]:
                P = np.array([(mm(o.CPoint(i).x) - OX, mm(o.CPoint(i).y) - OY) for i in range(o.PointCount())]); m = Path(P).contains_points(xy).reshape(NX, NY)
                ins = m if ins is None else ins & ~m; rings.append(P)
        s.HT += ~ins; s.HV += ~ins
        for P in rings:
            for p, q in zip(P, np.roll(P, -1, 0)):
                for L in range(3): paint(s.HT[L], *p, *q, 0.3 + hw[L] + EPS, 1)
                paint(s.HV, *p, *q, 0.3 + VR + EPS, 1)
        X, Y = np.arange(NX)[:, None] * G, np.arange(NY)[None] * G
        s.HT[0] += np.hypot(X - 23.3, Y - 53.7) < 18.35                # wheel: vias only on F.Cu
        mic = np.hypot(X - 4.6, Y - 64.4) < 2.3; s.HT[0] += mic; s.HV += mic
        for z in list(b.Zones()) + [z for f in b.GetFootprints() for z in f.Zones()]:
            if not z.GetIsRuleArea(): continue
            for l in z.GetLayerSet().Seq():
                for P in poly(z.Outline()):
                    if l in LI and z.GetDoNotAllowTracks(): paintp(s.HT[LI[l]], P, hw[LI[l]] + EPS, 1)
                    if z.GetDoNotAllowVias(): paintp(s.HV, P, VR + EPS, 1)
    def item(s, t, d):
        c = max(s.c, clr(t.net)) + EPS; T, V = (s.ST, s.SV) if t.mov else (s.HT, s.HV); a = (t.x0, t.y0, t.x1, t.y1)
        for L in (range(3) if t.L < 0 else (t.L,) if t.L < 3 else ()): paint(T[L], *a, t.r + c + s.hw[L], d)
        paint(V, *a, max(t.r + c + VR, 2 * VDR + 0.25 + EPS) if t.L < 0 else t.r + c + VR, d)
    def pad(s, p, d):
        if not p[5]: return
        c = max(s.c, clr(p[0])) + EPS; paintp(s.HT[p[1]], p[2], c + s.hw[p[1]], d); paintp(s.HV, p[2], c + VR, d)
        if p[4] and p[1] == 0:
            for L in range(3): paint(s.HT[L], *p[3], *p[3], p[4] + 0.2 + s.hw[L] + EPS, d)
            paint(s.HV, *p[3], *p[3], p[4] + max(0.2 + VR, 0.25 + VDR) + EPS, d)
def mk(hw, c):
    k = Cls(hw, c)
    for p in PADS: k.pad(p, 1)
    for v in NET.values():
        for t in v: k.item(t, 1)
    return k
WIDE = [n for n in os.environ.get("WIDE", "").split(",") if n]; HI = (0.2, 0.4, 0.2)     # 0.4 mm outside, 0.8 mm on In2
CL = {"sig": mk((0.05,) * 3, 0.1), "pw": mk((0.15,) * 3, 0.11), **({"hi": mk(HI, 0.11)} if WIDE else {}), **({"neck": mk((0.1,) * 3, 0.11)} if os.environ.get("PAIRS") else {})}
def allcl(t, d):
    for k in CL.values(): k.item(t, d)
def touch(a, c):
    if a.L >= 0 and c.L >= 0 and a.L != c.L: return False
    f = lambda p, t: sd(*p, t.x0, t.y0, t.x1, t.y1) <= a.r + c.r - 0.02     # overlap, as KiCad counts it
    return f((a.x0, a.y0), c) or f((a.x1, a.y1), c) or f((c.x0, c.y0), a) or f((c.x1, c.y1), a)
def crosses(t, P):                          # a track that only runs over a pad joins it too, as in KiCad
    if t.L < 0 or max(t.x0, t.x1) < P[:, 0].min() or min(t.x0, t.x1) > P[:, 0].max() or max(t.y0, t.y1) < P[:, 1].min() or min(t.y0, t.y1) > P[:, 1].max(): return False
    n = int(math.hypot(t.x1 - t.x0, t.y1 - t.y0) / G) + 1; return any(pdist(t.x0 + (t.x1 - t.x0) * k / n, t.y0 + (t.y1 - t.y0) * k / n, P) <= t.r - 0.01 for k in range(1, n))
def tpad(t, p):
    if t.L >= 0 and t.L != p[1]: return False
    return pdist(t.x0, t.y0, p[2]) <= t.r - 0.01 or pdist(t.x1, t.y1, p[2]) <= t.r - 0.01 or (p[3] is not None and sd(*p[3], t.x0, t.y0, t.x1, t.y1) <= t.r) or crosses(t, p[2])
def islands(net):
    """groups of pad / track indexes that touch; pads first"""
    P, T = BYNET.get(net, []), NET.get(net, []); n = len(P); par = list(range(n + len(T)))
    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for i in range(n):
        for j in range(i):
            if P[i][3] == P[j][3] and P[i][4] and P[i][3]: par[find(i)] = find(j)
            elif P[i][1] == P[j][1] and (P[i][3] is None) != (P[j][3] is None) and (min(pdist(*q, P[j][2]) for q in P[i][2]) if P[i][3] else min(pdist(*q, P[i][2]) for q in P[j][2])) < 0.55: par[find(i)] = find(j)
    for k, t in enumerate(T):
        for i, p in enumerate(P):
            if tpad(t, p): par[find(n + k)] = find(i)
        for m in range(k):
            if touch(t, T[m]): par[find(n + k)] = find(n + m)
    out = {}
    for i in range(len(par)): out.setdefault(find(i), []).append(i)
    return list(out.values())
def npad(net): n = len(BYNET.get(net, [])); return sum(any(i < n for i in g) for g in islands(net))
def prune(net):
    """drop copper of a ripped net that no longer leads between two things"""
    P = BYNET.get(net, []); n = len(P); T = NET[net]
    dead = {i - n for g in islands(net) if not any(i < n for i in g) for i in g}
    for k in dead:
        if T[k].mov or net != "GND": allcl(T[k], -1)
    T[:] = [t for k, t in enumerate(T) if k not in dead or (not t.mov and net == "GND")]; base = npad(net); go = True
    while go:
        go = False
        for t in list(T):
            if not t.mov: continue
            oth = [o for o in T if o is not t]
            if t.L < 0:
                ls = {o.L for o in oth if touch(t, o)} | {p[1] for p in P if tpad(t, p)}; loose = len(ls) < 2
            else:
                def held(x, y): return any((o.L < 0 or o.L == t.L) and sd(x, y, o.x0, o.y0, o.x1, o.y1) <= o.r + t.r - 0.02 for o in oth) or any(p[1] == t.L and pdist(x, y, p[2]) <= t.r - 0.01 for p in P)
                loose = not (held(t.x0, t.y0) and held(t.x1, t.y1))
            if loose:
                k = T.index(t); T.remove(t)
                if npad(net) > base: T.insert(k, t)
                else: allcl(t, -1); go = True
HIST = np.zeros((3, NX, NY), np.float32); HISTV = np.zeros((NX, NY), np.float32)
N3 = 3 * NX * NY; g_ = np.empty(N3); came = np.empty(N3, np.int64); hf = np.empty(12_000_000); hn = np.empty(12_000_000, np.int64)
PEN, VIAC = rng.choice((5, 6, 8)), rng.choice((12, 20, 35))
def cells(net, grp):
    P, T = BYNET.get(net, []), NET.get(net, []); n = len(P); a = np.zeros((3, NX, NY), np.int8)
    for i in grp:
        if i < n: paintp(a[P[i][1]], P[i][2], -0.02 if P[i][5] else -0.25, 1)
        else:
            t = T[i - n]
            for L in (range(3) if t.L < 0 else (t.L,) if t.L < 3 else ()): paint(a[L], t.x0, t.y0, t.x1, t.y1, max(t.r - 0.01, 0.036), 1)
    return a > 0
def ripup(net, c0, hw, pts, vp):
    """take out movable copper of other nets too near to a track (points pts and half width hw per layer) or vias vp; returns those nets"""
    hit = set()
    for o, U in NET.items():
        if o == net: continue
        c = max(c0, clr(o)) + EPS; bad = []
        for t in U:
            if not t.mov: continue
            for q, R in [(pts[L], t.r + c + hw[L]) for L in (range(3) if t.L < 0 else (t.L,))] + [(vp, max(t.r + c + VR, 2 * VDR + 0.25 + EPS if t.L < 0 else 0))]:
                if not len(q): continue
                d = np.array([t.x1 - t.x0, t.y1 - t.y0]); f = np.clip(((q - (t.x0, t.y0)) @ d) / max(d @ d, 1e-12), 0, 1)[:, None]
                if (np.hypot(*(q - (t.x0, t.y0) - f * d).T) < R + 1e-6).any(): bad.append(t); break
        if bad:
            for t in bad: allcl(t, -1); U.remove(t)
            prune(o); hit.add(o)
    return hit
def widen(nets):
    """In2 tracks of nets to 0.8 mm: the parts with room get wide, a neck up to 0.9 mm stays, a longer one goes and route() finds a new way; returns nets with work to do"""
    K = mk((0, HI[1] + 0.036, 0), 0.11); hit = set(nets); none = np.empty((0, 2))     # 0.036: farthest a sample can be from its grid point
    for net in nets:
        T = NET[net]
        for p in BYNET[net]: K.pad(p, -1)
        for t in T: K.item(t, -1)
        for t in [t for t in T if t.L == 1 and t.r < HI[1] - 1e-6]:
            ln = math.hypot(t.x1 - t.x0, t.y1 - t.y0); m = max(1, math.ceil(ln / G)); q = np.linspace((t.x0, t.y0), (t.x1, t.y1), m + 1)
            ok = K.HT[1][tuple(np.rint(q / G).astype(int).T)] <= 0; bad = np.flatnonzero(~(ok[1:] & ok[:-1])); i, j = (bad[0], bad[-1] + 1) if len(bad) else (m, m)
            allcl(t, -1); T.remove(t)
            for a, e, r in ((0, i, HI[1]), (i, j, t.r), (j, m, HI[1])):
                if a == e: continue
                if r == t.r and (e - a) * ln / m > 0.9: print(f"{net} new way for {OX + q[a][0]:.2f},{OY + q[a][1]:.2f} - {OX + q[e][0]:.2f},{OY + q[e][1]:.2f}", flush=True); continue
                T.append(It(net, 1, *q[a].tolist(), *q[e].tolist(), r, None, False)); allcl(T[-1], 1)
                if r == HI[1]: hit |= ripup(net, K.c, HI, [none, q[a:e + 1], none], none)
        for p in BYNET[net]: K.pad(p, 1)
        for t in T: K.item(t, 1)
    return hit
def route(net, pair=None, cl=None):
    """join the islands of net, or only the two ends of pair (part.pad, part.pad or via) with a track of its own; returns nets that lost copper"""
    K = CL[cl or ("hi" if net in WIDE else "pw" if net in POWER else "sig")]; hit = set(); T = NET.setdefault(net, []); P = BYNET[net]; n = len(P)
    while True:
        gr = [[i for i in range(n) if P[i][6] == k] if isinstance(k, str) else [n + T.index(k)] for k in pair] if pair else [q for q in islands(net) if any(i < n for i in q)]
        if len(gr) < 2: return hit, True
        gr.sort(key=lambda q: (any(i < n and not P[i][5] for i in q), len(q), rng.random())); A = cells(net, gr[0]); B = cells(net, [i for q in gr[1:] for i in q])
        for p in P: K.pad(p, -1)
        for t in T: K.item(t, -1)
        own = [(t.x0, t.y0, t.r) for t in T if t.L < 0]
        for x, y, r in own: paint(K.HV, x, y, x, y, 2 * VDR + 0.25 + EPS, 1)
        idx = np.argwhere(B); box = np.array([idx[:, 1].min(), idx[:, 1].max(), idx[:, 2].min(), idx[:, 2].max()]) if len(idx) else None
        v = astar(K.HT, K.HV, K.ST, K.SV, HIST, HISTV, np.flatnonzero(A), B, box, PEN, VIAC, g_, came, hf, hn) if box is not None and A.any() else -1
        new = []
        if v >= 0:
            path = []
            while v >= 0: path.append((int(v // (NX * NY)), int(v % (NX * NY) // NY), int(v % NY))); v = came[v]
            runs = [[path[0]]]
            for p in path[1:]: runs[-1].append(p) if p[0] == runs[-1][-1][0] else runs.append([p])
            vias = [(r[0][1], r[0][2]) for r in runs[1:]]
            for L, i, j in path:
                if K.ST[L, i, j]: paint(HIST[L], i * G, j * G, i * G, j * G, 0.08, 0.3)
            for i, j in vias:
                if K.SV[i, j]: paint(HISTV, i * G, j * G, i * G, j * G, 0.2, 1)
            pts = [np.array([(i * G, j * G) for L, i, j in path if L == M]).reshape(-1, 2) for M in range(3)]; vp = np.array(vias, float).reshape(-1, 2) * G
            hit |= ripup(net, K.c, K.hw, pts, vp)
            for r in runs:
                bad = (K.HT[r[0][0]] + K.ST[r[0][0]]) > 0; s = simplify(bad, [(i, j) for _, i, j in r])
                new += [It(net, r[0][0], p[0] * G, p[1] * G, q[0] * G, q[1] * G, K.hw[r[0][0]]) for p, q in zip(s, s[1:])]
            new += [It(net, -1, i * G, j * G, i * G, j * G, VR) for i, j in vias]
        for x, y, r in own: paint(K.HV, x, y, x, y, 2 * VDR + 0.25 + EPS, -1)
        for p in P: K.pad(p, 1)
        for t in T: K.item(t, 1)
        if not new: return hit, False
        for t in new:
            T.append(t)
            for k in CL.values(): k.item(t, 1)
        if pair:
            for t in new: allcl(t, -1); t.mov = False; allcl(t, 1)
            return hit, True
        prune(net)
def pairs(lo, hi, what="pg"):
    """decouple.py parts with a limit of lo to hi mm: a direct track from each one to its chip pin (p), and a GND via with a short track to its GND pad (g); returns nets with work to do"""
    from decouple import PAIRS, TRUNK
    where = {p[6]: p for p in PADS if p[6]}; hit = set()
    for a, c, _, lim in [(*t, 0) for t in TRUNK if lo == 1] + PAIRS:
        net = where[a][0]
        if (a, c, _) not in TRUNK and (not lo <= lim <= hi or (a, c) in [t[:2] for t in TRUNK]): continue
        assert net == where[c][0], (a, c)
        for cl in () if what == "g" else [_] if (a, c, _) in TRUNK else (["hi"] if net in WIDE else []) + (["pw", "neck"] if net in POWER else ["sig"]):
            h, ok = route(net, (a, c), cl); hit |= h
            if ok: break
        g = next((p for k, p in where.items() if k.split(".")[0] == a.split(".")[0] and p[0] == "GND"), None)
        if (a, c, _) in TRUNK: g = where["R8.2"] if _ == "hi" else None
        if what != "g": print("pair", a, c, net, cl if ok else "NO PATH", flush=True)
        if what == "p": continue
        for k in range(3 if g and g[6] == "R8.2" else 1 if g else 0):
            x, y = g[3]; h = next((h for r in (1, 1.6) if (h := stitch(np.array([(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]))) is not None), None); hit |= h or set(); via = NET["GND"][-1]; ok = False
            for cl in ("pw", "neck") if h is not None else ():
                h, ok = route("GND", (g[6], via), cl); hit |= h
                if ok: break
            if not ok: print("GND of", g[6], "NO PATH", flush=True)
    return hit
def save(net_):
    """write the board: old items that are gone out, new items in; tracks are as wide as their net wants where there is room (signals: only new tracks, 0.15 mm)"""
    want = lambda net: HI if net in WIDE or net == "BAT_N" else (0.15,) * 3 if net in POWER else (0.075,) * 3
    c_ = lambda net: 0.11 if net in POWER else 0.1; ks = {h: Cls(*h) for h in {(want(n), c_(n)) for n in net_}}
    for k in ks.values():
        for p in PADS: k.pad(p, 1)
        for v in net_.values():
            for t in v: k.item(t, 1)
    end = {}
    for net, U in net_.items():
        thin = [t for t in U if t.L >= 0 and t.L < 3 and t.r < want(net)[t.L] - 0.001 and (not t.src or want(net)[0] > 0.1)]
        end[net] = U
        if not thin: continue
        h = want(net); K = ks[h, c_(net)]
        for k in ks.values():
            for p in BYNET[net]: k.pad(p, -1)
            for t in U: k.item(t, -1)
        out = []
        for t in thin:
            m = max(2, round(max(abs(t.x1 - t.x0), abs(t.y1 - t.y0)) / G) + 1); X, Y = np.linspace(t.x0, t.x1, m), np.linspace(t.y0, t.y1, m); I, J = np.rint(X / G).astype(int), np.rint(Y / G).astype(int)
            free = (K.HT[t.L, I, J] + K.ST[t.L, I, J] == 0) & (np.abs(X / G - I) < 0.1) & (np.abs(Y / G - J) < 0.1); cut = [0, *(np.flatnonzero(np.diff(free)) + 1).tolist(), m]
            run = [(q, r - 1) for q, r in zip(cut, cut[1:]) if free[q] and (free.all() or h[0] > 0.1 and r - q > 2)]; at = 0      # power tracks: only the part next to a pad stays thin
            for q, r in run + [(m - 1, m - 1)]:
                for u, v, w in ((at, q, t.r), (q, r, h[t.L])) if run else ():
                    if v > u: out.append(It(net, t.L, *(float(z) for z in (X[u], Y[u], X[v], Y[v])), w))
                at = r
            if not run: out.append(t)
        end[net] = U = [t for t in U if t not in thin] + out
        for k in ks.values():
            for p in BYNET[net]: k.pad(p, 1)
            for t in U: k.item(t, 1)
    c = pcbnew.LoadBoard(IN); keep = {t.src.m_Uuid.AsString() for v in end.values() for t in v if t.src}; gone = {t.src.m_Uuid.AsString() for t in ORIG} - keep
    for t in list(c.GetTracks()):
        if t.m_Uuid.AsString() in gone: c.Delete(t)
    V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(round(OX + x, 4)), pcbnew.FromMM(round(OY + y, 4)))
    for net, U in end.items():
        for t in U:
            if t.src: continue
            o = pcbnew.PCB_VIA(c) if t.L < 0 else pcbnew.PCB_TRACK(c)
            if t.L < 0: o.SetPosition(V(t.x0, t.y0)); o.SetDrill(pcbnew.FromMM(2 * VDR))
            else: o.SetStart(V(t.x0, t.y0)); o.SetEnd(V(t.x1, t.y1)); o.SetLayer(LAY[t.L])
            o.SetWidth(pcbnew.FromMM(2 * t.r)); o.SetNet(c.FindNet(net)); c.Add(o)
    pcbnew.ZONE_FILLER(c).Fill(c.Zones()); c.Save(OUT)
def stitch(P):
    """GND via inside loose GND area P where it disturbs the fewest tracks; returns nets that lost copper, None if no place"""
    K = CL["pw"]; T = NET["GND"]; own = BYNET["GND"]; a = np.zeros((NX, NY), np.int16); inpad = a.copy(); paintp(a, P, -0.05, 1)
    for p in own:
        K.pad(p, -1); paintp(inpad, p[2], VR, 1)
        if p[4]: paint(K.HV, *p[3], *p[3], p[4] + 0.25 + VDR + EPS, 1)
    for t in T: K.item(t, -1)
    for t in T:
        if t.L < 0: paint(K.HV, t.x0, t.y0, t.x0, t.y0, 2 * VDR + 0.25 + EPS, 1)
    cost = np.where((a > 0) & (K.HV <= 0), K.SV + HISTV + 2 * (inpad > 0) + np.random.default_rng(rng.randrange(1 << 30)).random((NX, NY)) / 2, np.inf)
    for p in own:
        K.pad(p, 1)
        if p[4]: paint(K.HV, *p[3], *p[3], p[4] + 0.25 + VDR + EPS, -1)
    for t in T:
        if t.L < 0: paint(K.HV, t.x0, t.y0, t.x0, t.y0, 2 * VDR + 0.25 + EPS, -1)
        K.item(t, 1)
    i, j = np.unravel_index(int(cost.argmin()), cost.shape)
    if not np.isfinite(cost[i, j]): return None
    x, y, hit = int(i) * G, int(j) * G, set()
    for o, U in NET.items():
        c = max(K.c, clr(o)) + EPS; bad = [t for t in U if t.mov and sd(x, y, t.x0, t.y0, t.x1, t.y1) < max(t.r + c + VR, 2 * VDR + 0.25 + EPS if t.L < 0 else 0) + 1e-6]
        for t in bad: allcl(t, -1); U.remove(t)
        if bad: prune(o); hit.add(o)
    T.append(It("GND", -1, x, y, x, y, VR, None, False)); allcl(T[-1], 1); print(f"GND via {OX + x:.2f},{OY + y:.2f} ripped {sorted(hit)}", flush=True)
    return hit
def snapshot(): return {n: [It(t.net, t.L, t.x0, t.y0, t.x1, t.y1, t.r, t.src, t.mov) for t in v] for n, v in NET.items()}
def drain(todo, best, tmax=1e9, strict=False):
    """route the queue until it is empty or time is up; returns (fewest open, copper at that point or None)"""
    snap = None; stuck = set(); it = 0; t1 = time.time()
    while todo and time.time() - T0 < TMAX and time.time() - t1 < tmax:
        net = todo.pop(0 if rng.random() < 0.7 else rng.randrange(len(todo))); hit, ok = route(net); it += 1
        if not ok and net in WIDE and "neck" in CL: h, ok = route(net, cl="neck"); hit |= h       # a pin too narrow for 0.4 mm; save() widens the rest
        if not ok: stuck.add(net); print("no path:", net, [[BYNET[net][i][6] for i in g if i < len(BYNET[net])] for g in islands(net)], flush=True)
        if not ok and strict: sys.exit("a fixed pair track shuts a chip pin in: try another seed")
        for o in hit:
            if o not in todo and npad(o) > 1: todo.append(o)
        left = len(todo) + len(stuck)
        if left < best: best = left; snap = snapshot(); print(f"it {it} {time.time() - T0:.0f} s: {best} open {todo + list(stuck)}", flush=True)
        if it % 50 == 0: print(f"it {it} {time.time() - T0:.0f} s: queue {len(todo)}", flush=True)
    return best, snap
if __name__ == "__main__":
    is_open = lambda: [n for n in BYNET if n and n != "GND" and not (n.startswith("USB_") and n != "USB_SHIELD") and npad(n) > 1]
    if os.environ.get("PAIRS"):                 # converters first; then a rough route of all nets, so that the other parts leave the chip pins free
        for n in list(NET): prune(n)            # old copper that leads to no pad any more
        pairs(1, 3, "p"); drain(is_open(), 0, 45, True); pairs(1, 3, "g"); pairs(4, 99)
    todo = is_open(); rip = os.environ.get("RIP", ""); print("open at start:", todo, f"{time.time() - T0:.0f} s; pen {PEN} via {VIAC}", flush=True); n0 = len(todo)
    if rip:
        for n, v in NET.items():
            if rip != "ALL" and n not in rip.split(","): continue
            for t in v:
                if t.mov: allcl(t, -1)
            v[:] = [t for t in v if not t.mov]
        rest = [n for n in is_open() if n not in todo]; rng.shuffle(rest); todo += rest
    if WIDE: todo += sorted(o for o in widen(WIDE) if o not in todo and npad(o) > 1); print("to route:", todo, flush=True)
    best, snap = drain(todo, n0 + (rip != "ALL" and len(todo) > n0)) if todo else (0, snapshot())
    print("best", best, f"{time.time() - T0:.0f} s", flush=True)
    if snap: save(snap)
    while snap and best == 0 and time.time() - T0 < TMAX:
        gone = loose(pcbnew.LoadBoard(OUT)); print(len(gone), "loose GND areas", flush=True)
        if not gone: break
        todo = []
        for g in gone:
            for P in [P for d in g if d[2] for P in poly(d[2])][:1]: todo += [o for o in stitch(P) or () if o not in todo]
        todo = [o for o in todo if npad(o) > 1]
        if todo and drain(todo, 1)[0]: print("not joined again, kept the last board", flush=True); break
        save(NET)
