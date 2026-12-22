#!/usr/bin/env python3
"""Move coils and capacitors next to the chip pin they belong to (simulated annealing), then take out tracks that hit the new pads.
place.py put parts with only power nets anywhere: they had no signal net to follow. Chips and connectors do not move; U10 turns.
Run: decouple.py in.kicad_pcb out.kicad_pcb [seed, or a board to copy the part positions from]     Next: pfroute.py, prune.py, gates.py (G13 = the table below)"""
import sys, os, json, math, random, numpy as np
import pcbnew
mm = pcbnew.ToMM
# part.pad, chip.pin, weight, limit in mm (pad centre to pin centre; 0 = no limit, only pull). TI: coil and capacitors as close as possible.
PAIRS = [("L1.1", "U5.7", 4, 3), ("L1.2", "C11.1", 2, 0), ("C11.1", "U5.8", 3, 4), ("C11.2", "U5.1", 1, 0), ("C10.1", "U5.2", 5, 3), ("C10.2", "U5.1", 3, 0), ("R11.1", "U5.5", 1, 0),
         ("C5.1", "U3.10", 5, 3), ("C5.2", "U3.5", 1, 0), ("C6.1", "U3.1", 4, 3), ("C6.2", "U3.5", 1, 0), ("C7.1", "U3.2", 4, 3), ("C7.2", "U3.5", 1, 0),
         ("C28.1", "U10.A1", 5, 3), ("C28.2", "U10.A2", 3, 0), ("C27.1", "U10.C2", 5, 3), ("C27.2", "U10.A2", 3, 0), ("L2.2", "U10.B2", 5, 3), ("L2.1", "C28.1", 1, 0),
         ("R19.2", "U10.B1", 2, 0), ("R20.1", "U10.B1", 2, 0),
         ("C16.1", "U6.24", 4, 4), ("C17.1", "U6.21", 4, 4), ("C12.1", "U6.2", 3, 4), ("C13.1", "U6.3", 3, 4), ("C14.1", "U6.28", 3, 4), ("C15.1", "U6.17", 3, 4),
         ("C9.1", "U4.6", 3, 4), ("C8.1", "U4.11", 3, 5), ("C20.1", "U7.1", 2, 5), ("C21.1", "U8.1", 2, 5), ("C32.1", "U13.10", 2, 5),
         ("C2.1", "U1.2", 3, 6), ("C3.1", "U1.2", 4, 5), ("C22.1", "U12.11", 2, 5), ("C30.1", "U9.2", 3, 5), ("C40.1", "U14.1", 2, 5),
         ("C29.1", "U11.1", 2, 5), ("C39.1", "U14.4", 2, 5), ("C25.1", "J4.2", 2, 8), ("C24.1", "J4.3", 1, 0)]
TRUNK = [("J2.3", "R8.1", "hi"), ("U4.9", "R8.1", "sig"), ("L2.2", "U10.B2", "pw"), ("C28.2", "U10.A2", "pw")]      # routed first. All battery current goes J2 to R8 (wide); the gauge senses at R8 with a track of its own; the rest are U10 pins that other tracks shut in
REDO = {"BUCK_SW", "BUCK_VSET", "BOOST_SW", "BOOST_FB", "GAUGE_REG", "HAPTIC_REG", "BAT_N", "SPK_P_OUT", "SPK_M_OUT"}      # route from zero: short nets of moved parts, and nets that were too thin
TURN = {"U10": 180}       # degrees from its place in rev 4f/4g: the switch pin then looks at coil L2, and the feedback pin away from it
FIX = {"RT1", "R8", "R9", "R3", "R4", "R5"}         # RT1 touches the cell, R8/R9 Kelvin, R3-R5 USB


def pads(b):
    return {f"{f.GetReference()}.{p.GetNumber()}": (mm(p.GetPosition().x) - 100, mm(p.GetPosition().y) - 100) for f in b.GetFootprints() for p in f.Pads()}


def table(b):
    """[(part.pad, chip.pin, distance, limit)] for every pair that has a limit"""
    P = pads(b)
    return [(a, c, math.dist(P[a], P[c]), lim) for a, c, w, lim in PAIRS if lim]


def box(f):
    f.BuildCourtyardCaches(); c = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    r = c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
    for p in f.Pads(): r.Merge(p.GetBoundingBox())
    return [mm(v) - 100 for v in (r.GetLeft(), r.GetTop(), r.GetRight(), r.GetBottom())]


def anneal(b, rng, steps=900000):
    F = {f.GetReference(): f for f in b.GetFootprints() if f.IsFlipped()}
    tgt = {a.split(".")[0] for a, *_ in PAIRS}; mov = [r for r in F if r not in FIX and (r in tgt or r[0] in "RCF" or r.startswith("TP")) and r != "FB"]
    block = [box(f) for r, f in F.items() if r not in mov]
    K0 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../02-case/board_outline.json")))["keepouts"].values()
    fv = [k["rect"] for k in K0 if isinstance(k, dict) and k.get("side") == "B" and k.get("max_height")] + [(33.8, 40.7, 12.8, 6.2), (40.3, 25.5, 6.3, 12), (14.8, 35.4, 18, 2), (21.3, 16.3, 4, 4)]   # case keep-outs + place.py BLOCK
    fv += [(23.3 + 7 * math.cos(math.radians(a)) - 0.8, 18.3 + 7 * math.sin(math.radians(a)) - 0.8, 1.6, 1.6) for a in (90, 210, 330)]
    block += [[x, 72 - y - h, x + w, 72 - y] for x, y, w, h in fv] + [[x - 2.4, y - 2.4, x + 2.4, y + 2.4] for x in (1.7, 44.9) for y in (1.7, 70.3)]
    for z in b.Zones():
        if z.GetIsRuleArea() and z.IsOnLayer(pcbnew.B_Cu):
            r = z.GetBoundingBox(); block.append([mm(v) - 100 for v in (r.GetLeft(), r.GetTop(), r.GetRight(), r.GetBottom())])
    G = {}                                          # ref -> rotation -> (box, pads) relative to the part position
    for r in mov:
        f = F[r]; o = f.GetOrientationDegrees(); x, y = mm(f.GetPosition().x) - 100, mm(f.GetPosition().y) - 100; G[r] = {}
        for k in range(4 if r in tgt else 1):
            f.SetOrientationDegrees((o + 90 * k) % 360); q = box(f)
            G[r][(o + 90 * k) % 360] = ([q[0] - x, q[1] - y, q[2] - x, q[3] - y], {p.GetNumber(): (mm(p.GetPosition().x) - 100 - x, mm(p.GetPosition().y) - 100 - y) for p in f.Pads()})
        f.SetOrientationDegrees(o)
    pos = {r: (mm(F[r].GetPosition().x) - 100, mm(F[r].GetPosition().y) - 100, F[r].GetOrientationDegrees() % 360) for r in mov}; home = dict(pos); P = pads(b)
    near = {r: [q for q in PAIRS if q[0].split(".")[0] == r or q[1].split(".")[0] == r] for r in mov}
    def at(n):
        r, p = n.split(".")
        if r not in pos: return P[n]
        x, y, a = pos[r]; dx, dy = G[r][a][1][p]; return x + dx, y + dy
    def bx(r): x, y, a = pos[r]; q = G[r][a][0]; return q[0] + x, q[1] + y, q[2] + x, q[3] + y
    ix = {r: i for i, r in enumerate(mov)}; B = np.array([bx(r) for r in mov] + block)
    def lap(i, g):                                  # depth of overlap of box i with every other box, gap g
        w = np.minimum(np.minimum(B[i, 2], B[:, 2]) - np.maximum(B[i, 0], B[:, 0]), np.minimum(B[i, 3], B[:, 3]) - np.maximum(B[i, 1], B[:, 1])) + g
        w[i] = 0; return w[w > 0]
    def cost(r):
        a = B[ix[r]].tolist(); s = 0
        for p, q, w, lim in near[r]: d = math.dist(at(p), at(q)); s += w * d + (15 * max(0, d - lim + 0.1) if lim else 0)
        if r not in tgt and pos[r] != home[r]: s += 2 + 0.6 * math.dist(pos[r][:2], home[r][:2])     # other parts stay if they can
        s += K * (lap(ix[r], 0.2).sum() + 0.1 * lap(ix[r], 0.4).sum())
        return s + K * 5 * sum(max(0, v) for v in (0.4 - a[0], 0.4 - a[1], a[2] - 46.2, a[3] - 71.6))
    aim = {r: next((q[1] if q[0].split(".")[0] == r else q[0]) for q in near[r]) for r in tgt if near.get(r)}
    for i in range(steps):
        T = 6 * (0.003 / 6) ** (i / steps); K = 4 + 60 * i / steps; r = rng.choice(mov); old = pos[r], B[ix[r]].copy()
        o = None; c0 = cost(r); u = rng.random(); x, y, a = pos[r]
        if u < 0.1:                                 # swap two parts
            o = rng.choice(mov)
            if o == r: continue
            oo = pos[o], B[ix[o]].copy(); c0 += cost(o); pos[r] = (*oo[0][:2], a); pos[o] = (x, y, pos[o][2]); B[ix[o]] = bx(o)
        elif u < 0.3 and r not in tgt: pos[r] = home[r]
        elif u < 0.2 and r in aim: tx, ty = at(aim[r]); pos[r] = (tx + rng.gauss(0, 3), ty + rng.gauss(0, 3), rng.choice(list(G[r])))
        else: d = max(0.05, 3 * (1 - i / steps)); pos[r] = (x + rng.gauss(0, d), y + rng.gauss(0, d), rng.choice(list(G[r])) if rng.random() < 0.3 else a)
        B[ix[r]] = bx(r); c1 = cost(r) + (cost(o) if o else 0)
        if c1 > c0 and rng.random() >= math.exp((c0 - c1) / T):
            pos[r], B[ix[r]] = old
            if o: pos[o], B[ix[o]] = oo
    bad = [f"{r} {lap(ix[r], 0).max():.2f} mm" for r in mov if len(lap(ix[r], 0)) and lap(ix[r], 0).max() > 0.01]     # as KiCad: courtyards may touch
    return {r: p for r, p in pos.items() if p != home[r]}, bad


def clear(b, moved):
    """delete the REDO nets, and tracks and vias nearer than 0.12 mm to a pad of a moved part on another net (USB 0.16), and tracks that lie between a converter pin and its part; loose ends are left to prune.py"""
    P = [(p, p.GetNetname(), p.GetBoundingBox()) for p in b.GetPads() if p.GetParentFootprint().GetReference() in moved]; n = 0
    pad = {f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}": p for p in b.GetPads()}; line = []
    for a, c, *_ in [q for q in PAIRS if 0 < q[3] <= 3] + TRUNK[2:]:
        l = pcbnew.PCB_TRACK(b); l.SetStart(pad[a].GetPosition()); l.SetEnd(pad[c].GetPosition()); l.SetWidth(pcbnew.FromMM(0.3)); l.SetLayer(pcbnew.B_Cu); l.SetNet(pad[a].GetNet()); line.append(l)
    for t in list(b.GetTracks()):
        if t.GetNetname() in REDO: b.Delete(t); n += 1; continue
        g = pcbnew.FromMM(0.16 if t.GetNetname().startswith("USB_") else 0.12); via = t.Type() == pcbnew.PCB_VIA_T
        if any(t.GetNetname() != l.GetNetname() and t.IsOnLayer(pcbnew.B_Cu) and t.GetEffectiveShape(pcbnew.B_Cu).Collide(l.GetEffectiveShape(pcbnew.B_Cu), g) for l in line) and not t.GetNetname().startswith("USB_"):
            print("out:", t.GetNetname(), "between"); b.Delete(t); n += 1; continue
        q = t.GetBoundingBox(); q.Inflate(g)
        for p, net, r in P:
            if net == t.GetNetname() or not q.Intersects(r): continue
            if any(p.IsOnLayer(l) and p.GetEffectiveShape(l).Collide(t.GetEffectiveShape(l), g) for l in ((pcbnew.F_Cu, pcbnew.B_Cu) if via else (t.GetLayer(),))):
                print("out:", t.GetNetname(), b.GetLayerName(t.GetLayer())); b.Delete(t); n += 1; break
    return n


if __name__ == "__main__":
    b = pcbnew.LoadBoard(sys.argv[1]); old = table(b); how = sys.argv[3] if len(sys.argv) > 3 else "0"
    for r, a in TURN.items(): f = b.FindFootprintByReference(r); f.SetOrientationDegrees(f.GetOrientationDegrees() + a)
    if how.endswith(".kicad_pcb"):
        o = pcbnew.LoadBoard(how); bad = []; new = {f.GetReference(): (mm(f.GetPosition().x) - 100, mm(f.GetPosition().y) - 100, f.GetOrientationDegrees()) for f in o.GetFootprints()}
        new = {r: v for r, v in new.items() if (g := b.FindFootprintByReference(r)) and r[0] in "RCLFT" and (math.dist(v[:2], (mm(g.GetPosition().x) - 100, mm(g.GetPosition().y) - 100)) > 0.001 or v[2] != g.GetOrientationDegrees())}
    else: new, bad = anneal(b, random.Random(int(how)))
    for r, (x, y, a) in new.items():
        f = b.FindFootprintByReference(r); f.SetOrientationDegrees(a); f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(round(100 + x, 2)), pcbnew.FromMM(round(100 + y, 2))))
    for (p, c, d0, lim), (_, _, d, _) in zip(old, table(b)): print(f"{p:6} {c:7} {d0:5.1f} -> {d:4.1f} mm  limit {lim} {'ok' if d <= lim else 'FAR'}")
    print(len(new), "parts moved,", sum(r not in {a.split(".")[0] for a, *_ in PAIRS} for r in new), "of them only to make room;  courtyards that overlap:", bad)
    print(clear(b, {*new, *TURN}), "tracks and vias taken out"); b.Save(sys.argv[2])
    sys.exit(bool(bad))
