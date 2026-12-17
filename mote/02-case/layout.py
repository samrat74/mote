"""Mote case P2: shared layout, board outline and packer check.

All sizes in mm. Coordinates: "cavity" frame, origin at the inside lower-left
corner of the case cavity, seen from the FRONT (x right, y up, wheel at the
bottom, OLED at the top). Board frame = cavity frame minus BOARD_INSET.
Part sizes come from knowledge/claude/pocket-gadget-v9-research.md (est where
marked). Run:  python layout.py   -> board_outline.json/.dxf + packer report.
"""
import json, math, os, sys
from shapely.geometry import box, Point, Polygon
from shapely.ops import unary_union

# ---------------------------------------------------------------- cavity
CAV_W, CAV_L = 47.0, 72.4          # inside size (V10 length; +2 mm width for the antenna strip, CR-4 cell)
BOARD_INSET = 0.2                   # board-to-wall gap each side
SCREW_OFF = 1.9                     # screw centre from cavity corner (x and y)
BOSS_R = 1.7                        # corner boss radius (M1.4)
BOSS_CLEAR = 0.3                    # gap boss -> board / cell

SCREWS = [(SCREW_OFF, SCREW_OFF), (CAV_W - SCREW_OFF, SCREW_OFF),
          (SCREW_OFF, CAV_L - SCREW_OFF), (CAV_W - SCREW_OFF, CAV_L - SCREW_OFF)]

# ---------------------------------------------------------------- z stack (per variant)
VARIANTS = {
    # side wall incl. seal flange, front/back wall, O-ring cord, corner radius
    "A1_PETG": dict(wall=3.6, front=1.2, back=1.6, cord=1.5, r_out=4.0,
                    hole="heat-set insert M1.4, hole 2.0 x 3.0 deep",
                    note="Bambu A1, PETG translucent, 0.12-0.16 mm layers, 4+ perimeters, walls n x 0.42 mm"),
    "SLA_sealed": dict(wall=2.5, front=1.0, back=1.0, cord=1.0, r_out=3.5,
                       hole="tap M1.4 into resin, hole 1.15",
                       note="SLA resin (tough/clear), sealed prototype"),
    "CNC_final": dict(wall=2.5, front=1.0, back=1.0, cord=1.0, r_out=3.5,
                      hole="tap M1.4, hole 1.1 (or insert)",
                      note="CNC plastic (PC or PMMA smoke), may never be made"),
}
CELL_T = 6.5        # 603450 cell slot (6.0 mm + 0.5 swelling), P1 CR-4
GAP_CELL = 0.2      # cell top -> parts under the board
PARTS_ZONE = 3.6    # board-back parts that sit over the cell (module 3.1, speaker 3.5 not over cell)
PCB_T = 1.0         # 4-layer 1.0 mm FR-4 (mid-mount USB-C)
GAP_OLED = 1.55     # jack J3 stands 1.28 past the board front under the OLED (SJ-3552B p2: 5.48 - 3.20 - 1.0) + tolerances
WHEEL_DISH = 1.5    # outside dish over the wheel: keeps its wall at 3.0 mm with the thicker front
OLED_T = 1.95       # OLED assembled max (ER-OLED015-1C second source)

def zstack(v):
    p = VARIANTS[v]
    z_pcb_back = p["back"] + CELL_T + GAP_CELL + PARTS_ZONE
    z_pcb_front = z_pcb_back + PCB_T
    z_front_in = z_pcb_front + GAP_OLED + OLED_T
    T = z_front_in + p["front"]
    return dict(z_pcb_back=z_pcb_back, z_pcb_front=z_pcb_front,
                z_front_in=z_front_in, T=T)

# ---------------------------------------------------------------- parts (cavity frame)
# side: F = board front, B = board back, L = on the back lid. h = height from its face.
OLED = dict(x0=6.6, y0=37.6, w=33.8, l=34.0)               # 4DOLED-282815 / ER-OLED015-1C
ACTIVE = 26.86
OLED_C = (OLED["x0"] + OLED["w"] / 2, OLED["y0"] + OLED["l"] / 2)
WHEEL_C, WHEEL_D, CKEY_D = (23.5, 18.5), 34.0, 11.0

# Stack: the cell lies on the back lid; small board-back parts sit OVER the cell
# (PARTS_ZONE). Tall or open parts (speaker, microSD under the hatch) sit in the
# bottom band (y < 18), where there is no cell.
PARTS = {
 # name: (x0, y0, w, l, side, h, metal)   side B = board back, F = board front, L = on the lid
 "module_ESP32S3_WROOM1U": (21.3, 49.8, 19.2, 19.2, "B", 3.1, True), # WROOM-1U (P4 rev), u.FL at the right end
 "uFL_plug_clearance":    (38.7, 57.0, 2.4, 4.4, "B", 5.2, False),   # mated u.FL above the module, beside the cell
 "fpc_antenna_2G4":       (28.3, 0.0, 15.4, 0.3, "W", 6.4, False),   # rev 3c: Molex 206994-0100 15.4 x 6.4 x 0.15, side-fed, in a 0.3 mm wall pocket, right part of the bottom wall
 "oled_fpc_connector":    (13.5, 28.3, 21.1, 7.7, "B", 2.0, True),  # FH12-30S courtyard (CR-P4-2)
 "microSD_hinge_DM3CS":   (7.4, 2.4, 14.5, 13.6, "B", 1.9, True),     # under the hatch (envelope est)
 "usbc_UJ20_67_midmount": (39.55, 26.0, 7.45, 11.74, "B", 1.45, True),# right wall
 "jack_SJ3552B_67":       (33.0, 41.0, 14.0, 6.0, "B", 2.65, True),   # right wall, axis along x
 "speaker_1511":          (25.5, 6.8, 15.0, 11.0, "B", 3.5, True),    # bottom band, lid grille
 "LRA_VG0832012":         (5.0, 19.0, 8.0, 8.0, "B", 3.25, True),
 "side_key_1":            (0.2, 42.05, 2.9, 3.9, "B", 1.6, True),   # EVP-AKE31A (KEYS.md)
 "side_key_2":            (0.2, 51.05, 2.9, 3.9, "B", 1.6, True),   # EVP-AKE31A (KEYS.md)
 "side_key_3":            (0.2, 60.05, 2.9, 3.9, "B", 1.6, True),   # EVP-AKE31A (KEYS.md)
 "cell_603450":           (4.0, 18.1, 34.5, 54.0, "L", CELL_T, True),
 "light_sensor_LTR303":   (39.5, 69.2, 2.0, 2.0, "F", 0.7, False),   # U11 as placed (CR-P4-10)
}
CELL = "cell_603450"
ANT_Z = (2.5, 8.9)            # FPC antenna z range above the outer back face (CNC/SLA; + (back-1.0) for A1); 6.4 mm body, centred
ANT_FEED_X = 43.7             # side feed at the +x end (right), cable runs up the right strip
ANT_CABLE_NEED = None         # computed in packer
MIC_HOLE = (4.8, 7.8)         # IM72D128 bottom-port board hole (CR-P4-3), cavity frame
MIC_BLOCK = (0.0, 5.3, 7.5, 5.0)   # front-zone block that carries the sealed channel to the left wall
# side-push keys (E26): parameters until 01-schematic/KEYS.md gives the part
KEY = dict(actuator_x=0.2,    # EVP-AKE31A push plate at the board edge (KEYS.md); free play 0.15
           z_below_board=0.8, # push-plate centre below the board back face (KEYS.md, est)
           travel=0.25, bore=2.4, cap_d=3.8, cap_t=0.8, oring_cs=0.5, oring_id=1.5)
FPC_SLOT = (15.0, 36.0, 18.0, 1.2)            # board slot, FPC from OLED bottom edge to back
USB_NOTCH = (40.95, 27.01, 6.05, 9.72)        # Same Sky UJ20 p3: 9.72 x 5.85 from the board edge, R0.25 corner reliefs (rev 4e D27: J1 2.0 lower)
USB_RELIEF = 0.25
JACK_NOTCH = (33.7, 39.85, 13.3, 8.3)          # Same Sky SJ-3552B p2: 8.30 x 13.10 from the board edge, R0.50 inner corners
JACK_R = 0.5
# connector noses, from the drawings: dz = axis outside the board back face, tip = nose past the board edge
USB_NOSE = dict(y=31.87, dz=0.38, tip=1.95)
USB4730 = os.environ.get("MOTE_USB") == "4730"   # rev 4g: J1 = GCT USB4730 on top of the board back, no notch
if USB4730:
    USB_NOSE = dict(y=31.87, dz=2.38, tip=1.60)
    PARTS["usbc_UJ20_67_midmount"] = PARTS["usbc_UJ20_67_midmount"][:5] + (4.66, True)
JACK_NOSE = dict(y=44.0, dz=0.63, tip=3.04)
SADDLE = (24.5, 50.0, 3.6)                     # right-wall insert round both noses: y0, y1, top above the board back
ALS_WINDOW = (41.4, 70.2)                      # 0.9 mm right of U11: the OLED edge (x 40.4) covers its left half
HATCH = dict(c=(14.65, 9.15), w=15.5, l=12.5, ledge=2.0, frame_h=1.4, hatch_t=1.2,
             screw_dx=-(7.75 + 3.0))         # one screw at the -x end, hook tab at the +x end

# chips that still need board area (back side), w x l incl. own passives (est)
CHIPS = {"TLV320DAC3100 + passives": 8 * 8, "AT42QT2120 TSSOP-20 + passives": 9 * 9,
         "BQ25186 + passives": 4 * 3.5, "MAX17260 TDFN + sense R": 4 * 3,
         "TPS61046 + 10 uH": 5 * 4, "3.3 V buck + L": 6 * 5, "DRV2605L VSSOP-10": 5 * 4,
         "codec AVDD LDO": 3 * 3, "PDM mic 3.5x2.65": 3.5 * 2.65,
         "Tag-Connect TC2030 pads": 9 * 4, "ESD (USB, jack)": 4 * 3}
ROUTING_FACTOR = 1.5   # chip area x this = area needed (est)

# known cells: name -> (t, w, l incl. PCM, mAh)  (dimensions from seller pages, est)
CELLS = {"603450 (P1 choice, 1,200 mAh), 6.0 x 34 x 50 + PCM": (6.0, 34.0, 53.0, 1200),
         "103040 (1,200 mAh) 10 x 30 x 43": (10.0, 30.0, 43.0, 1200)}

def rect(x0, y0, w, l):
    return box(x0, y0, x0 + w, y0 + l)

def boss_shapes(clear=0.0):
    return [Point(s).buffer(BOSS_R + clear, 32) for s in SCREWS]

# ---------------------------------------------------------------- board outline
def notch(n, r=0.0, relief=0.0):
    """Right-edge notch n = (x0, y0, depth, width): inner corners rounded r, or relief circles on them."""
    x0, y0, _, l = n
    w = CAV_W - x0 + 1
    s = rect(x0 + r, y0, w, l).union(rect(x0, y0 + r, w, l - 2 * r))
    return unary_union([s] + [Point(x0 + r, y).buffer(r + relief, 32) for y in (y0 + r, y0 + l - r)])

def board_outline(usb_r=0.0):
    """usb_r > 0 (rev 4f): J1 notch corners rounded usb_r like J3, instead of the R0.25 reliefs."""
    b = rect(BOARD_INSET, BOARD_INSET, CAV_W - 2 * BOARD_INSET, CAV_L - 2 * BOARD_INSET)
    cuts = boss_shapes(BOSS_CLEAR) + [               # notches open to the right edge
        notch(JACK_NOTCH, r=JACK_R)]
    if not USB4730:
        cuts.append(notch(USB_NOTCH, r=usb_r, relief=0.0 if usb_r else USB_RELIEF))
    b = b.difference(unary_union(cuts))
    b = b.difference(rect(*FPC_SLOT))
    if b.geom_type == "MultiPolygon":          # drop corner slivers outside the bosses
        b = max(b.geoms, key=lambda g: g.area)
    return b

def to_board(coords):
    return [[round(x - BOARD_INSET, 3), round(y - BOARD_INSET, 3)] for x, y in coords]

def write_outline(folder=".", usb_r=0.0):
    b = board_outline(usb_r)
    keep = {}
    for k in PARTS:
        x0, y0, w, l, side, h, metal = PARTS[k]
        keep[k] = dict(side=side, rect=[round(x0 - BOARD_INSET, 3), round(y0 - BOARD_INSET, 3), w, l],
                       max_height=h)
    keep["fpc_antenna_2G4"]["rule"] = ("2.4 GHz FPC antenna stuck to the INSIDE of the bottom wall (not on the board), "
                                       "z 2.5-8.9 mm from the back face (rev 3c: Molex 206994-0100, x 28.3-43.7 cavity frame, side feed at the right end, "
                                       "6.8 mm from the microSD socket, 17.8 mm from the cell). No metal parts within 6 mm of this rect. "
                                       "u.FL coax (1.13 mm) runs on the lid in the right strip (x 40-45 cavity frame) from the module u.FL down to the antenna.")
    ax0, _, aw, _ = PARTS["fpc_antenna_2G4"][:4]
    keep["antenna_copper_keepout"] = dict(side="ALL", rect=[round(ax0 - 1.0 - BOARD_INSET, 3), 0.0, round(aw + 2.0, 3), 3.0],
                                          rule="CR-P2-8: no copper on any layer (tracks, vias, pours). The FPC antenna "
                                               "sits 2.4 mm below the board back face here (rev 3c).")
    keep["uFL_plug_clearance"]["rule"] = "Mated u.FL plug must sit outside the cell area (x >= 38.7 cavity frame)."
    keep["coax_route"] = dict(side="L", polyline=to_board([(39.5, 59.0), (43.5, 59.0), (43.5, 5.0), (43.7, 2.0)]),
                              rule="Coax on the lid, held by 2 clips; clear of USB-C and jack bodies (z < 3 mm).")
    keep[CELL]["rule"] = (f"Cell lies on the back lid. Board-back parts over the cell area: max "
                          f"{PARTS_ZONE - 0.2:.1f} mm tall. Board NTC RT1 touches the cell (CR-8).")
    keep["bottom_band"] = dict(side="B", rect=[0.0, 0.0, CAV_W - 2 * BOARD_INSET, round(PARTS[CELL][1] - BOARD_INSET, 3)],
                               rule="No cell here: tall parts allowed (speaker, microSD under hatch).")
    keep["screw_bosses"] = [dict(centre=to_board([s])[0], keepout_radius=BOSS_R + BOSS_CLEAR) for s in SCREWS]
    hx, hy = HATCH["c"]
    keep["microSD_hatch_opening"] = dict(side="L", rect=[round(hx - HATCH["w"] / 2 - BOARD_INSET, 3),
                                         round(hy - HATCH["l"] / 2 - BOARD_INSET, 3), HATCH["w"], HATCH["l"]],
                                         rule="Lid opening above the socket. Board-back parts here must be < 2 mm tall.")
    keep["wheel"] = dict(side="F", centre=to_board([WHEEL_C])[0], diameter=WHEEL_D,
                         centre_key_diameter=CKEY_D,
                         rule="Front copper = electrodes only (3-ch interpolated, AT42QT2120). "
                              "Snap dome for the centre key at the centre. Board front bonded to the front wall.")
    keep["oled_panel"] = dict(side="F", rect=[OLED["x0"] - BOARD_INSET, OLED["y0"] - BOARD_INSET,
                              OLED["w"], OLED["l"]], active=ACTIVE,
                              rule="No front parts. FPC leaves the panel bottom edge through fpc_slot.")
    out = dict(
        units="mm", origin="board lower-left, seen from the FRONT (x right, y up; wheel at bottom)",
        thickness=PCB_T, layers=4, material="FR-4",
        board_size=[CAV_W - 2 * BOARD_INSET, CAV_L - 2 * BOARD_INSET],
        cavity_offset=[BOARD_INSET, BOARD_INSET],
        outline=to_board(list(b.exterior.coords)),
        holes=[to_board(list(i.coords)) for i in b.interiors],
        notes=["Single-sided assembly: all parts on the BACK side (JLCPCB single side), "
               "except OLED (not soldered), wheel electrodes and the light sensor (front).",
               "Generated by 02-case/layout.py. Change values there and re-run; do not edit by hand."],
        keepouts=keep, source="P2 case CAD, 10 Dec 2026, first pass (est)")
    with open(f"{folder}/board_outline.json", "w") as f:
        json.dump(out, f, indent=1)
    import ezdxf
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    for lay in ("Edge.Cuts", "KEEPOUT_BACK", "KEEPOUT_FRONT", "SCREWS"):
        doc.layers.add(lay)
    msp.add_lwpolyline(out["outline"], close=True, dxfattribs={"layer": "Edge.Cuts"})
    for h in out["holes"]:
        msp.add_lwpolyline(h, close=True, dxfattribs={"layer": "Edge.Cuts"})
    for k, v in keep.items():
        if isinstance(v, dict) and "rect" in v:
            x, y, w, l = v["rect"]
            lay = "KEEPOUT_FRONT" if v["side"] == "F" else "KEEPOUT_BACK"
            msp.add_lwpolyline([(x, y), (x + w, y), (x + w, y + l), (x, y + l)], close=True,
                               dxfattribs={"layer": lay})
            msp.add_text(k, dxfattribs={"layer": lay, "height": 0.8}).set_placement((x + 0.3, y + 0.3))
    c = keep["wheel"]["centre"]
    msp.add_circle(c, WHEEL_D / 2, dxfattribs={"layer": "KEEPOUT_FRONT"})
    msp.add_circle(c, CKEY_D / 2, dxfattribs={"layer": "KEEPOUT_FRONT"})
    for s in keep["screw_bosses"]:
        msp.add_circle(s["centre"], s["keepout_radius"], dxfattribs={"layer": "SCREWS"})
    doc.saveas(f"{folder}/board_outline.dxf")
    return out

# ---------------------------------------------------------------- packer check
def packer(variant="CNC_final"):
    z = zstack(variant)
    depth_back = z["z_pcb_back"] - VARIANTS[variant]["back"]   # board back -> lid
    rep, faults = [], []
    cav = rect(0, 0, CAV_W, CAV_L)
    bosses = unary_union(boss_shapes(BOSS_CLEAR))
    back = {k: v for k, v in PARTS.items() if v[4] == "B" and k != "uFL_plug_clearance"}
    cell = rect(*PARTS[CELL][:4])
    # 1. inside cavity, clear of bosses
    for k, v in PARTS.items():
        r = rect(*v[:4])
        if not cav.buffer(1e-6).contains(r):
            faults.append(f"{k} is outside the cavity")
        if r.intersection(bosses).area > 1e-6:
            faults.append(f"{k} hits a screw boss")
    # 2. board-back overlaps
    names = list(back)
    for i, a in enumerate(names):
        for b2 in names[i + 1:]:
            ov = rect(*back[a][:4]).intersection(rect(*back[b2][:4])).area
            if ov > 1e-6:
                faults.append(f"overlap {a} / {b2}: {ov:.1f} mm2")
    # 3. heights: over the cell -> PARTS_ZONE; bottom band -> full depth minus hatch frame
    hx, hy = HATCH["c"]
    frame = rect(hx - HATCH["w"] / 2 - HATCH["ledge"] - 0.4, hy - HATCH["l"] / 2 - HATCH["ledge"] - 0.4,
                 HATCH["w"] + 2 * HATCH["ledge"] + 0.8, HATCH["l"] + 2 * HATCH["ledge"] + 0.8)
    frame = frame.union(Point(hx + HATCH["screw_dx"], hy).buffer(1.6))
    if frame.intersection(cell).area > 1e-6:
        faults.append("hatch frame or screw boss under the cell")
    if CELL_T + GAP_CELL + PARTS_ZONE > depth_back + 1e-6:
        faults.append("stack too deep")
    for k, v in back.items():
        r = rect(*v[:4])
        if r.intersection(cell).area > 1e-6:
            if v[5] > PARTS_ZONE - 0.2 + 1e-6:
                faults.append(f"{k} over the cell is too tall ({v[5]} > {PARTS_ZONE - 0.2:.1f})")
        else:
            extra = HATCH["frame_h"] if r.intersects(frame) else 0.0
            if v[5] + extra > depth_back:
                faults.append(f"{k} too tall ({v[5]} + {extra} > {depth_back:.2f})")
    spk = rect(*PARTS["speaker_1511"][:4])
    if spk.intersection(cell).area > 1e-6 or spk.intersects(frame):
        faults.append("speaker grille area blocked (cell or hatch)")
    # 4. front: OLED vs wheel, light sensor
    oled = rect(OLED["x0"], OLED["y0"], OLED["w"], OLED["l"])
    wheel = Point(WHEEL_C).buffer(WHEEL_D / 2 + 0.5)
    if oled.intersects(wheel):
        faults.append("OLED panel hits the wheel")
    for nm, cut in (("USB notch", USB_NOTCH), ("jack notch", JACK_NOTCH)):
        if rect(*cut).intersects(Point(WHEEL_C).buffer(WHEEL_D / 2 + 0.5)):
            faults.append(f"{nm} cuts into the wheel electrodes")
    ls = rect(*PARTS["light_sensor_LTR303"][:4])
    if not board_outline().contains(ls) or (ls.intersects(oled) and PARTS["light_sensor_LTR303"][5] > GAP_OLED):
        faults.append("light sensor not on solid board / hits the OLED")
    if rect(*FPC_SLOT).intersects(Point(WHEEL_C).buffer(WHEEL_D / 2)):
        faults.append("FPC slot inside the wheel electrodes")
    # 5. antenna distances to metal
    ant = rect(*PARTS["fpc_antenna_2G4"][:4])
    rep.append("FPC antenna (bottom wall) to metal parts (target 15 mm, R2.6; cell >= 12 mm):")
    ux = PARTS["uFL_plug_clearance"]
    path = (abs(43.5 - (ux[0] + 1.2)) + abs((ux[1] + 2.2) - 2.0) + abs(43.5 - ANT_FEED_X)
            + (zstack(variant)["z_pcb_back"] - VARIANTS[variant]["back"]) + 8.0)   # + 8 mm slack
    rep.append(f"u.FL cable route length (est, incl. 8 mm slack): {path:.0f} mm")
    if path > 100 - 5:
        faults.append(f"antenna cable needs about {path:.0f} mm; antenna cable is 100 mm only if >= this (est)")
    if rect(*PARTS["uFL_plug_clearance"][:4]).intersection(rect(*PARTS[CELL][:4])).area > 1e-6:
        faults.append("u.FL plug is over the cell (no height there)")
    for k, v in back.items():
        pass
    for k, v in list(back.items()) + [(CELL, PARTS[CELL])]:
        if v[6]:
            d = ant.distance(rect(*v[:4]))
            if d < 15:
                rep.append(f"  {k}: {d:.1f} mm  {'(< 5 mm)' if d < 5 else ''}")
            if d < (12 if k == CELL else 5):
                faults.append(f"antenna only {d:.1f} mm from {k} (R2.6 wants 15 mm; RF risk, P4/P6 to judge)")
    # 6. free area for chips (board back, not under the cell, not in notches/antenna)
    used = unary_union([rect(*v[:4]) for k, v in back.items()] + [frame])
    free = board_outline().difference(used).difference(bosses)
    free_big = [g for g in getattr(free, "geoms", [free]) if g.area > 6]
    free_a = sum(g.area for g in free_big)
    need = sum(CHIPS.values()) * ROUTING_FACTOR
    rep.append(f"Free board-back area (pieces > 6 mm2): {free_a:.0f} mm2; chips need "
               f"{sum(CHIPS.values()):.0f} x {ROUTING_FACTOR} = {need:.0f} mm2 (est)")
    if need > free_a:
        faults.append(f"chip area short by {need - free_a:.0f} mm2 (est) -> P1/P4 must shrink or move parts")
    # 7. cells
    cw, cl = PARTS[CELL][2], PARTS[CELL][3]
    rep.append(f"Cell slot: {cw} x {cl} x {CELL_T} mm (x, y, t, incl. PCM and swelling)")
    for n, (t, w, l, mah) in CELLS.items():
        ok = t <= CELL_T and ((w <= cw and l <= cl) or (l <= cw and w <= cl))
        rep.append(f"  {n}: {t} x {w} x {l} -> {'FITS' if ok else 'does NOT fit'}")
    # 8. z stack
    rep.append(f"Z stack {variant}: back {VARIANTS[variant]['back']} + cell {CELL_T} + gap {GAP_CELL} + "
               f"parts zone {PARTS_ZONE} + "
               f"PCB {PCB_T} + gap {GAP_OLED} + OLED {OLED_T} + front {VARIANTS[variant]['front']} "
               f"= {z['T']:.2f} mm")
    wb = z["z_front_in"] - z["z_pcb_front"] + VARIANTS[variant]["front"] - WHEEL_DISH
    rep.append(f"Solid wall over the wheel electrodes: {wb:.2f} mm (AT42QT2120 note: <= 3 mm)")
    if wb > 3.0 + 1e-6:
        faults.append(f"wheel wall {wb:.2f} mm > 3 mm (touch test must prove it)")
    return rep, faults, z

if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else "."
    write_outline(folder)
    lines = []
    for v in VARIANTS:
        p = VARIANTS[v]
        rep, faults, z = packer(v)
        W, L = CAV_W + 2 * p["wall"], CAV_L + 2 * p["wall"]
        lines += [f"== {v}: outer {W:.1f} x {L:.1f} x {z['T']:.2f} mm, "
                  f"{W * L * z['T'] / 1000:.1f} cm3 (box, est)"] + rep
        lines += ["FAULTS:"] + [f"  - {f}" for f in faults] if faults else ["FAULTS: none"]
        lines.append("")
    txt = "\n".join(lines)
    print(txt)
    with open(f"{folder}/packer-report.txt", "w") as f:
        f.write("Mote P2 packer check (layout.py). All values est.\n\n" + txt)
