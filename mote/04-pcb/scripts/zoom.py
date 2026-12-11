import pcbnew, sys, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
b = pcbnew.LoadBoard(sys.argv[1]); x0, x1, y0, y1 = map(float, sys.argv[3:7]); hl = sys.argv[7].split(",") if len(sys.argv) > 7 else []
f, ax = plt.subplots(figsize=(12, 12 * (y1 - y0) / (x1 - x0)))
col = {pcbnew.F_Cu: "red", pcbnew.In2_Cu: "orange", pcbnew.B_Cu: "blue", pcbnew.In1_Cu: "green"}
X = lambda v: pcbnew.ToMM(v) - 100; Y = lambda v: 172 - pcbnew.ToMM(v)
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        ax.plot([X(d.GetStart().x), X(d.GetEnd().x)], [Y(d.GetStart().y), Y(d.GetEnd().y)], "k-", lw=2)
for m in b.GetFootprints():
    for p in m.Pads():
        bb = p.GetBoundingBox(); c = "cyan" if p.GetNetname() in hl else ("#88f" if p.IsOnLayer(pcbnew.B_Cu) else "#f88")
        ax.add_patch(plt.Rectangle((X(bb.GetX()), Y(bb.GetBottom())), pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()), color=c, alpha=0.6))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        ax.add_patch(plt.Circle((X(t.GetPosition().x), Y(t.GetPosition().y)), pcbnew.ToMM(t.GetWidth()) / 2, color="k"))
    else:
        ax.plot([X(t.GetStart().x), X(t.GetEnd().x)], [Y(t.GetStart().y), Y(t.GetEnd().y)], color=col.get(t.GetLayer(), "gray"), lw=pcbnew.ToMM(t.GetWidth()) * 72 * 12 / (x1 - x0) / 1.0 * 0.9, alpha=0.8, solid_capstyle="round")
ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.grid(lw=0.2); f.savefig(sys.argv[2], dpi=80, bbox_inches="tight")
