#!/usr/bin/env python3
"""Test lns.py pure functions (no pcbnew). Prints ALL TESTS PASS or exits 1."""
import os, sys, random

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lns

fails = []


def ck(cond, msg):
    if not cond:
        fails.append(msg)


def cand(name, counts):
    return {"name": name, "counts": counts}


base = {"unconnected_items": 22, "clearance": 0, "copper_edge_clearance": 40}
cur = {"unconnected_items": 22, "clearance": 0, "copper_edge_clearance": 40}
rng = random.Random(7)

good = cand("good", {"unconnected_items": 20, "clearance": 0, "copper_edge_clearance": 40})
ck(lns.pick(base, cur, [good], rng) is good, "fewer opens does not win")

clr = cand("clr", {"unconnected_items": 19, "clearance": 1, "copper_edge_clearance": 40})
ck(lns.pick(base, cur, [clr], rng) is None, "clearance +1 with fewer opens is legal")

new = cand("new", {"unconnected_items": 19, "new_type": 1, "clearance": 0,
                   "copper_edge_clearance": 40})
ck(lns.pick(base, cur, [new], rng) is None, "new DRC type is legal")
ck(lns.pick(base, cur, [clr, good], rng) is good, "illegal candidate not skipped")

eq1 = cand("eq1", {"unconnected_items": 22, "clearance": 0, "copper_edge_clearance": 40})
eq2 = cand("eq2", {"unconnected_items": 22, "clearance": 0, "copper_edge_clearance": 39})
r = lns.pick(base, cur, [eq1, eq2], rng)
ck(r is eq1 or r is eq2, "equal opens gives no plateau pick")

worse = cand("worse", {"unconnected_items": 23, "clearance": 0, "copper_edge_clearance": 40})
ck(lns.pick(base, cur, [worse], rng) is None, "only worse does not keep cur")
ck(lns.pick(base, cur, [], rng) is None, "empty list does not keep cur")

e3 = lns.env_for_seed(3, 90)
ck(e3["SEED"] == "3", "env SEED")
ck(e3["GRID"] == "0.05", "odd seed grid")
ck(e3["NECK"] == "1", "third seed NECK")
ck(e3["ISLAND"] == "1" and e3["PLATEAU"] == "1" and e3["RIPPOWER"] == "1", "env switches")
ck(e3["MAXSEC"] == "90", "env MAXSEC")
e2 = lns.env_for_seed(2, 90)
ck(e2["GRID"] == "0.1" and e2["NECK"] == "0", "even seed grid/NECK")
e5 = lns.env_for_seed(5)
ck(e5["NECK"] == "0", "odd non-third seed NECK")
ck(lns.env_for_seed(6)["NECK"] == "1" and lns.env_for_seed(6)["GRID"] == "0.1",
   "sixth seed NECK and grid")
ck(lns.env_for_seed(1)["SEED"] != lns.env_for_seed(2)["SEED"], "seeds not distinct")

if fails:
    print("\n".join(fails))
    sys.exit(1)
print("lns: pick and env tests OK")
print("ALL TESTS PASS")
