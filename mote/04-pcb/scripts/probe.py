#!/usr/bin/env python3
"""Text report of one open connection: blockers, free space and via sites.
Run: probe.py board.kicad_pcb drc.txt N [--grid 0.2] [--margin 3] [--json]
N is the 1-based open index from opens.read_opens."""
import sys, os, re, json, math, heapq
import numpy as np
import pcbnew
try:
    import wx
    wx.DisableAsserts()  # KiCad 9 dialog asserts block unattended runs
except Exception:
    pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opens import read_opens
MM = pcbnew.ToMM
COPPER = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
LNAME = {l: pcbnew.LayerName(l) for l in COPPER}
NAME2L = {v: k for k, v in LNAME.items()}
NEI = [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
VIA_COST, BLOCK_COST = 20.0, 50.0
def _bbox(x0, y0, x1, y1, ox, oy, g, shape):
    NX, NY = shape; f = lambda v, o: int(math.floor((v - o) / g)); c = lambda v, o: int(math.ceil((v - o) / g)) + 1
    return max(0, f(x0, ox)), min(NX, c(x1, ox)), max(0, f(y0, oy)), min(NY, c(y1, oy))
def _ring(obj):
    return [(MM(obj.CPoint(i).x), MM(obj.CPoint(i).y)) for i in range(obj.PointCount())]
def _rings(poly):
    xs, ys = [], []
    for k in range(poly.OutlineCount()):
        for o in [poly.Outline(k)] + [poly.Hole(k, h) for h in range(poly.HoleCount(k))]:
            for i in range(o.PointCount()):
                xs.append(MM(o.CPoint(i).x)); ys.append(MM(o.CPoint(i).y))
    return xs, ys
def _pip(px, py, ring):
    """Even-odd point in polygon, vectorised over px/py."""
    inside = np.zeros(px.shape, bool); ymin, ymax = py.min(), py.max()
    for a in range(len(ring)):
        x1, y1 = ring[a]; x2, y2 = ring[(a + 1) % len(ring)]
        if max(y1, y2) < ymin or min(y1, y2) > ymax: continue
        cond = (y1 > py) != (y2 > py); xin = (x2 - x1) * (py - y1) / (y2 - y1 + 1e-30) + x1
        inside ^= cond & (px < xin)
    return inside

def _paint(mask, idarr, ident, X, Y, g, poly=None, seg=None, circ=None):
    """Rasterise one polygon, segment or circle into mask (and idarr)."""
    NX, NY = mask.shape; ox, oy = X[0, 0], Y[0, 0]
    if poly is not None:
        if poly.OutlineCount() == 0: return
        xs, ys = _rings(poly)
        if not xs: return
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    elif seg is not None:
        a, b, r = seg; x0, y0, x1, y1 = min(a[0], b[0]) - r, min(a[1], b[1]) - r, max(a[0], b[0]) + r, max(a[1], b[1]) + r
    else:
        c, r = circ; x0, y0, x1, y1 = c[0] - r, c[1] - r, c[0] + r, c[1] + r
    i0, i1, j0, j1 = _bbox(x0, y0, x1, y1, ox, oy, g, (NX, NY))
    if i1 <= i0 or j1 <= j0: return
    sx, sy = X[i0:i1, j0:j1], Y[i0:i1, j0:j1]
    if poly is not None:
        px, py = sx.ravel(), sy.ravel(); m = np.zeros(sx.shape, bool)
        for k in range(poly.OutlineCount()):
            ring = _ring(poly.Outline(k))
            if len(ring) >= 3:
                pm = _pip(px, py, ring).reshape(sx.shape); m = pm if k == 0 else (m & ~pm)
            for h in range(poly.HoleCount(k)):
                hp = _ring(poly.Hole(k, h))
                if len(hp) >= 3: m &= ~_pip(px, py, hp).reshape(sx.shape)
    elif seg is not None:
        a, b, r = seg; dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
        t = np.clip(((sx - a[0]) * dx + (sy - a[1]) * dy) / (L2 or 1e-12), 0, 1)
        m = np.hypot(sx - (a[0] + t * dx), sy - (a[1] + t * dy)) <= r
    else:
        m = np.hypot(sx - c[0], sy - c[1]) <= r
    mask[i0:i1, j0:j1] |= m
    if idarr is not None: idarr[i0:i1, j0:j1][m] = ident
def _shift(dst, src, di, dj, empty=False):
    NX, NY = src.shape; a0, b0 = max(0, di), max(0, dj); a1, b1 = NX + min(0, di), NY + min(0, dj)
    if a1 <= a0 or b1 <= b0: return
    s = src[a0 - di:a1 - di, b0 - dj:b1 - dj]; d = dst[a0:a1, b0:b1]
    if empty: m = (d == -1) & (s != -1); d[m] = s[m]
    else: d |= s
def _dilate(mask, r, g):
    """Cells within r mm of a true cell (disk, with grid quantisation)."""
    out = np.zeros_like(mask)
    if not mask.any(): return out
    rc = int(math.ceil((r + 0.5 * g) / g))
    for di in range(-rc, rc + 1):
        for dj in range(-rc, rc + 1):
            if math.hypot(di * g, dj * g) <= r + 0.5 * g + 1e-9: _shift(out, mask, di, dj)
    return out
def _label_spread(raw, item_at, r, g):
    """Spread item ids from raw copper cells out to the inflated clearance zone."""
    out = np.where(raw, item_at, -1).astype(np.int32); rc = int(math.ceil((r + 0.5 * g) / g))
    for _ in range(rc):
        prev = out.copy()
        for di, dj in NEI: _shift(out, prev, di, dj, True)
    return out

def _endpoint(board, ep):
    desc = ep["desc"]; kind, layers, ref, num, ptype = "item", set(COPPER), None, None, None
    m = re.match(r"Pad (\S+) \[[^\]]*\] of (\S+) on (\S+)", desc)
    if m:
        num, ref, layname = m.groups(); kind, layers = "pad", set()
        for f in board.GetFootprints():
            for p in (f.Pads() if f.GetReference() == ref else []):
                if p.GetNumber() != num: continue
                layers = {L for L in COPPER if p.IsOnLayer(L)}
                if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH): ptype = "through"
                else: on = [LNAME[L] for L in layers] or [layname]; ptype = "SMD " + on[0].split(".")[0]
        if not layers and layname in NAME2L: layers = {NAME2L[layname]}
    else:
        m = re.match(r"(Track|Segment|Via|Zone) .*? on (\S+)", desc)
        if m:
            what, layname = m.group(1), m.group(2).rstrip(",")
            if what == "Via": kind, layers = "via", set(COPPER)
            else: kind = "track" if what in ("Track", "Segment") else "zone"; layers = {NAME2L[layname]} if layname in NAME2L else set(COPPER)
    return {"kind": kind, "layers": [LNAME[L] for L in COPPER if L in layers], "net": ep["net"],
            "x": float(ep["x"]), "y": float(ep["y"]), "ref": ref, "pad": num, "ptype": ptype}

def probe(board, open, grid=0.2, margin=3.0):
    net = open["net"]; ds = board.GetDesignSettings()
    try: nc = ds.m_NetSettings.GetEffectiveNetClass(net)
    except Exception: nc = ds.m_NetSettings.GetDefaultNetclass()
    halfw = max(MM(nc.GetTrackWidth()), MM(ds.m_TrackMinWidth)) / 2.0
    clr = max(MM(nc.GetClearance()), MM(ds.m_MinClearance))
    via_r = max(MM(nc.GetViaDiameter()), MM(ds.m_ViasMinSize)) / 2.0
    via_drill = MM(nc.GetViaDrill()); hole_clr = MM(ds.m_HoleClearance)
    edge_clr = MM(ds.m_CopperEdgeClearance); rad = halfw + clr
    bx0, by0, bx1, by1 = open["box"]; bx0, by0, bx1, by1 = bx0 - margin, by0 - margin, bx1 + margin, by1 + margin
    g = float(grid); NX = int(math.floor((bx1 - bx0) / g)) + 1
    while NX > 100: g *= 1.02; NX = int(math.floor((bx1 - bx0) / g)) + 1
    NX = max(1, NX); NY = max(1, int(math.floor((by1 - by0) / g)) + 1)
    X = bx0 + g * np.arange(NX)[:, None] + 0 * np.arange(NY)[None, :]
    Y = by0 + g * np.arange(NY)[None, :] + 0 * np.arange(NX)[:, None]; shape = (NX, NY)
    own = np.zeros((4, NX, NY), bool); other = np.zeros((4, NX, NY), bool); zone_own = np.zeros((4, NX, NY), bool)
    keep_t = np.zeros((4, NX, NY), bool); keep_v = np.zeros((4, NX, NY), bool); item_at = np.full((4, NX, NY), -1, np.int32)
    via_any = np.zeros(shape, bool); hole_raw = np.zeros(shape, bool); items = []
    def paint(li, is_o, poly=None, seg=None, circ=None, ident=None):
        _paint((other if is_o else own)[li], item_at[li] if is_o else None, ident, X, Y, g, poly, seg, circ)
    zones = list(board.Zones()) + [z for f in board.GetFootprints() for z in f.Zones()]
    for z in zones:
        zl = [l for l in z.GetLayerSet().Seq() if l in COPPER]
        if z.GetIsRuleArea():
            for L in zl:
                li = COPPER.index(L)
                if z.GetDoNotAllowTracks(): _paint(keep_t[li], None, 0, X, Y, g, poly=z.Outline())
                if z.GetDoNotAllowVias(): _paint(keep_v[li], None, 0, X, Y, g, poly=z.Outline())
            continue
        zn = z.GetNetname(); is_o = zn != net; ident = None
        if is_o: ident = len(items); items.append({"net": zn, "kind": "zone", "locked": False, "ref": None})
        for L in zl:
            if not z.HasFilledPolysForLayer(L) or not z.GetFilledPolysList(L).OutlineCount(): continue
            li = COPPER.index(L)
            if is_o: _paint(other[li], item_at[li], ident, X, Y, g, poly=z.GetFilledPolysList(L))
            else: _paint(zone_own[li], None, 0, X, Y, g, poly=z.GetFilledPolysList(L))
    for f in board.GetFootprints():
        for p in f.Pads():
            pn = p.GetNetname(); is_o = pn != net; ident = None
            if is_o: ident = len(items); items.append({"net": pn, "kind": "pad", "locked": bool(f.IsLocked()), "ref": f.GetReference()})
            for L in COPPER:
                if not p.IsOnLayer(L): continue
                try: poly = p.GetEffectivePolygon(L)
                except Exception: continue
                paint(COPPER.index(L), is_o, poly=poly, ident=ident)
            dr = max(p.GetDrillSize().x, p.GetDrillSize().y) / 2.0
            if dr > 0: _paint(hole_raw, None, 0, X, Y, g, circ=((MM(p.GetPosition().x), MM(p.GetPosition().y)), dr))
    for t in board.GetTracks():
        tn = t.GetNetname(); is_o = tn != net; ident = None
        if is_o:
            ident = len(items); kind = "via" if t.Type() == pcbnew.PCB_VIA_T else "track"
            items.append({"net": tn, "kind": kind, "locked": bool(t.IsLocked()), "ref": None})
        if t.Type() == pcbnew.PCB_VIA_T:
            c = (MM(t.GetPosition().x), MM(t.GetPosition().y)); vw = MM(t.GetWidth(pcbnew.F_Cu)) / 2.0
            ii = int(round((c[0] - bx0) / g)); jj = int(round((c[1] - by0) / g))
            if 0 <= ii < NX and 0 <= jj < NY: via_any[ii, jj] = True
            dr = MM(t.GetDrillValue()) / 2.0
            if dr > 0: _paint(hole_raw, None, 0, X, Y, g, circ=(c, dr))
            for li in range(4): paint(li, is_o, circ=(c, vw), ident=ident)
        elif t.GetLayer() in COPPER:
            a = (MM(t.GetStart().x), MM(t.GetStart().y)); b = (MM(t.GetEnd().x), MM(t.GetEnd().y))
            paint(COPPER.index(t.GetLayer()), is_o, seg=(a, b, MM(t.GetWidth()) / 2.0), ident=ident)
    inside = np.zeros(shape, bool); ol = pcbnew.SHAPE_POLY_SET(); board.GetBoardPolygonOutlines(ol)
    _paint(inside, None, 0, X, Y, g, poly=ol)
    other_infl = np.zeros((4, NX, NY), bool); block_item = np.full((4, NX, NY), -1, np.int32)
    for li in range(4):
        other_infl[li] = _dilate(other[li], rad, g); spread = _label_spread(other[li], item_at[li], rad, g)
        block_item[li] = np.where(spread != -1, spread, block_item[li]); other_infl[li] |= spread != -1
    via_block = _dilate(other.any(axis=0), via_r + clr, g)
    hole_block = _dilate(hole_raw, hole_clr + via_drill / 2.0, g); keep_v_any = keep_v.any(axis=0)
    edge_t = _dilate(~inside, edge_clr + halfw, g); edge_v = _dilate(~inside, edge_clr + via_r, g)
    free = [inside & ~keep_t[li] & ~other_infl[li] & ~edge_t for li in range(4)]
    lax = [inside & ~keep_t[li] & ~edge_t for li in range(4)]
    viafree = inside & ~via_block & ~keep_v_any & ~hole_block & ~edge_v
    ea, eb = _endpoint(board, open["a"]), _endpoint(board, open["b"])
    aL = {NAME2L[n] for n in ea["layers"]}; bL = {NAME2L[n] for n in eb["layers"]}
    ia = min(max(int(round((ea["x"] - bx0) / g)), 0), NX - 1); ja = min(max(int(round((ea["y"] - by0) / g)), 0), NY - 1)
    ib = min(max(int(round((eb["x"] - bx0) / g)), 0), NX - 1); jb = min(max(int(round((eb["y"] - by0) / g)), 0), NY - 1)
    def grid_dist(fm, start):
        dist = np.full(shape, np.inf); dist[start] = 0.0; pq = [(0.0, start[0], start[1])]
        while pq:
            d, i, j = heapq.heappop(pq)
            if d > dist[i, j] + 1e-12: continue
            for di, dj in NEI:
                a, b = i + di, j + dj
                if 0 <= a < NX and 0 <= b < NY and fm[a, b]:
                    nd = d + g * math.hypot(di, dj)
                    if nd < dist[a, b] - 1e-12: dist[a, b] = nd; heapq.heappush(pq, (nd, a, b))
        return dist
    paths = {}
    for li, L in enumerate(COPPER):
        on = L in aL and L in bL; ok, length = False, None
        if on:
            d = grid_dist(free[li], (ia, ja))
            if np.isfinite(d[ib, jb]): ok, length = True, round(float(d[ib, jb]), 3)
        paths[LNAME[L]] = {"on_layer": on, "path": ok, "length_mm": length}
    dA = np.full((4, NX, NY), np.inf); dB = np.full((4, NX, NY), np.inf)
    for li, L in enumerate(COPPER):
        if L in aL: dA[li] = grid_dist(free[li], (ia, ja))
        if L in bL: dB[li] = grid_dist(free[li], (ib, jb))
    best, pair, pos = np.inf, None, None
    for la in range(4):
        for lb in range(4):
            if la == lb: continue
            tot = dA[la] + dB[lb]; tot[~viafree] = np.inf; k = int(np.argmin(tot))
            if np.isfinite(tot.flat[k]) and tot.flat[k] < best: best = float(tot.flat[k]); pair = (la, lb); pos = np.unravel_index(k, shape)
    two = {"found": pair is not None, "layers": None, "via": None, "length_mm": None}
    if pair is not None:
        two["layers"] = f"{LNAME[COPPER[pair[0]]]}->{LNAME[COPPER[pair[1]]]}"
        two["via"] = [round(float(bx0 + pos[0] * g), 3), round(float(by0 + pos[1] * g), 3)]; two["length_mm"] = round(best, 3)
    starts = [(li, ia, ja) for li, L in enumerate(COPPER) if L in aL]; goals = {(li, ib, jb) for li, L in enumerate(COPPER) if L in bL}
    blk = {s: 0.0 for s in starts}; came = {}; pq = [(0.0, s) for s in starts]; heapq.heapify(pq); found = None; steps = 0
    while pq:
        d, cur = heapq.heappop(pq)
        if d > blk.get(cur, np.inf) + 1e-12: continue
        if cur in goals: found = cur; break
        steps += 1
        if steps > 300000: break
        L, i, j = cur
        for di, dj in NEI:
            a, b = i + di, j + dj
            if 0 <= a < NX and 0 <= b < NY and lax[L][a, b]:
                nd = d + g * math.hypot(di, dj) + (BLOCK_COST if other_infl[L][a, b] else 0.0); nb = (L, a, b)
                if nd < blk.get(nb, np.inf) - 1e-12: blk[nb] = nd; came[nb] = cur; heapq.heappush(pq, (nd, nb))
        if inside[i, j] and not keep_v_any[i, j]:
            pen = VIA_COST + (BLOCK_COST if other_infl[:, i, j].any() else 0.0)
            for L2 in range(4):
                if L2 == L or not lax[L2][i, j]: continue
                nb = (L2, i, j)
                if d + pen < blk.get(nb, np.inf) - 1e-12: blk[nb] = d + pen; came[nb] = cur; heapq.heappush(pq, (d + pen, nb))
    groups = {}
    if found is not None:
        cell = found
        while True:
            L, i, j = cell
            ident = int(block_item[L][i, j])
            if other_infl[L][i, j] and ident >= 0:
                it = items[ident]; groups.setdefault((it["net"], LNAME[COPPER[L]], it["kind"], bool(it["locked"]), it["ref"]), set()).add(ident)
            if cell not in came: break
            cell = came[cell]
    blockers = [{"net": k[0], "layer": k[1], "kind": k[2], "locked": k[3], "ref": k[4], "count": len(v)} for k, v in groups.items()]
    blockers.sort(key=lambda x: (x["net"] or "", x["layer"], x["kind"]))
    plane = np.zeros(shape, bool)
    for li, L in enumerate(COPPER):
        if L in (pcbnew.In1_Cu, pcbnew.In2_Cu): plane |= zone_own[li]
    def sites(i0, j0):
        r = int(math.ceil(1.5 / g)); cand = []
        for di in range(-r, r + 1):
            for dj in range(-r, r + 1):
                d = math.hypot(di * g, dj * g); i, j = i0 + di, j0 + dj
                if d > 1.5 + 1e-9 or not (0 <= i < NX and 0 <= j < NY): continue
                if viafree[i, j]: cand.append((d, i, j))
        cand.sort()
        out = [{"x": round(float(bx0 + i * g), 3), "y": round(float(by0 + j * g), 3), "dist_mm": round(float(d), 3), "plane_hit": bool(plane[i, j])} for d, i, j in cand[:5]]
        if out: return out, None
        near = any(math.hypot(di * g, dj * g) <= 1.5 and 0 <= i0 + di < NX and 0 <= j0 + dj < NY for di in range(-r, r + 1) for dj in range(-r, r + 1))
        return out, ("no free site within 1.5 mm (other-net copper, board edge, hole clearance or keep-out)" if near else "no grid cell within 1.5 mm")
    sa, ra = sites(ia, ja); sb, rb = sites(ib, jb)
    maps = {}
    for li, L in enumerate(COPPER):
        arr = np.full(shape, "."); arr[other_infl[li]] = "#"; arr[zone_own[li]] = "Z"; arr[own[li]] = "="
        arr[via_any] = "o"; arr[keep_t[li] | keep_v[li]] = "K"; arr[~inside] = "X"
        if L in aL: arr[ia, ja] = "A"
        if L in bL: arr[ib, jb] = "B"
        maps[LNAME[L]] = ["".join(row) for row in arr.T]
    return {"net": net, "grid": round(g, 4), "margin": margin, "box": [round(v, 3) for v in (bx0, by0, bx1, by1)],
            "map_info": {"x0": round(float(bx0), 3), "y0": round(float(by0), 3), "grid": round(g, 4), "cols": NX, "rows": NY},
            "endpoints": {"a": ea, "b": eb}, "maps": maps, "paths": paths, "two_layer": two, "blockers": blockers,
            "via_sites": {"a": sa, "b": sb, "reason_a": ra, "reason_b": rb}}
def _jd(o):
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return float(o)
    if isinstance(o, np.bool_): return bool(o)
    raise TypeError(str(type(o)))

def print_report(r):
    print("Endpoints:")
    for side in ("a", "b"):
        e = r["endpoints"][side]
        if e["kind"] == "pad": print(f"  {side.upper()}: {e['ref']}:{e['pad']} ({e['ptype']}) net {e['net']} at ({e['x']:.3f}, {e['y']:.3f}) mm")
        else: print(f"  {side.upper()}: {e['kind']} on {'/'.join(e['layers'])} net {e['net']} at ({e['x']:.3f}, {e['y']:.3f}) mm")
    info = r["map_info"]; x0, y0, g, NX = info["x0"], info["y0"], info["grid"], info["cols"]
    for L in COPPER:
        print(f"\nMap {LNAME[L]}  (grid {g:g} mm, {NX} cols x {info['rows']} rows)"); hdr = [" "] * NX
        for i in range(0, NX, 10):
            for k, ch in enumerate(str(int(round(x0 + i * g)))[:4]):
                if i + k < NX: hdr[i + k] = ch
        print("        " + "".join(hdr))
        for j, row in enumerate(r["maps"][LNAME[L]]): print(f"{y0 + j * g:8.2f} {row}")
    print("\nPath check:")
    for L in COPPER:
        p = r["paths"][LNAME[L]]
        txt = (f"yes {p['length_mm']:.3f} mm" if p["path"] else "no") if p["on_layer"] else "no (endpoint not on layer)"
        print(f"  {LNAME[L]}: " + txt)
    t = r["two_layer"]
    print(f"  two-layer: {t['layers']} via ({t['via'][0]:.3f}, {t['via'][1]:.3f}) {t['length_mm']:.3f} mm" if t["found"] else "  two-layer: none")
    print("\nBlockers:")
    if not r["blockers"]: print("  none")
    for b in r["blockers"]:
        ref = f" ref {b['ref']}" if b.get("ref") else ""
        print(f"  net {b['net']} | {b['layer']} | {b['kind']} | count {b['count']} | locked {'yes' if b['locked'] else 'no'}{ref}")
    print("\nVia sites:")
    for side in ("a", "b"):
        print(f"  {side.upper()}:"); ss = r["via_sites"][side]
        if not ss: print(f"    none - {r['via_sites']['reason_' + side]}")
        for s in ss: print(f"    ({s['x']:.3f}, {s['y']:.3f}) {s['dist_mm']:.3f} mm" + ("  plane hit" if s["plane_hit"] else ""))

def main(argv):
    if len(argv) < 4:
        print("usage: probe.py board.kicad_pcb drc.txt N [--grid 0.2] [--margin 3] [--json]"); return 2
    board_path, drc, n = argv[1], argv[2], argv[3]; grid, margin, js = 0.2, 3.0, False
    rest = argv[4:]
    for k, a in enumerate(rest):
        if a == "--grid" and k + 1 < len(rest): grid = float(rest[k + 1])
        elif a == "--margin" and k + 1 < len(rest): margin = float(rest[k + 1])
        elif a == "--json": js = True
    opens = read_opens(drc)
    try: idx = int(n)
    except ValueError: print(f"error: open index must be a number, got {n!r}"); return 2
    if not 1 <= idx <= len(opens): print(f"error: open index {idx} out of range 1..{len(opens)}"); return 2
    rep = probe(pcbnew.LoadBoard(board_path), opens[idx - 1], grid, margin)
    if js: print(json.dumps(rep, indent=2, default=_jd))
    else: print_report(rep)
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))
