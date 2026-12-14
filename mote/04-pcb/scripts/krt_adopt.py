#!/usr/bin/env python3
"""Adopt KiCadRoutingTools plane repairs one connected cluster at a time,
keeping a cluster only if DRC improves (Step 4b rule).
Run: krt_adopt.py base.kicad_pcb donor.kicad_pcb out.kicad_pcb log.md [--net GND] [--min-width 0.2]"""
import sys, os, re, math, argparse, collections, subprocess, tempfile
import pcbnew
import wx
wx.DisableAsserts()  # KiCad 9: a wxDateTime assert dialog in WriteDRCReport blocks unattended runs

HERE = os.path.dirname(os.path.abspath(__file__))
MM = pcbnew.FromMM
_REMOVED = []  # removed proxies: BOARD.Remove gives Python ownership, keep alive or GC breaks connectivity


def _mm(v):
    return pcbnew.ToMM(v)


def _near(p, q, tol):
    return math.hypot(p[0] - q[0], p[1] - q[1]) <= tol


def _ends(item):
    return [item["start"], item["end"]]


def _same(a, b, tol):
    if a["kind"] != b["kind"] or a["layer"] != b["layer"]:
        return False
    if abs(a["width"] - b["width"]) > tol:
        return False
    return ((_near(a["start"], b["start"], tol) and _near(a["end"], b["end"], tol)) or
            (_near(a["start"], b["end"], tol) and _near(a["end"], b["start"], tol)))


def new_items(base_items, donor_items, tol_mm=0.001):
    """Donor tracks/vias of the net not present in base (same kind, layer, ends either
    order, width). Returns the donor item dicts that have no base match."""
    base = list(base_items)
    out = []
    for d in donor_items:
        for i, b in enumerate(base):
            if _same(d, b, tol_mm):
                base.pop(i)
                break
        else:
            out.append(d)
    return out


def clusters(items, tol_mm=0.001):
    """Group items whose endpoints touch (within tol). Order by smallest x then y."""
    items = list(items)
    n = len(items)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        for j in range(i + 1, n):
            if any(_near(p, q, tol_mm) for p in _ends(items[i]) for q in _ends(items[j])):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[rj] = ri

    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(items[i])

    def item_key(it):
        pts = _ends(it)
        return (min(p[0] for p in pts), min(p[1] for p in pts),
                max(p[0] for p in pts), max(p[1] for p in pts),
                it["kind"], it["layer"], it["width"])

    out = []
    for g in groups.values():
        g.sort(key=item_key)
        out.append(g)

    def cluster_key(g):
        xs = [p[0] for it in g for p in _ends(it)]
        ys = [p[1] for it in g for p in _ends(it)]
        return (min(xs), min(ys))

    out.sort(key=cluster_key)
    return out


def board_items(board, net):
    """Tracks/vias of one net as item dicts in mm."""
    out = []
    for t in board.GetTracks():
        if t.GetNetname() != net:
            continue
        if isinstance(t, pcbnew.PCB_VIA):
            p = t.GetPosition()
            pos = (_mm(p.x), _mm(p.y))
            out.append({"kind": "via", "layer": "via", "start": pos, "end": pos,
                        "width": _mm(t.GetWidth(pcbnew.F_Cu)),
                        "drill": _mm(t.GetDrillValue())})
        else:
            s, e = t.GetStart(), t.GetEnd()
            out.append({"kind": "track", "layer": pcbnew.LayerName(t.GetLayer()),
                        "start": (_mm(s.x), _mm(s.y)), "end": (_mm(e.x), _mm(e.y)),
                        "width": _mm(t.GetWidth())})
    return out


def _find_layer(board, name):
    for i in board.GetEnabledLayers().Seq():
        if pcbnew.LayerName(i) == name:
            return i
    return None


def _add_item(board, net, item, min_width):
    if item["kind"] == "via":
        v = pcbnew.PCB_VIA(board)
        x, y = item["start"]
        v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        v.SetWidth(MM(item["width"]))
        v.SetDrill(MM(item.get("drill", 0.2)))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(net)
        board.Add(v)
        return v
    t = pcbnew.PCB_TRACK(board)
    x0, y0 = item["start"]
    x1, y1 = item["end"]
    t.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0)))
    t.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1)))
    t.SetWidth(MM(max(item["width"], min_width)))
    t.SetLayer(_find_layer(board, item["layer"]))
    t.SetNet(net)
    board.Add(t)
    return t


def _counts(text):
    return dict(collections.Counter(re.findall(r"^\[(\w+)\]", text, re.M)))


def drc_counts(board_path):
    """Run drc.py on board_path into a tmp_test scratch report; return {type: count}."""
    tmpdir = os.path.join(HERE, "..", "tmp_test")
    os.makedirs(tmpdir, exist_ok=True)
    fd, rp = tempfile.mkstemp(suffix="_drc.txt", dir=tmpdir)
    os.close(fd)
    try:
        r = subprocess.run([sys.executable, os.path.join(HERE, "drc.py"), board_path, rp],
                           capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("drc.py failed: " + (r.stderr or r.stdout or "")[-400:].strip())
        return _counts(open(rp, encoding="utf-8", errors="replace").read())
    finally:
        try:
            os.remove(rp)
        except OSError:
            pass


def _accept(before, after):
    if not (after.get("unconnected_items", 0) < before.get("unconnected_items", 0)):
        return False
    return all(v <= before.get(k, 0) for k, v in after.items())


def _changed(before, after):
    parts = []
    for k in sorted(set(before) | set(after)):
        d = after.get(k, 0) - before.get(k, 0)
        if d:
            parts.append(f"{k} {d:+d}")
    return ", ".join(parts) or "-"


def _bbox(group):
    xs = [p[0] for it in group for p in _ends(it)]
    ys = [p[1] for it in group for p in _ends(it)]
    return (f"({min(xs):.3f},{min(ys):.3f})-({max(xs):.3f},{max(ys):.3f})")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("base")
    ap.add_argument("donor")
    ap.add_argument("out")
    ap.add_argument("log")
    ap.add_argument("--net", default="GND")
    ap.add_argument("--min-width", type=float, default=0.2)
    a = ap.parse_args(argv)

    base = pcbnew.LoadBoard(a.base)
    donor = pcbnew.LoadBoard(a.donor)
    new = new_items(board_items(base, a.net), board_items(donor, a.net))
    cls = clusters(new)
    net = base.FindNet(a.net)

    tmpdir = os.path.join(HERE, "..", "tmp_test")
    os.makedirs(tmpdir, exist_ok=True)
    tmpboard = os.path.join(tmpdir, "krt_adopt_cur.kicad_pcb")
    base.Save(tmpboard)
    before = drc_counts(tmpboard)

    selected = cls
    note = ""
    if len(cls) > 12:
        keep = sorted(sorted(cls, key=len, reverse=True)[:12],
                      key=lambda g: (min(p[0] for it in g for p in _ends(it)),
                                     min(p[1] for it in g for p in _ends(it))))
        selected = keep
        note = f"processed the 12 largest of {len(cls)} clusters"

    lines = [f"# krt_adopt: {a.net} repairs from {os.path.basename(a.donor)}",
             "",
             f"- base: {a.base}",
             f"- donor: {a.donor}",
             f"- min track width: {a.min_width} mm",
             f"- new items: {len(new)} in {len(cls)} clusters" + (f"; {note}" if note else ""),
             "",
             "| # | items | bbox (mm) | unconnected | changed types | verdict |",
             "|---|---|---|---|---|---|"]

    def write_log():
        with open(a.log, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    write_log()
    for idx, cl in enumerate(selected, 1):
        added = [_add_item(base, net, it, a.min_width) for it in cl]
        base.Save(tmpboard)
        after = drc_counts(tmpboard)
        ok = _accept(before, after)
        if not ok:
            for t in added:
                base.Remove(t)
                _REMOVED.append(t)
        lines.append(f"| {idx} | {len(cl)} | {_bbox(cl)} | "
                     f"{before.get('unconnected_items', 0)}->{after.get('unconnected_items', 0)} | "
                     f"{_changed(before, after)} | {'ACCEPT' if ok else 'REJECT'} |")
        write_log()
        if ok:
            before = after

    base.Save(a.out)
    write_log()
    print(f"clusters {len(cls)}, processed {len(selected)}, "
          f"unconnected {before.get('unconnected_items', 0)} -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
