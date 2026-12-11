#!/usr/bin/env python3
"""Assert-based self-test for fp_table.py. Run: python test_fp_table.py"""
import sys, os, csv, tempfile, contextlib, io

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fp_table as ft

WORK = os.path.dirname(os.path.dirname(HERE))
FIXTURES = os.path.join(HERE, "fixtures")
PRETTY = os.path.join(FIXTURES, "T.pretty")
FP = os.path.join(PRETTY, "T_fp.kicad_mod")
FIELDS = ["fp", "pad", "x", "y", "w", "h", "drill", "note"]


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def test_read():
    pads = ft.read_pads(FP)
    assert len(pads) == 4, pads
    nums = sorted(p["num"] for p in pads)
    assert nums == ["", "", "1", "2"], nums
    p2 = [p for p in pads if p["num"] == "2"][0]
    assert p2["angle"] == 90.0, p2
    assert (p2["w"], p2["h"]) == (0.5, 1.0), p2
    np = [p for p in pads if p["type"] == "np_thru_hole"][0]
    assert np["drill"] == 0.5, np


def test_pass():
    draw = ft.read_drawing(os.path.join(FIXTURES, "t_drawing.csv")).get("T_fp", [])
    ok, rows = ft.compare(ft.match(ft.read_pads(FP), draw))
    assert ok, rows
    assert all(r["result"] == "PASS" for r in rows), rows


def test_fail_x():
    tmp = tempfile.mktemp(suffix=".csv")
    write_csv(tmp, [
        {"fp": "T_fp", "pad": "1", "x": "0.06", "y": "0", "w": "1", "h": "0.5", "drill": "", "note": ""},
        {"fp": "T_fp", "pad": "2", "x": "2", "y": "0", "w": "1", "h": "0.5", "drill": "", "note": ""},
        {"fp": "T_fp", "pad": "", "x": "1", "y": "1.5", "w": "0.8", "h": "0.8", "drill": "", "note": ""},
        {"fp": "T_fp", "pad": "", "x": "1", "y": "-1.5", "w": "0.5", "h": "0.5", "drill": "0.5", "note": ""},
    ])
    ok, rows = ft.compare(ft.match(ft.read_pads(FP), ft.read_drawing(tmp).get("T_fp", [])))
    os.remove(tmp)
    assert not ok, rows
    failed = [r for r in rows if r["result"] == "FAIL"]
    assert failed and failed[0]["num"] == "1", rows


def test_missing_extra():
    tmp = tempfile.mktemp(suffix=".csv")
    write_csv(tmp, [
        {"fp": "T_fp", "pad": "1", "x": "0", "y": "0", "w": "1", "h": "0.5", "drill": "", "note": ""},
        {"fp": "T_fp", "pad": "3", "x": "5", "y": "5", "w": "1", "h": "1", "drill": "", "note": ""},
    ])
    ok, rows = ft.compare(ft.match(ft.read_pads(FP), ft.read_drawing(tmp).get("T_fp", [])))
    os.remove(tmp)
    assert not ok
    texts = [r["result"] for r in rows]
    assert "missing in KiCad" in texts, rows
    assert "extra in KiCad" in texts, rows


def test_real_lib():
    pretty = os.path.join(WORK, "04-pcb", "lib", "Mote.pretty")
    out = tempfile.mktemp(suffix=".md")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = ft.main([pretty, out, "Panasonic_EVP-AKE31A,SameSky_UJ20-C-H-G-MSMT-P16-67"])
    os.remove(out)
    assert code == 0, code
    assert "NOT CHECKED" in buf.getvalue(), buf.getvalue()


for fn in [test_read, test_pass, test_fail_x, test_missing_extra, test_real_lib]:
    fn()
    print(fn.__name__, "ok")
print("ALL TESTS PASS")
