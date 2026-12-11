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


NEW = os.path.join(PRETTY, "T_new.kicad_mod")
F2 = FIELDS[:-1] + ["layer", "note"]


def _cmp_new(rows):
    tmp = tempfile.mktemp(suffix=".csv")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=F2)
        w.writeheader()
        w.writerows(rows)
    out = ft.compare(ft.match(ft.read_pads(NEW), ft.read_drawing(tmp).get("T_new", [])))
    os.remove(tmp)
    return out


GOOD = [
    {"fp": "T_new", "pad": "", "x": "1.5", "y": "1", "w": "2", "h": "1", "drill": "", "layer": "cu", "note": ""},
    {"fp": "T_new", "pad": "", "x": "1", "y": "1", "w": "3", "h": "2", "drill": "", "layer": "paste", "note": ""},
    {"fp": "T_new", "pad": "KEEPOUT", "x": "2", "y": "3.5", "w": "4", "h": "1", "drill": "", "layer": "keepout", "note": ""},
]


def test_custom_paste_keepout_pass():
    pads = ft.read_pads(NEW)
    cls = sorted(p["cls"] for p in pads)
    assert cls == ["cu", "keepout", "paste"], cls
    ok, rows = _cmp_new(GOOD)
    assert ok, rows


def test_keepout_moved_fails():
    bad = [dict(r) for r in GOOD]
    bad[2]["y"] = "3.6"
    ok, rows = _cmp_new(bad)
    assert not ok and [r["result"] for r in rows if r["num"] == "KEEPOUT"] == ["FAIL"], rows


def test_keepout_missing_fails():
    ok, rows = _cmp_new(GOOD + [{"fp": "T_new", "pad": "KEEPOUT", "x": "9", "y": "9", "w": "1", "h": "1",
                                 "drill": "", "layer": "keepout", "note": ""}])
    assert not ok and "missing in KiCad" in [r["result"] for r in rows], rows


def test_custom_bbox_fails():
    bad = [dict(r) for r in GOOD]
    bad[0]["w"] = "1.9"
    ok, rows = _cmp_new(bad)
    assert not ok, rows


def test_layer_class_no_cross_match():
    bad = [dict(r) for r in GOOD]
    bad[1]["layer"] = "cu"          # paste aperture must not stand in for a copper land
    ok, rows = _cmp_new(bad)
    assert not ok, rows


def test_custom_circle_bbox():
    import os, tempfile
    fp = ('(footprint "T_c" (pad "5" smd custom (at 0.68 -0.81) (size 0.4 0.4) (layers "F.Cu")'
          ' (primitives (gr_circle (center 0 0.81) (end 0.81 0.81) (width 0.46) (fill none)))))')
    path = os.path.join(tempfile.mkdtemp(), "T_c.kicad_mod")
    open(path, "w").write(fp)
    p = ft.read_pads(path)[0]
    assert [round(p[k], 3) for k in ("x", "y", "w", "h")] == [0.68, 0.0, 2.08, 2.08], p


def test_oval_drill():
    import os, tempfile
    fp = ('(footprint "T_o" (pad "S1" thru_hole oval (at 1 2) (size 1 1.6) (drill oval 0.65 1.2)'
          ' (layers "*.Cu" "*.Mask")))')
    path = os.path.join(tempfile.mkdtemp(), "T_o.kicad_mod")
    open(path, "w").write(fp)
    assert ft.read_pads(path)[0]["drill"] == 0.65


def test_npth_in_land():
    import os, tempfile
    fp = ('(footprint "T_n" (pad "" np_thru_hole custom (at 1 2) (size 0.6 0.6) (drill 0.6) (layers "F.Cu" "F.Mask")'
          ' (primitives (gr_poly (pts (xy -0.4 -0.7) (xy 0.95 -0.7) (xy 0.95 0.45) (xy -0.4 0.45)) (width 0) (fill yes)))))')
    path = os.path.join(tempfile.mkdtemp(), "T_n.kicad_mod")
    open(path, "w").write(fp)
    h, c = ft.read_pads(path)
    assert (h["cls"], h["x"], h["y"], h["drill"]) == ("np", 1.0, 2.0, 0.6)
    assert c["cls"] == "cu" and c["drill"] == "" and abs(c["w"] - 1.35) < 1e-9 and abs(c["h"] - 1.15) < 1e-9


for fn in [test_read, test_pass, test_fail_x, test_missing_extra, test_real_lib,
           test_custom_paste_keepout_pass, test_keepout_moved_fails, test_keepout_missing_fails,
           test_custom_bbox_fails, test_layer_class_no_cross_match, test_custom_circle_bbox, test_oval_drill,
           test_npth_in_land]:
    fn()
    print(fn.__name__, "ok")
print("ALL TESTS PASS")
