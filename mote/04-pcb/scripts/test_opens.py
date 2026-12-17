#!/usr/bin/env python3
"""Test opens.py against the step-4 DRC report. Prints ALL TESTS PASS or exits 1."""
import os, sys, json, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DRC = os.path.join(HERE, "fixtures", "drc-9-open.txt")  # frozen: the live board has 0 opens
CLI = os.path.join(HERE, "opens.py")
sys.path.insert(0, HERE)
import opens


def main():
    fails = []

    def ck(cond, msg):
        if not cond:
            fails.append(msg)

    ops = opens.read_opens(DRC)
    n = open(DRC, encoding="utf-8", errors="replace").read().count("[unconnected_items]")
    ck(n > 0 and len(ops) == n, f"read {len(ops)} opens, expected {n}")
    for i, o in enumerate(ops, 1):
        ck(o.get("net") not in (None, ""), f"open {i}: empty net")
        ck(isinstance(o.get("dist_mm"), float) and o["dist_mm"] >= 0,
           f"open {i}: bad dist_mm")
        for k in ("a", "b"):
            it = o.get(k, {})
            ck("desc" in it and "x" in it and "y" in it, f"open {i}: bad {k}")
            box = o.get("box", [0, 0, 0, 0])
            ck(box[0] <= it.get("x", -1e9) <= box[2] and box[1] <= it.get("y", -1e9) <= box[3],
               f"open {i}: box does not contain {k}")

    p = subprocess.run([sys.executable, CLI, DRC, "--json"], capture_output=True, text=True)
    ck(p.returncode == 0, f"CLI --json exited {p.returncode}: {p.stderr}")
    if p.returncode == 0:
        try:
            data = json.loads(p.stdout)
        except Exception as e:
            data = None
            fails.append(f"CLI --json is not JSON: {e}")
        ck(isinstance(data, list) and len(data) == n, f"CLI --json did not return {n} opens")

    p = subprocess.run([sys.executable, CLI, DRC], capture_output=True, text=True)
    ck(p.returncode == 0, f"CLI exited {p.returncode}: {p.stderr}")
    ck(f"{n} opens" in p.stdout, f"CLI did not print '{n} opens'")

    if fails:
        print("\n".join(fails))
        return 1
    print(f"opens: {len(ops)} parsed, CLI OK")
    print("ALL TESTS PASS")
    return 0


sys.exit(main())
