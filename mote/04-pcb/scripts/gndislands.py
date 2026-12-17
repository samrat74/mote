"""gndislands.py board.kicad_pcb : GND copper that is not joined to the main GND. Also used by pfroute.py."""
import sys, pcbnew, collections
CU = (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu); mm = pcbnew.ToMM


def clusters(b):
    """Filled board -> groups of touching GND items, biggest first. Item: (text, layer or None, zone polygon or None)."""
    node, par, isl, its = [], [], [], []

    def add(*d):
        node.append(d); par.append(len(par)); return len(par) - 1

    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for z in b.Zones():
        if z.GetNetname() != "GND" or z.GetIsRuleArea(): continue
        for L in z.GetLayerSet().Seq():
            ps = z.GetFilledPolysList(L)
            for k in range(ps.OutlineCount()):
                o = pcbnew.SHAPE_POLY_SET(ps.Outline(k))
                for h in range(ps.HoleCount(k)): o.AddHole(ps.Hole(k, h))
                q = o.BBox(); isl.append((L, o, q, add(f"ZONE {b.GetLayerName(L)} x{mm(q.GetLeft()):.2f}:{mm(q.GetRight()):.2f} y{mm(q.GetTop()):.2f}:{mm(q.GetBottom()):.2f} area{o.Area() / 1e12:.2f}", L, o)))
    for t in b.GetTracks():
        if t.GetNetname() == "GND": its.append((t, add(f"{t.GetClass()} {mm(t.GetStart().x):.2f},{mm(t.GetStart().y):.2f}-{mm(t.GetEnd().x):.2f},{mm(t.GetEnd().y):.2f}", None, None)))
    for p in b.GetPads():
        if p.GetNetname() == "GND": its.append((p, add(f"PAD {p.GetParentFootprint().GetReference()}.{p.GetNumber()} {mm(p.GetPosition().x):.2f},{mm(p.GetPosition().y):.2f}", None, None)))
    for it, n in its:
        for L, o, q, m in isl:
            if it.IsOnLayer(L) and it.GetBoundingBox().Intersects(q) and o.Collide(it.GetEffectiveShape(L), 0): par[f(n)] = f(m)
    for a, (it, n) in enumerate(its):
        for jt, m in its[:a]:
            if it.GetBoundingBox().Intersects(jt.GetBoundingBox()) and any(it.IsOnLayer(L) and jt.IsOnLayer(L) and it.GetEffectiveShape(L).Collide(jt.GetEffectiveShape(L), 0) for L in CU): par[f(n)] = f(m)
    c = collections.defaultdict(list)
    for i, d in enumerate(node): c[f(i)].append(d)
    return sorted(c.values(), key=len, reverse=True)


def loose(b): return [g for g in clusters(b)[1:] if any(d[0].startswith("PAD") for d in g)]  # KiCad only counts areas with a pad


if __name__ == "__main__":
    import wx; wx.DisableAsserts()
    b = pcbnew.LoadBoard(sys.argv[1]); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); g = loose(b)
    print(len(g), "loose GND areas"); print("\n".join("-- " + " | ".join(d[0] for d in x[:8]) for x in g))
