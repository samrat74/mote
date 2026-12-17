#!/usr/bin/env python3
"""Read KiCad footprints into a pad table and compare with a vendor drawing CSV."""
import sys, os, csv, argparse
import sexpdata


def _layer_class(layers, ptype):
    """cu = has copper; paste = paste only; np = non-plated hole."""
    if ptype == "np_thru_hole":
        return "np"
    if any(l.endswith(".Cu") for l in layers):
        return "cu"
    if any(l.endswith(".Paste") for l in layers):
        return "paste"
    return "other"


def _poly_pts(node):
    for item in node:
        if isinstance(item, list) and item and str(item[0]) == "pts":
            return [(float(p[1]), float(p[2])) for p in item[1:]
                    if isinstance(p, list) and str(p[0]) == "xy"]
    return []


def _circle_box(node):
    """bbox corners of a gr_circle primitive: radius + half the stroke width."""
    v = {str(i[0]): [float(x) for x in i[1:]] for i in node
         if isinstance(i, list) and i and str(i[0]) in ("center", "end", "width")}
    (cx, cy), (ex, ey) = v["center"], v["end"]
    r = ((ex - cx) ** 2 + (ey - cy) ** 2) ** 0.5 + v.get("width", [0.0])[0] / 2
    return [(cx - r, cy - r), (cx + r, cy + r)]


def _bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _area(pts):
    return abs(sum(pts[i][0] * pts[i - 1][1] - pts[i - 1][0] * pts[i][1]
                   for i in range(len(pts)))) / 2.0


def read_pads(path):
    """Pads, and keep-out rule areas as pseudo pads "KEEPOUT" (layer class keepout).
    A custom pad gives the bbox of its anchor + polygons + circles (pad angle 0 only)."""
    data = sexpdata.loads(open(path, encoding="utf-8").read())
    pads = []
    for node in data:
        if not (isinstance(node, list) and node):
            continue
        if str(node[0]) == "zone":
            if not any(isinstance(i, list) and i and str(i[0]) == "keepout" for i in node):
                continue
            for item in node:
                if isinstance(item, list) and item and str(item[0]) == "polygon":
                    pts = _poly_pts(item)
                    x0, y0, x1, y1 = _bbox(pts)
                    pads.append({"num": "KEEPOUT", "type": "keepout", "shape": "poly",
                                 "x": (x0 + x1) / 2, "y": (y0 + y1) / 2, "angle": 0.0,
                                 "w": x1 - x0, "h": y1 - y0, "drill": "", "cls": "keepout",
                                 "rect": abs(_area(pts) - (x1 - x0) * (y1 - y0)) < 1e-4})
            continue
        if str(node[0]) != "pad":
            continue
        p = {"num": str(node[1]), "type": str(node[2]), "shape": str(node[3]),
             "x": 0.0, "y": 0.0, "angle": 0.0, "w": 0.0, "h": 0.0, "drill": ""}
        layers, polys, offset = [], [], (0.0, 0.0)
        for item in node[4:]:
            if not (isinstance(item, list) and item):
                continue
            tag = str(item[0])
            if tag == "at":
                p["x"], p["y"] = float(item[1]), float(item[2])
                if len(item) > 3 and isinstance(item[3], (int, float)):
                    p["angle"] = float(item[3])
            elif tag == "size":
                p["w"], p["h"] = float(item[1]), float(item[2])
            elif tag == "drill":   # round: d; oval: the slot width (smaller size)
                nums = [float(v) for v in item[1:4] if isinstance(v, (int, float))]
                if nums:
                    p["drill"] = min(nums)
                off = next((v for v in item if isinstance(v, list) and v and str(v[0]) == "offset"), None)
                if off:   # copper centre, not hole centre
                    offset = float(off[1]), float(off[2])
            elif tag == "layers":
                layers = [str(l) for l in item[1:]]
            elif tag == "primitives":
                polys = [_poly_pts(g) for g in item[1:]
                         if isinstance(g, list) and g and str(g[0]) == "gr_poly"]
                polys += [_circle_box(g) for g in item[1:]
                          if isinstance(g, list) and g and str(g[0]) == "gr_circle"]
        p["x"], p["y"] = p["x"] + offset[0], p["y"] + offset[1]
        p["cls"] = _layer_class(layers, p["type"])
        if p["cls"] == "np" and p["shape"] == "custom" and polys:   # NPTH inside a copper land: hole row + cu row
            pads.append(dict(p, w=0.0, h=0.0))
            p.update(cls="cu", drill="")
        if p["shape"] == "custom" and polys:
            pts = [(p["x"] + x, p["y"] + y) for poly in polys for x, y in poly]
            ax, ay = p["w"] / 2, p["h"] / 2
            pts += [(p["x"] - ax, p["y"] - ay), (p["x"] + ax, p["y"] + ay)]
            x0, y0, x1, y1 = _bbox(pts)
            p.update(x=(x0 + x1) / 2, y=(y0 + y1) / 2, w=x1 - x0, h=y1 - y0)
        pads.append(p)
    return pads


def read_drawing(path):
    groups = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            row = {"pad": (r.get("pad") or "").strip(),
                   "cls": (r.get("layer") or "").strip()}
            for key in ("x", "y", "w", "h", "drill"):
                v = (r.get(key) or "").strip()
                row[key] = float(v) if v else None
            groups.setdefault((r.get("fp") or "").strip(), []).append(row)
    return groups


def match(kicad_pads, drawing_rows):
    used = [False] * len(kicad_pads)
    pairs = []
    for d in drawing_rows:
        best, best_d = None, None
        for i, k in enumerate(kicad_pads):
            if used[i] or k["num"] != d["pad"]:
                continue
            if d.get("cls") and k.get("cls") != d["cls"]:
                continue
            if d["x"] is not None and d["y"] is not None:
                dist = (d["x"] - k["x"]) ** 2 + (d["y"] - k["y"]) ** 2
            else:
                dist = 0.0
            if best is None or dist < best_d:
                best, best_d = i, dist
        if best is None:
            pairs.append((d, None))
        else:
            used[best] = True
            pairs.append((d, kicad_pads[best]))
    if drawing_rows:
        for i, k in enumerate(kicad_pads):
            if not used[i]:
                pairs.append((None, k))
    return pairs


def compare(pairs, tol=0.05):
    ok, rows = True, []
    for d, k in pairs:
        if k is None:
            rows.append({"num": d["pad"], "type": "", "k": None, "d": d,
                         "maxdiff": None, "result": "missing in KiCad"})
            ok = False
            continue
        if d is None:
            rows.append({"num": k["num"], "type": k["type"], "k": k, "d": None,
                         "maxdiff": None, "result": "extra in KiCad"})
            ok = False
            continue
        kw, kh = k["w"], k["h"]
        if k["angle"] in (90, 270):
            kw, kh = kh, kw

        def diff(dv, kv):
            if dv is None or kv is None or kv == "":
                return None
            return abs(dv - kv)

        diffs = [diff(d["x"], k["x"]), diff(d["y"], k["y"]),
                 diff(d["w"], kw), diff(d["h"], kh), diff(d["drill"], k["drill"])]
        bad = any(v is not None and v > tol for v in diffs)
        if k.get("type") == "keepout" and not k.get("rect", True):
            bad = True   # drawing areas are rectangles
        ok = ok and not bad
        md = max([v for v in diffs if v is not None], default=None)
        rows.append({"num": k["num"], "type": k["type"], "k": k, "d": d,
                     "maxdiff": md, "result": "FAIL" if bad else "PASS"})
    return ok, rows


def _f(v):
    return "" if v is None else f"{v:.3f}"


def _cells(row):
    k, d = row["k"], row["d"]
    kx = ([_f(k["x"]), _f(k["y"]), f"{_f(k['w'])} x {_f(k['h'])}",
           _f(k["drill"] if k["drill"] != "" else None)] if k else [""] * 4)
    dx = ([_f(d["x"]), _f(d["y"]),
           (f"{_f(d['w'])} x {_f(d['h'])}" if (d["w"] is not None or d["h"] is not None) else ""),
           _f(d["drill"])] if d else [""] * 4)
    return [row["num"], row["type"]] + kx + dx + [_f(row["maxdiff"]), row["result"]]


HEAD = ("| pad | type | KiCad x | KiCad y | KiCad w x h | KiCad drill | "
        "drawing x | drawing y | drawing w x h | drawing drill | max diff | result |")
SEP = "|" + "---|" * 12


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("pretty")
    ap.add_argument("out")
    ap.add_argument("names")
    ap.add_argument("--drawing", action="append", default=[], help="CSV; give it again for more CSVs")
    a = ap.parse_args(argv)
    groups = {}
    for csv_path in a.drawing:
        for fp, rows in read_drawing(csv_path).items():
            groups.setdefault(fp, []).extend(rows)
    names = [n for n in a.names.split(",") if n]
    lines, codes = [], []
    for name in names:
        pads = read_pads(os.path.join(a.pretty, name + ".kicad_mod"))
        draw = groups.get(name, [])
        lines += [f"## {name}", "", HEAD, SEP]
        if draw:
            ok, rows = compare(match(pads, draw))
            lines += ["| " + " | ".join(_cells(row)) + " |" for row in rows]
            n = sum(1 for r in rows if r["result"] != "PASS")
            text = f"{name}: PASS" if ok else f"{name}: FAIL ({n} pads)"
        else:
            text = f"{name}: NOT CHECKED (no drawing rows)"
        lines += ["", f"**{text}**", ""]
        codes.append(1 if "FAIL" in text else 0)
        print(text)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return 1 if any(codes) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
