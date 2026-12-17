#!/usr/bin/env python3
"""3D fit (gate G9): board STEP with parts + the parts that have no KiCad model, against the case parts, cell and OLED.
Run (needs cadquery): fit3d.py board.step [variant ...]   (env MOTE_USB=4730 for rev 4g)   Prints every collision > 0.01 mm3, then PASS or FAIL."""
import sys, os
import cadquery as cq
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../02-case"))
import case, layout as L
box3 = case.box3


def jack(zb, e):      # SJ-3552B p2: seat 3.20 below the top, 5.07 high, 5.48 at the rear 5.0 mm
    y = L.JACK_NOSE["y"]
    s = box3(e - 11.66, y - 4, zb - 3.2, 11.66, 8, 5.07).union(box3(e - 11.66, y - 2.4, zb - 3.2, 5.0, 4.8, 5.48))
    return s.union(cq.Workplane("YZ").workplane(offset=e).center(y, zb - L.JACK_NOSE["dz"]).circle(2.5).extrude(3.04))


def usb(zb, e):       # UJ20 p2: 3.52 high body, 4.12 flange, nose; O-ring left out (it is squeezed on purpose)
    n = L.USB_NOSE
    if L.USB4730:     # GCT drawing A3: body to 0.40 past the edge, nose, solder tails; gasket left out
        nose = cq.Workplane("YZ").workplane(offset=e + 0.39).center(n["y"], zb - n["dz"]).rect(8.94, 3.16).extrude(1.21).edges("|X").fillet(1.33)
        return box3(e - 6.25, n["y"] - 5.0, zb - 4.66, 6.65, 10.0, 4.66).union(nose).union(box3(e - 6.75, n["y"] - 3.4, zb - 0.3, 0.6, 6.8, 0.3))
    def slot(x0, x1, w, h):
        return cq.Workplane("YZ").workplane(offset=e + x0).center(n["y"], zb - n["dz"]).slot2D(w, h).extrude(x1 - x0)
    return slot(-5.5, n["tip"] - 1.55, 9.3, 3.52).union(slot(n["tip"] - 1.55, n["tip"] - 1.3, 9.92, 4.12)).union(slot(n["tip"] - 1.3, n["tip"], 9.1, 3.32))


def run(step, v):
    z = L.zstack(v); zb, zf = z["z_pcb_back"], z["z_pcb_front"]
    sol = cq.importers.importStep(step).solids().vals()
    pcb = max(sol, key=lambda s: s.BoundingBox().xlen * s.BoundingBox().ylen); bb = pcb.BoundingBox()
    mv = cq.Vector(L.BOARD_INSET - bb.xmin, L.BOARD_INSET - bb.ymin, zb - bb.zmin)
    parts = {}
    for i, s in enumerate(sol):
        s = s.translate(mv); b = s.BoundingBox()
        parts["PCB" if sol[i] is pcb else f"part@({b.center.x - .2 + 100:.1f},{172 - b.center.y + .2:.1f})"
              f" {b.xlen:.1f}x{b.ylen:.1f} z{b.zmin - zb:+.2f}..{b.zmax - zb:+.2f}"] = s
    e = L.CAV_W - L.BOARD_INSET
    own = {"J3 jack": jack(zb, e).val(), "J1 USB-C": usb(zb, e).val()}
    for k in ("microSD_hinge_DM3CS", "speaker_1511", "LRA_VG0832012", "side_key_1", "side_key_2", "side_key_3"):
        x, y, w, l, _, h, _ = L.PARTS[k]; own[k] = box3(x, y, zb - h, w, l, h).val()
    x, y, w, l, _, h, _ = L.PARTS[L.CELL]; back = L.VARIANTS[v]["back"]
    hard = {"cell": box3(x, y, back, w, l, h).val(),
            "OLED": box3(L.OLED["x0"], L.OLED["y0"], zf + L.GAP_OLED, L.OLED["w"], L.OLED["l"], L.OLED_T).val()}
    cs, size = case.build(v); hard.update({"case " + k: s.val() for k, s in cs.items()})
    bad = []
    def hit(a, A, b, B):
        p, q = A.BoundingBox(), B.BoundingBox()
        if min(p.xmax, q.xmax) <= max(p.xmin, q.xmin) or min(p.ymax, q.ymax) <= max(p.ymin, q.ymin) or min(p.zmax, q.zmax) <= max(p.zmin, q.zmin):
            return
        vol = A.intersect(B); n = vol.Volume()
        if n > 0.01:
            c = vol.BoundingBox(); bad.append(f"{a} / {b}: {n:.2f} mm3, {c.xlen:.2f} x {c.ylen:.2f} x {c.zlen:.2f} at x {c.xmin:.1f} y {c.ymin:.1f} z {c.zmin:.1f}")
    for a, A in {**parts, **own}.items():
        for b, B in hard.items():
            hit(a, A, b, B)
    for a, A in own.items():
        for b, B in parts.items():
            hit(a, A, b, B)
    n = list(hard)
    for i, a in enumerate(n):
        for b in n[i + 1:]:
            hit(a, hard[a], b, hard[b])
    print(f"== {v}: case {size[0]:.1f} x {size[1]:.1f} x {size[2]:.2f} mm, {len(parts)} STEP solids + {len(own)} own models")
    for b in bad:
        print("  HIT", b)
    print("  PASS" if not bad else f"  FAIL: {len(bad)} collisions")
    return not bad


if __name__ == "__main__":
    ok = [run(sys.argv[1], v) for v in (sys.argv[2:] or ["SLA_sealed", "A1_PETG"])]
    sys.exit(0 if all(ok) else 1)
