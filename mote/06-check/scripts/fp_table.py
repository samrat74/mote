#!/usr/bin/env python3
"""Read KiCad footprints into a pad table and compare with a vendor drawing CSV."""
import sys, os, csv, argparse
import sexpdata


def read_pads(path):
    data = sexpdata.loads(open(path, encoding="utf-8").read())
    pads = []
    for node in data:
        if not (isinstance(node, list) and node and str(node[0]) == "pad"):
            continue
        p = {"num": str(node[1]), "type": str(node[2]), "shape": str(node[3]),
             "x": 0.0, "y": 0.0, "angle": 0.0, "w": 0.0, "h": 0.0, "drill": ""}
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
            elif tag == "drill" and len(item) > 1 and isinstance(item[1], (int, float)):
                p["drill"] = float(item[1])
        pads.append(p)
    return pads


def read_drawing(path):
    groups = {}
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            row = {"pad": (r.get("pad") or "").strip()}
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
    ap.add_argument("--drawing")
    a = ap.parse_args(argv)
    groups = read_drawing(a.drawing) if a.drawing else {}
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
