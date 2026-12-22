#!/usr/bin/env python3
"""J1 Same Sky UJ20, J3 Same Sky SJ-3552B and U9 Infineon LLGA-5 footprints, vendor land exactly.
Called by gen_footprints.py; also runs alone: python3 fp_j1_j3_u9.py <out Mote.pretty>
Vendor values are hard-coded from 06-check/footprint-drawings/J1_UJ20.csv and J3_U9_vendor.csv.
"""
import math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fp_j5_sw import _rect, _pad, _head


def _line(x0, y0, x1, y1, layer, w=0.05):
    return (f'  (fp_line (start {x0:.3f} {y0:.3f}) (end {x1:.3f} {y1:.3f}) '
            f'(stroke (width {w}) (type solid)) (layer "{layer}"))\n')


TRIM, TRIM3 = "_E30", "_E20"   # rev 4f lands: copper 0.30 / 0.20 mm from the routed edge, for JLCPCB (limit 0.20)


# ---- SameSky_UJ20-C-H-G-MSMT-P16-67: J1_UJ20.csv ----
J1_SIGNAL = [
    ("A1", -3.165, -2.865, 0.53, 1.08), ("B12", -3.165, -2.865, 0.53, 1.08),
    ("A4", -2.365, -2.865, 0.53, 1.08), ("B9", -2.365, -2.865, 0.53, 1.08),
    ("B8", -1.75, -2.865, 0.3, 1.08), ("A5", -1.25, -2.865, 0.3, 1.08),
    ("B7", -0.75, -2.865, 0.3, 1.08), ("A6", -0.25, -2.865, 0.3, 1.08),
    ("A7", 0.25, -2.865, 0.3, 1.08), ("B6", 0.75, -2.865, 0.3, 1.08),
    ("A8", 1.25, -2.865, 0.3, 1.08), ("B5", 1.75, -2.865, 0.3, 1.08),
    ("B4", 2.365, -2.865, 0.53, 1.08), ("A9", 2.365, -2.865, 0.53, 1.08),
    ("B1", 3.165, -2.865, 0.53, 1.08), ("A12", 3.165, -2.865, 0.53, 1.08),
]
J1_SLOT = [(-5.745, 2.475), (-5.745, 0.775), (5.745, 2.475), (5.745, 0.775)]   # J1_UJ20.csv S1 slots
J1_CU = [(-5.6225, "F.Cu"), (-5.6225, "B.Cu"), (5.6225, "F.Cu"), (5.6225, "B.Cu")]   # shell copper


def uj20(trim=False):
    """trim=True: rev 4f land, all copper 0.30 mm from the cut-out (y -2.325, x +-4.86) and the PCB edge (y 3.525)."""
    b = ""
    for num, x, y, w, h in J1_SIGNAL:
        if trim:
            y, h = y - 0.15, h - 0.30
        b += _pad(num, x, y, w, h, '"F.Cu" "F.Paste" "F.Mask"')
    for x, y in J1_SLOT:
        b += (f'  (pad "S1" thru_hole oval (at {x:.4f} {y:.4f}) (size 1.0 {1.5 if trim else 1.55}) '
              f'(drill oval 0.65 1.2) (layers "*.Cu" "*.Mask"))\n')
    for x, layer in J1_CU:
        side = layer[0]
        x, y, w, h = (math.copysign(5.7725, x), 1.55, 1.225, 3.35) if trim else (x, 1.625, 1.525, 3.5)
        b += (f'  (pad "S1" smd roundrect (at {x:.4f} {y}) (size {w} {h}) '
              f'(layers "{layer}" "{side}.Mask") (roundrect_rratio 0.41))\n')
    s = _head("SameSky_UJ20-C-H-G-MSMT-P16-67" + TRIM * trim,
              "Same Sky UJ20-C-H-G-MSMT-1A-P16-TR-67 p3, " + ("vendor land cut back 0.30 mm from the edges"
              if trim else "vendor land") + "; notch 9.72 x 5.85 in Edge.Cuts",
              (0, -5.5), (0, 5.0))
    s += _rect("F.Fab", -4.47, -3.675, 4.47, 3.675)
    s += _rect("F.CrtYd", -6.64, -4.9, 6.64, 4.18)
    s += _line(-6.64, 3.525, 6.64, 3.525, "Dwgs.User")          # PCB edge
    for x in (-4.86, 4.86):                                     # notch outline
        s += _line(x, 3.525, x, -2.326, "Dwgs.User")
    s += _line(-4.86, -2.326, 4.86, -2.326, "Dwgs.User")
    return s + b + ")\n"


# ---- GCT_USB4730-GF-A: J1_USB4730.csv (rev 4g, top mount, no cut-out) ----
def usb4730():
    """Same origin (PCB edge at y 3.525) and pin order as uj20, so it drops into the same place."""
    b = ""
    for num, x, _, w, _ in J1_SIGNAL:
        x = {3.165: 3.2, 2.365: 2.4}.get(abs(x), abs(x)) * math.copysign(1, x)
        b += _pad(num, x, -2.85, 0.6 if w > 0.5 else 0.3, 1.55, '"F.Cu" "F.Paste" "F.Mask"')
    for x in (-4.895, 4.895):
        for y in (2.025, -0.975):
            b += (f'  (pad "S1" thru_hole oval (at {x} {y}) (size 1.1 1.8) (drill oval 0.5 1.2) '
                  f'(layers "*.Cu" "*.Mask" "F.Paste"))\n')
    for x in (-3.25, 3.25):
        b += f'  (pad "" np_thru_hole circle (at {x} -0.875) (size 1.02 1.02) (drill 1.02) (layers "*.Cu" "*.Mask"))\n'
    s = _head("GCT_USB4730-GF-A", "GCT USB4730 rev A3 p1 vendor land, IP67 top mount, 4.66 high, needs gasket USBTJ-04",
              (0, -5.5), (0, 6.2))
    s += _rect("F.Fab", -5.0, -2.725, 5.0, 5.125)                # body, nose end 1.60 past the PCB edge
    s += _rect("F.CrtYd", -5.7, -3.9, 5.7, 5.4)
    s += _line(-5.7, 3.525, 5.7, 3.525, "Dwgs.User")            # PCB edge
    return s + b + ")\n"


# ---- SameSky_SJ-3552B-MSMT-TR-67: J3_U9_vendor.csv ----
J3_PADS = [("1", -5.26, -4.70, 1.8, 0.9), ("3", -2.17, -4.70, 1.8, 0.9),
           ("2", 2.62, -4.70, 1.8, 0.9), ("4", -5.18, 4.70, 1.8, 0.9),
           ("5", -1.23, 4.70, 1.8, 0.9), ("6", 1.57, 4.70, 1.8, 0.9)]


# trim: inner side of the slot, distance from the axis. Feet of 1, 5, 6 are 0.15 thick at 4.725, of 2, 3, 4 0.20 thick at
# 4.70 (p2), so 1, 5, 6 keep 0.10 mm between foot and slot (the vendor's smallest gap), 2, 3, 4 keep 0.09.
J3_IN = {"1": 4.55, "5": 4.55, "6": 4.55, "2": 4.51, "3": 4.51, "4": 4.51}


def sj3552b(trim=False):
    """The feet drop 0.50 mm into plated slots 1.30 x 0.40 (p2). trim=True: ring 0.15 mm on the cut-out side (JLCPCB
    limit), so the pad edge is 0.25 mm (1, 5, 6) or 0.21 mm (2, 3, 4) from the cut-out; limit 0.20, vendor land 0.10.
    Slot 0.50 wide, wider to the outside only: JLCPCB says 0.35 (multilayer table) and 0.50 (order guide) as the minimum."""
    b = ""
    for num, x, y, w, h in J3_PADS:
        slot, off = 0.4, ""
        if trim:
            side = math.copysign(1, y)
            slot, hole = 0.5, J3_IN[num] + 0.25
            inner, outer = J3_IN[num] - 0.15, J3_IN[num] + 0.5 + 0.2
            y, h, off = side * hole, outer - inner, f" (offset 0 {side * ((inner + outer) / 2 - hole):.3f})"
        b += (f'  (pad "{num}" thru_hole rect (at {x} {round(y, 3)}) (size {w} {round(h, 3)}) (drill oval 1.3 {slot}{off}) '
              f'(layers "*.Cu" "*.Mask" "F.Paste"))\n')
    s = _head("SameSky_SJ-3552B-MSMT-TR-67" + TRIM3 * trim,
              ("cut back 0.21 to 0.25 mm from the edges, slots 0.50 wide: " if trim else "") +
              'vendor \\"Recommended PCB Layout\\" p2, cut-out 8.30 x 13.10 R0.50, plated slots 1.30 x 0.40',
              (0, -6.0), (0, 6.0))
    s += _rect("F.Fab", -6.8, -4.15, 6.3, 4.15)
    s += _rect("F.CrtYd", -7.05, -5.4, 6.55, 5.4)
    s += _line(-6.8, -5.4, -6.8, 5.4, "Dwgs.User")              # PCB edge
    return s + b + ")\n"


# ---- Infineon_LLGA-5_4x3mm: J3_U9_vendor.csv ----
U9_PADS = [("1", -1.50, -0.85), ("2", -0.80, -0.85), ("3", -1.50, 0.85), ("4", -0.80, 0.85)]


def _slot_pts(a):
    """Stencil slot outline relative to its pad anchor at (0.68 + 0.8 cos a, 0.8 sin a)."""
    half = math.radians(11.034)
    cx, cy = 0.68, 0.0
    ax, ay = cx + 0.8 * math.cos(a), 0.8 * math.sin(a)

    def rel(r, t):
        return cx + r * math.cos(t) - ax, cy + r * math.sin(t) - ay

    def arc(r, t0, t1):
        n = max(2, int(math.ceil(abs(t1 - t0) / math.radians(2))) + 1)
        return [rel(r, t0 + (t1 - t0) * i / (n - 1)) for i in range(n)]

    def cap(t, phi0):
        px, py = cx + 0.8 * math.cos(t), cy + 0.8 * math.sin(t)
        er = (math.cos(t), math.sin(t))
        et = (-math.sin(t), math.cos(t))
        out = []
        for i in range(13):
            p = phi0 + math.pi * i / 12
            out.append((px + 0.2 * (math.cos(p) * er[0] + math.sin(p) * et[0]) - ax,
                        py + 0.2 * (math.cos(p) * er[1] + math.sin(p) * et[1]) - ay))
        return out

    pts = arc(1.0, a - half, a + half)
    pts += cap(a + half, 0.0)[1:]
    pts += arc(0.6, a + half, a - half)[1:]
    pts += cap(a - half, math.pi)[1:-1]
    return pts


def llga5():
    b = ""
    for num, x, y in U9_PADS:
        b += (f'  (pad "{num}" smd rect (at {x:.4f} {y:.4f}) (size 0.45 0.75) '
              f'(layers "F.Cu" "F.Mask"))\n')   # mask opening = pad: with 0.05 more, tracks were 0.055 from it (JLCPCB: 0.09)
    # ring R0.61 to R1.04 (Fig. 13: R0.58): JLCPCB wants 0.20 from the hole (R0.4) to copper; the stencil starts at R0.6
    b += ('  (pad "5" smd custom (at 0.68 -0.825) (size 0.4 0.4) (layers "F.Cu" "F.Mask")\n'
          '    (options (clearance outline) (anchor circle))\n'
          '    (primitives (gr_circle (center 0 0.825) (end 0.825 0.825) (width 0.43) (fill none))))\n')
    b += '  (pad "" np_thru_hole circle (at 0.68 0) (size 0.8 0.8) (drill 0.8) (layers "*.Cu" "*.Mask"))\n'
    for _num, x, y in U9_PADS:
        b += _pad("", x, y, 0.4, 0.65, '"F.Paste"')
    for k in range(6):
        a = math.radians(60 * k)
        ax, ay = 0.68 + 0.8 * math.cos(a), 0.8 * math.sin(a)
        poly = " ".join(f"(xy {px:.4f} {py:.4f})" for px, py in _slot_pts(a))
        b += (f'  (pad "" smd custom (at {ax:.4f} {ay:.4f}) (size 0.1 0.1) (layers "F.Paste")\n'
              f'    (options (clearance outline) (anchor circle))\n'
              f'    (primitives (gr_poly (pts {poly}) (width 0) (fill yes))))\n')
    s = _head("Infineon_LLGA-5_4x3mm",
              "Infineon IM72D128 LLGA-5 4x3, Fig. 12/13 vendor land; sound port d0.8",
              (0, -2.5), (0, 2.5))
    s += _rect("F.Fab", -2, -1.5, 2, 1.5)
    s += _rect("F.CrtYd", -2.25, -1.75, 2.25, 1.75)
    s += ('  (fp_circle (center -2.1 -1.1) (end -2.0 -1.1) '
          '(stroke (width 0.15) (type solid)) (fill solid) (layer "F.SilkS"))\n')
    return s + b + ")\n"


def write_all(out):
    for name, fn in (("SameSky_UJ20-C-H-G-MSMT-P16-67", uj20),
                     ("SameSky_SJ-3552B-MSMT-TR-67", sj3552b),
                     ("SameSky_UJ20-C-H-G-MSMT-P16-67" + TRIM, lambda: uj20(True)),
                     ("SameSky_SJ-3552B-MSMT-TR-67" + TRIM3, lambda: sj3552b(True)),
                     ("GCT_USB4730-GF-A", usb4730),
                     ("Infineon_LLGA-5_4x3mm", llga5)):
        open(os.path.join(out, name + ".kicad_mod"), "w").write(fn())


if __name__ == "__main__":
    write_all(sys.argv[1])
