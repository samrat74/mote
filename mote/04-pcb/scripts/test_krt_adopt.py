#!/usr/bin/env python3
"""Test krt_adopt.py pure helpers. Prints ALL TESTS PASS or exits 1."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import krt_adopt as K


def track(x0, y0, x1, y1, layer="F.Cu", width=0.2):
    return {"kind": "track", "layer": layer, "start": (x0, y0), "end": (x1, y1), "width": width}


def via(x, y, width=0.45):
    return {"kind": "via", "layer": "via", "start": (x, y), "end": (x, y), "width": width}


def test_new_items():
    base = [track(0, 0, 1, 0), via(2, 2)]
    assert K.new_items(base, [track(0, 0, 1, 0)]) == []
    assert K.new_items(base, [track(1, 0, 0, 0)]) == []
    assert K.new_items(base, [via(2, 2)]) == []
    assert K.new_items(base, [track(0, 0.0005, 1, 0)]) == []
    assert K.new_items(base, [track(0.5, 0, 1.5, 0)]) == [track(0.5, 0, 1.5, 0)]
    assert K.new_items(base, [track(0, 0, 1, 0, width=0.3)]) == [track(0, 0, 1, 0, width=0.3)]
    assert K.new_items(base, [track(0, 0, 1, 0, layer="B.Cu")]) == [track(0, 0, 1, 0, layer="B.Cu")]


def test_clusters():
    a = track(0, 0, 1, 0)
    b = track(1, 0, 2, 0)
    v = via(1, 0)
    far = track(10, 10, 11, 10)
    cs = K.clusters([far, b, a, v])
    assert len(cs) == 2, cs
    assert sorted(len(c) for c in cs) == [1, 3]
    assert {id(x) for x in cs[0]} == {id(a), id(b), id(v)}
    assert cs[1] == [far]
    assert K.clusters([far, b, a, v]) == cs


def test_cluster_order():
    low = track(5, 5, 6, 5)
    high = track(5, 9, 6, 9)
    first = track(0, 1, 1, 1)
    cs = K.clusters([high, low, first])
    assert [c[0] for c in cs] == [first, low, high]


def main():
    test_new_items()
    test_clusters()
    test_cluster_order()
    print("ALL TESTS PASS")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as e:
        print("FAIL", e)
        sys.exit(1)
