"""Import a Freerouting SES (wires + vias) into a KiCad 7 board. pcbnew.ImportSpecctraSES crashes without the GUI."""
import pcbnew, sys, sexpdata
def S(x): return x.value() if isinstance(x, sexpdata.Symbol) else str(x)
b = pcbnew.LoadBoard(sys.argv[1]); ses = sexpdata.loads(open(sys.argv[2]).read())
LAY = {"F.Cu": pcbnew.F_Cu, "In1.Cu": pcbnew.In1_Cu, "In2.Cu": pcbnew.In2_Cu, "B.Cu": pcbnew.B_Cu}
def find(node, key):
    for n in node:
        if isinstance(n, list) and n and S(n[0]) == key: yield n
routes = next(find(ses, "routes")); res = 10.0
for r in find(routes, "resolution"): res = float(r[2])
def P(x, y): return pcbnew.VECTOR2I(int(round(float(x) / res * 1000)), int(round(-float(y) / res * 1000)))
tr = list(b.GetTracks()); locked = [t for t in tr if t.IsLocked()]
for t in tr:
    if not t.IsLocked(): b.Remove(t)
nw = nv = 0
for net in find(next(find(routes, "network_out")), "net"):
    nn = b.FindNet(S(net[1]))
    for w in find(net, "wire"):
        for p in find(w, "path"):
            lay, wd, pts = LAY[S(p[1])], float(p[2]), p[3:]
            xy = [P(pts[i], pts[i + 1]) for i in range(0, len(pts) - 1, 2)]
            for a, c in zip(xy, xy[1:]):
                t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(c); t.SetLayer(lay); t.SetWidth(int(wd / res * 1000)); t.SetNet(nn); b.Add(t); nw += 1
    for v in find(net, "via"):
        pos = P(v[2], v[3])
        if any(t.Type() == pcbnew.PCB_VIA_T and t.IsLocked() and t.GetPosition() == pos for t in locked): continue   # hand vias stay
        import re as _re
        dd = _re.search(r"_(\d+):(\d+)_um", S(v[1]))           # padstack name gives diameter:drill
        via = pcbnew.PCB_VIA(b); via.SetPosition(pos); via.SetWidth(pcbnew.FromMM(int(dd.group(1)) / 1000)); via.SetDrill(pcbnew.FromMM(int(dd.group(2)) / 1000))
        via.SetNet(nn); b.Add(via); nv += 1
b.Save(sys.argv[3]); print("tracks", nw, "vias", nv)
