import pcbnew, sys, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
b = pcbnew.LoadBoard(sys.argv[1]); f, ax = plt.subplots(figsize=(7, 10.5))
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        s, e = d.GetStart(), d.GetEnd(); ax.plot([pcbnew.ToMM(s.x) - 100, pcbnew.ToMM(e.x) - 100], [172 - pcbnew.ToMM(s.y), 172 - pcbnew.ToMM(e.y)], "k-")
for m in b.GetFootprints():
    bb = m.GetBoundingBox(False, False); x0, x1 = pcbnew.ToMM(bb.GetX()) - 100, pcbnew.ToMM(bb.GetRight()) - 100
    y0, y1 = 172 - pcbnew.ToMM(bb.GetBottom()), 172 - pcbnew.ToMM(bb.GetY())
    c = "b" if m.IsFlipped() else "r"; big = m.GetReference()[0] in "UJLMSE" and not m.GetReference().startswith("L") or m.GetReference() in ("L1", "L2")
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=c, lw=0.8 if big else 0.3))
    if big: ax.text((x0 + x1) / 2, (y0 + y1) / 2, m.GetReference(), fontsize=6, ha="center", va="center", color=c)
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_TRACE_T:
        s, e = t.GetStart(), t.GetEnd(); ax.plot([pcbnew.ToMM(s.x) - 100, pcbnew.ToMM(e.x) - 100], [172 - pcbnew.ToMM(s.y), 172 - pcbnew.ToMM(e.y)], "g-" if t.GetLayer() == pcbnew.F_Cu else "m-", lw=0.4)
ax.set_aspect("equal"); ax.set_xlim(-2, 49); ax.set_ylim(-2, 74); ax.grid(lw=0.2); f.savefig(sys.argv[2], dpi=110, bbox_inches="tight")
