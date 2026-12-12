#!/usr/bin/env python3
"""List open connections from a KiCad DRC report.
Run: opens.py drc.txt [--json]"""
import sys, re, json

ITEM = re.compile(r"@\(\s*(-?[\d.]+)\s*mm,\s*(-?[\d.]+)\s*mm\)\s*:\s*(.*\S)")


def _item(line):
    m = ITEM.search(line)
    if not m:
        return None
    x, y, desc = float(m.group(1)), float(m.group(2)), m.group(3).strip()
    net = re.search(r"\[([^\]]+)\]", desc)
    return {"desc": desc, "x": x, "y": y, "net": net.group(1) if net else "?"}


def read_opens(path):
    """Parse [unconnected_items] entries. Returns list of dicts."""
    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    out = []
    i = 0
    while i < len(lines):
        if lines[i].startswith("[unconnected_items]"):
            items = []
            i += 1
            while i < len(lines) and not lines[i].startswith("["):
                it = _item(lines[i])
                if it:
                    items.append(it)
                i += 1
            if len(items) >= 2:
                a, b = items[0], items[1]
                dist = ((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2) ** 0.5
                box = [min(a["x"], b["x"]) - 3, min(a["y"], b["y"]) - 3,
                       max(a["x"], b["x"]) + 3, max(a["y"], b["y"]) + 3]
                out.append({"net": a["net"] if a["net"] != "?" else b["net"],
                            "a": a, "b": b, "dist_mm": dist, "box": box})
        else:
            i += 1
    return out


def main(argv):
    if len(argv) < 2:
        print("usage: opens.py drc.txt [--json]")
        return 2
    opens = read_opens(argv[1])
    if "--json" in argv[2:]:
        print(json.dumps(opens, indent=2))
        return 0
    for n, o in enumerate(opens, 1):
        print(f"{n}. {o['net']} | {o['a']['desc']} | {o['b']['desc']} | "
              f"{o['dist_mm']:.3f} mm | box {o['box']}")
    print(f"{len(opens)} opens")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
