#!/usr/bin/env python3
"""J5 Hirose DM3CS-SF and SW2-SW4 Panasonic EVP-AKE31A footprints, vendor land exactly.
Called by gen_footprints.py; also runs alone: python3 fp_j5_sw.py <out Mote.pretty>
Vendor values (read from the PDF vector paths): 06-check/footprint-drawings/J5_SW_vendor.csv,
PDFs in 06-check/footprint-drawings/ref/. Check: 06-check/scripts/fp_table.py.
"""
import math, os, sys


def _rect(layer, x0, y0, x1, y1, w=0.05):
    return (f'  (fp_rect (start {x0:.3f} {y0:.3f}) (end {x1:.3f} {y1:.3f}) (stroke (width {w}) (type solid))'
            f' (fill none) (layer "{layer}"))\n')


def _pad(num, x, y, w, h, layers):
    return f'  (pad "{num}" smd rect (at {x:.4f} {y:.4f}) (size {w:.4f} {h:.4f}) (layers {layers}))\n'


def _keepout(name, x0, y0, x1, y1):
    """Rule area on the mounting-side copper: no tracks, vias, pads or pour (Hirose note 4)."""
    return (f'  (zone (net 0) (net_name "") (layers "F.Cu") (name "{name}") (hatch edge 0.5)\n'
            '    (connect_pads (clearance 0)) (min_thickness 0.25) (filled_areas_thickness no)\n'
            '    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))\n'
            '    (fill (thermal_gap 0.5) (thermal_bridge_width 0.5))\n'
            f'    (polygon (pts (xy {x0:.3f} {y0:.3f}) (xy {x1:.3f} {y0:.3f}) (xy {x1:.3f} {y1:.3f}) (xy {x0:.3f} {y1:.3f}))))\n')


def _head(name, descr, ref_xy, val_xy):
    return (f'(footprint "{name}" (version 20221018) (generator mote_p4)\n  (layer "F.Cu")\n  (descr "{descr}")\n  (attr smd)\n'
            f'  (fp_text reference "REF**" (at {ref_xy[0]} {ref_xy[1]}) (layer "F.SilkS") (effects (font (size 0.6 0.6) (thickness 0.1))))\n'
            f'  (fp_text value "{name}" (at {val_xy[0]} {val_xy[1]}) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))\n')


def dm3cs():
    """Hirose CL0609-0032-3-00 p2. Drawing frame: X0 = pin 1 centre, Y0 = top edge of the top pads.
    Footprint frame: origin = body centre (body X -9.9..3.9, Y 0..14.1), turned 180 deg, so the
    contact row is at -y (same side as the rev 4e est footprint; board placement keeps its meaning)."""
    def t(X, Y):
        return -X - 3.0, 7.05 - Y
    cu = '"F.Cu" "F.Paste" "F.Mask"'          # vendor gives one land table; stencil t = 0.12 mm
    b = ""
    for n in range(1, 9):
        b += _pad(n, *t(-(n - 1) * 1.1, 13.4), 0.7, 2.0, cu)
    b += _pad("SH", *t(-9.8, 12.9), 1.0, 2.6, cu)     # GND(1)
    b += _pad("SH", *t(3.55, 12.9), 1.5, 2.6, cu)     # GND(4)
    b += _pad("SH", *t(-6.3, 0.7), 2.7, 1.4, cu)      # GND(2)
    b += _pad("9", *t(-1.4, 0.7), 2.7, 1.4, cu)       # card detect switch
    b += _pad("10", *t(1.65, 0.6), 1.2, 1.2, cu)      # GND(3): the switch's GND side (net GND)
    for nm, (xa, xb, ya, yb) in (("J5_NOPAT_MAIN", (-8.25, 0.55, 2.9, 5.4)),
                                 ("J5_NOPAT_L", (-10.1, -9.5, 7.8, 11.6)),
                                 ("J5_NOPAT_R", (3.5, 4.1, 7.8, 11.6))):
        (u0, v0), (u1, v1) = t(xa, ya), t(xb, yb)
        b += _keepout(nm, min(u0, u1), min(v0, v1), max(u0, u1), max(v0, v1))
    s = _head("Hirose_DM3CS-SF",
              "Hirose DM3CS-SF hinge microSD. Land = Hirose CL0609-0032-3-00 p2 (vendor exact, 11 Dec 2026). "
              "Origin body centre, contacts at -y. Detect switch (pad 9) is OPEN with no card, CLOSED to GND with a card. "
              "Pad 10 = GND(3). 3 no-pattern rule areas on the mounting side. Stencil 0.12 mm.",
              (0, -8.9), (0, 8.0))
    s += _rect("F.Fab", -6.9, -7.05, 6.9, 7.05, 0.1)
    s += _rect("F.Fab", -5.5 + 0.2, -8.4, 5.5 + 0.2, -7.05, 0.05)   # card end out of the body at lock (15.45)
    s += '  (fp_text user "card at lock: 1.35 mm out of the body" (at 0 -8.0) (layer "F.Fab") (effects (font (size 0.4 0.4) (thickness 0.06))))\n'
    s += _rect("F.CrtYd", -7.55, -7.6, 7.55, 7.3)
    return s + b + ")\n"


def evp_ake31a():
    """Panasonic ANCTB22E p3 PWB land + recommended stencil. Drawing frame: X0 = locating-hole centre,
    Y0 = centre line; plunger tip at X = +1.5 (side view 1.5 +-0.07). Footprint frame: origin = push
    plate face at the board edge (CR-P2-5), body to +u: u = 1.5 - X, v = Y."""
    def t(X, Y):
        return 1.5 - X, Y
    cm = '"F.Cu" "F.Mask"'
    b = ""
    b += _pad(1, *t(-1.35, -1.4), 1.1, 0.7, cm)       # A
    b += _pad(2, *t(-1.35, 1.4), 1.1, 0.7, cm)        # A'
    b += _pad("", *t(-1.5, 0.0), 1.1, 1.4, cm)        # centre land, no net
    for s in (-1, 1):                                 # L-shaped bracket land round the hole (R0.4)
        pts = [(-0.4, 2.3), (0.95, 2.3), (0.95, 1.15), (0.3, 1.15), (0.3, 1.45), (0.0, 1.45)]
        pts += [(-0.4 * math.sin(math.radians(a)), 1.85 - 0.4 * math.cos(math.radians(a))) for a in range(15, 90, 15)]
        pts += [(-0.4, 1.85)]
        ax, ay = t(0.6, s * 1.85)
        poly = " ".join(f"(xy {t(x, s * y)[0] - ax:.4f} {s * y - ay:.4f})" for x, y in pts)
        b += (f'  (pad "" smd custom (at {ax:.4f} {ay:.4f}) (size 0.4 0.4) (layers {cm})\n'
              f'    (options (clearance outline) (anchor rect))\n'
              f'    (primitives (gr_poly (pts {poly}) (width 0) (fill yes))))\n')
        hx, hy = t(0.0, s * 1.85)
        b += f'  (pad "" np_thru_hole circle (at {hx:.4f} {hy:.4f}) (size 0.6 0.6) (drill 0.6) (layers "*.Cu" "*.Mask"))\n'
    paste = '"F.Paste"'                               # vendor stencil apertures (bigger than the land)
    for s in (-1, 1):
        b += _pad("", *t(-1.55, s * 1.55), 1.5, 1.0, paste)
        b += _pad("", *t(0.125, s * 1.935), 1.25, 1.57, paste)
    b += _pad("", *t(-1.625, 0.0), 1.35, 1.8, paste)
    s = _head("Panasonic_EVP-AKE31A",
              "Panasonic EVP-AKE31A side-push IP67 key. Land + stencil = Panasonic ANCTB22E p3 (vendor exact, 11 Dec 2026). "
              "Origin = push plate face at the board edge (CR-P2-5); body to +x. Holes 2-d0.55 +0.1/-0 drawn d0.60.",
              (1.5, -3.3), (1.5, 3.3))
    s += _rect("F.Fab", 0.85, -1.95, 2.9, 1.95, 0.1) + _rect("F.Fab", 0.0, -0.75, 0.85, 0.75, 0.1)
    s += _rect("F.CrtYd", -0.05, -2.97, 4.05, 2.97)
    return s + b + ")\n"


def write_all(out):
    for name, fn in (("Hirose_DM3CS-SF", dm3cs), ("Panasonic_EVP-AKE31A", evp_ake31a)):
        open(os.path.join(out, name + ".kicad_mod"), "w").write(fn())


if __name__ == "__main__":
    write_all(sys.argv[1])
