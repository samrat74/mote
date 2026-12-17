"""Mote case P2: parametric CadQuery model. Concept. Designed for IP67, not yet tested.

python case.py [out_folder]  ->  per variant: <v>_front_tub, <v>_connector_saddle, <v>_oled_spacer, <v>_back_lid, <v>_hatch,
<v>_assembly (.step), STL parts, and PNG views (render.py).
Frame: cavity frame of layout.py (x, y) and z = 0 at the outer BACK face, z+ to the front.
"""
import sys, os
import cadquery as cq
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout as L

R_CAV = 1.5           # cavity corner radius (inside)
PAD_H = 1.0           # lid corner pads (screw head room)
LENS = 31.0           # OLED lens (0.5 mm PC) recess size
APERTURE = 28.0       # OLED window opening (active 26.86)
SKIN_CKEY = 0.8       # flexible skin over the centre-key dome
SKIN_ALS = 0.4        # thin skin over the light sensor
GROOVE = {1.0: (1.35, 0.75), 1.5: (2.0, 1.1)}   # cord -> groove width, depth

def slab(w, l, r, z0, h, cx, cy):
    s = cq.Workplane("XY").workplane(offset=z0).center(cx, cy).rect(w, l).extrude(h)
    return s.edges("|Z").fillet(min(r, w / 2 - 0.01, l / 2 - 0.01)) if r > 0 else s

def cyl(x, y, z0, h, d):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(h)

def box3(x0, y0, z0, w, l, h):
    return cq.Workplane("XY").box(w, l, h, centered=False).translate((x0, y0, z0))

def build(v):
    p = L.VARIANTS[v]
    z = L.zstack(v)
    W, Lg, wall, T = L.CAV_W, L.CAV_L, p["wall"], z["T"]
    cx, cy = W / 2, Lg / 2
    ow, ol = W + 2 * wall, Lg + 2 * wall
    back, front = p["back"], p["front"]
    a1 = v.startswith("A1")

    # ------------------------------------------------ front tub
    tub = slab(ow, ol, p["r_out"], back, T - back, cx, cy)
    tub = tub.cut(slab(W, Lg, R_CAV, back - 0.01, z["z_front_in"] - back + 0.01, cx, cy))
    # corner bosses (from the lid pads up to the front wall) with screw holes
    hole_d, hole_h = (2.0, 3.0) if a1 else (1.1, 4.0)
    for (sx, sy) in L.SCREWS:
        tub = tub.union(cyl(sx, sy, back + PAD_H, z["z_front_in"] - back - PAD_H + 0.01, 2 * L.BOSS_R))
        tub = tub.cut(cyl(sx, sy, back + PAD_H - 0.01, hole_h, hole_d))
    # solid block over the wheel (front wall to board front, open for the OLED flex) + outside dish
    # + centre-key flex pocket and nub
    wx, wy = L.WHEEL_C
    fx, fy, fw_, _ = L.FPC_SLOT
    block = cyl(wx, wy, z["z_pcb_front"], z["z_front_in"] - z["z_pcb_front"] + 0.01, L.WHEEL_D + 4.0)
    tub = tub.union(block.cut(box3(fx - 1, fy, 0, fw_ + 2, 5, T)))
    zw = T - L.WHEEL_DISH                         # outside face over the wheel
    tub = tub.cut(cyl(wx, wy, zw, L.WHEEL_DISH + 0.01, L.WHEEL_D))
    tub = tub.cut(cyl(wx, wy, z["z_pcb_front"] - 0.01, zw - SKIN_CKEY - z["z_pcb_front"] + 0.01, L.CKEY_D))
    nub_bot = z["z_pcb_front"] + 0.6 + 0.1        # snap dome 0.6 mm + 0.1 gap
    tub = tub.union(cyl(wx, wy, nub_bot, zw - SKIN_CKEY - nub_bot + 0.01, 1.5))
    # wheel touch ring: 0.3 mm shallow recess on the outside (finger guide)
    ring = cyl(wx, wy, zw - 0.3, 0.31, L.WHEEL_D).cut(cyl(wx, wy, zw - 0.31, 0.33, L.CKEY_D + 3.0))
    tub = tub.cut(ring)
    # OLED window: aperture + lens recess
    ox, oy = L.OLED_C
    tub = tub.cut(slab(APERTURE, APERTURE, 1.0, z["z_front_in"] - 0.01, front + 0.02, ox, oy))
    lens_d = 0.6 if a1 else 0.5
    tub = tub.cut(slab(LENS, LENS, 1.5, T - lens_d, lens_d + 0.01, ox, oy))
    # light sensor thin skin
    tub = tub.cut(cyl(*L.ALS_WINDOW, z["z_front_in"] - 0.01, front - SKIN_ALS + 0.01, 2.2))
    # seal groove in the rim face (z = back), centred in the rim
    gw, gd = GROOVE[p["cord"]]
    gc = wall / 2
    outer_g = slab(W + 2 * (gc + gw / 2), Lg + 2 * (gc + gw / 2), R_CAV + gc + gw / 2, back - 0.01, gd + 0.01, cx, cy)
    inner_g = slab(W + 2 * (gc - gw / 2), Lg + 2 * (gc - gw / 2), R_CAV + gc - gw / 2, back - 0.02, gd + 0.03, cx, cy)
    tub = tub.cut(outer_g.cut(inner_g))
    # side-push keys (E26, left wall): O-ring sealed plunger bores (plunger = separate part)
    K = L.KEY
    zk = z["z_pcb_back"] - K["z_below_board"]
    for k in ("side_key_1", "side_key_2", "side_key_3"):
        _, y0, _, l = L.PARTS[k][:4]
        tub = tub.cut(cq.Workplane("YZ").workplane(offset=-wall - 0.1).center(y0 + l / 2, zk)
                      .circle(K["bore"] / 2).extrude(wall + 0.2))
        tub = tub.cut(cq.Workplane("YZ").workplane(offset=-0.5).center(y0 + l / 2, zk)
                      .circle(1.6).extrude(0.6))                  # inner counterbore for the plunger flange
    # right wall (x > W): USB-C and jack, bores from the vendor assembly pages (UJ20 p4, SJ-3552B p3)
    edge, far = W - L.BOARD_INSET, W + wall + 0.1
    def bore(n, x0, x1, *size):
        w = cq.Workplane("YZ").workplane(offset=x0).center(n["y"], z["z_pcb_back"] - n["dz"])
        if len(size) == 3:                          # rounded rectangle: w, h, corner radius
            return w.rect(*size[:2]).extrude(x1 - x0).edges("|X").fillet(size[2])
        return (w.slot2D(*size) if len(size) == 2 else w.circle(size[0] / 2)).extrude(x1 - x0)
    U, J = L.USB_NOSE, L.JACK_NOSE
    ut, jt = edge + U["tip"], edge + J["tip"]
    if L.USB4730:   # drawing p2 panel: gasket pocket (1.5 gasket squeezed to 1.0 on the flange, 0.40 past the edge), 0.9 lip, plug body
        lip = edge + 1.40
        tub = tub.cut(bore(U, W - 0.1, edge + 0.5, 10.4, 5.1, 0.5))   # shell flange
        tub = tub.cut(bore(U, W - 0.1, lip, 10.9, 5.25, 1.6)).cut(bore(U, lip - 0.1, far, 9.14, 3.36, 1.43))
        tub = tub.cut(bore(U, lip + 0.9, far, 13.0, 7.0, 3.0))
    else:
        tub = tub.cut(bore(U, W - 0.1, ut - 1.3, 10.3, 4.5)).cut(bore(U, W - 0.1, ut, 9.72, 3.92)).cut(bore(U, ut - 0.1, far, 8.9, 3.1))
    tub = tub.cut(bore(J, W - 0.1, jt - 0.95, 6.03)).cut(bore(J, jt - 1.0, far, 5.2))
    if jt < far - 0.1:                              # thick wall: let the plug body reach the jack
        tub = tub.cut(bore(J, jt, far, 9.0))
    # sealed mic channel (CR-P4-3): block in the front zone, pressed on the board front by a
    # 0.5 mm die-cut silicone ring around the bottom-port hole; channel to the left wall; Gore GAW348 outside
    mx, my = L.MIC_HOLE
    bx, by, bw, bl = L.MIC_BLOCK
    zb0 = z["z_pcb_front"] + 0.5
    tub = tub.union(box3(bx - 0.01, by, zb0, bw + 0.01, bl, z["z_front_in"] - zb0 + 0.01))
    zc = (zb0 + z["z_front_in"]) / 2
    tub = tub.cut(cyl(mx, my, zb0 - 0.01, zc - zb0 + 0.4, 1.0))
    tub = tub.cut(cq.Workplane("YZ").workplane(offset=-wall - 0.1).center(my, zc).circle(0.4).extrude(wall + mx + 0.1))
    tub = tub.cut(cq.Workplane("YZ").workplane(offset=-wall - 0.01).center(my, zc).circle(1.65).extrude(0.31))
    tub = tub.cut(cq.Workplane("XY").workplane(offset=zb0 - 0.01).center(mx, my)
                  .circle(1.8).circle(0.9).extrude(0.21))          # locating groove for the silicone ring
    # FPC antenna pocket (E24, rev 3c Molex 206994-0100): 0.3 mm deep in the bottom wall inner face
    ax, _, aw, _ = L.PARTS["fpc_antenna_2G4"][:4]
    az0 = back + 0.1 + (L.ANT_Z[0] - 1.1)
    tub = tub.cut(box3(ax - 0.25, -0.3, az0, aw + 0.5, 0.31, (L.ANT_Z[1] - L.ANT_Z[0]) + 0.4))

    # right-wall saddle: the noses stick 2-3 mm into the wall, so a closed wall would stop the board going in.
    # Push the saddle on the noses, lower it in with the board, bond the stepped joint. Rim and groove stay flush.
    y0, y1, up = L.SADDLE
    def saddle(g):                                  # g = joint gap per side
        s = box3(W - 0.5, y0 + g, 0, wall / 2 + 0.5, y1 - y0 - 2 * g, z["z_pcb_back"] + up - g)
        return s.union(box3(W + wall / 2, y0 - 1 + g, 0, wall / 2 + 1, y1 - y0 + 2 - 2 * g, z["z_pcb_back"] + up + 0.6 - g))
    sad, tub = tub.intersect(saddle(0.08)), tub.cut(saddle(0.0))
    # OLED spacer frame (bonded under the panel), open for the jack, the flex and the light sensor
    sp_h = L.GAP_OLED - 0.1
    O = L.OLED
    spacer = box3(O["x0"], O["y0"], z["z_pcb_front"], O["w"], O["l"], sp_h)
    spacer = spacer.cut(box3(O["x0"] + 3, O["y0"] + 3, 0, O["w"] - 6, O["l"] - 6, T))
    for b in ((34.0, 39.0, 10, 10), (fx - 1, O["y0"] - 1, fw_ + 2, 5), (38.0, 68.0, 5, 5)):
        spacer = spacer.cut(box3(b[0], b[1], 0, b[2], b[3], T))

    # ------------------------------------------------ back lid
    lid = slab(ow, ol, p["r_out"], 0, back, cx, cy)
    for (sx, sy) in L.SCREWS:
        lid = lid.union(cyl(sx, sy, back - 0.01, PAD_H + 0.01, 2 * L.BOSS_R))
        lid = lid.cut(cyl(sx, sy, -0.01, back + PAD_H + 0.02, 1.6))      # M1.4 clearance
        lid = lid.cut(cyl(sx, sy, -0.01, 0.5 + 0.9 + 0.01, 2.8))         # head counterbore
        lid = lid.cut(cyl(sx, sy, -0.01, 0.5 + 0.01, 4.0))               # 0.5 mm PC cover recess
    # microSD hatch: frame (inside), pocket (outside), opening, groove in the ledge, screw, hook slot
    H = L.HATCH
    hx, hy = H["c"]
    fw, fl = H["w"] + 2 * H["ledge"] + 0.8, H["l"] + 2 * H["ledge"] + 0.8
    lid = lid.union(slab(fw, fl, 1.5, back - 0.01, H["frame_h"] + 0.01, hx, hy))
    lid = lid.cut(slab(H["w"], H["l"], 1.0, -0.01, back + H["frame_h"] + 0.02, hx, hy))
    pw, pl = H["w"] + 2 * H["ledge"], H["l"] + 2 * H["ledge"]
    lid = lid.cut(slab(pw, pl, 1.5, -0.01, H["hatch_t"] + 0.01, hx, hy))
    gw2, gd2 = GROOVE[1.0]
    go = slab(H["w"] + 2 * (1.0 + gw2 / 2), H["l"] + 2 * (1.0 + gw2 / 2), 1.0 + 1.0 + gw2 / 2, H["hatch_t"] - 0.01, gd2 + 0.01, hx, hy)
    gi = slab(H["w"] + 2 * (1.0 - gw2 / 2), H["l"] + 2 * (1.0 - gw2 / 2), 1.0 + 1.0 - gw2 / 2, H["hatch_t"] - 0.02, gd2 + 0.03, hx, hy)
    lid = lid.cut(go.cut(gi))
    hs_x = hx + H["screw_dx"]
    lid = lid.union(cyl(hs_x, hy, back - 0.01, H["frame_h"] + 0.01, 3.2))
    lid = lid.cut(cyl(hs_x, hy, H["hatch_t"] - 0.01, back + H["frame_h"] - H["hatch_t"] + 0.02, 1.1))
    lid = lid.cut(slab(3.5, pl, 0.5, -0.01, H["hatch_t"] + 0.01, hs_x, hy))  # pocket ear for the screw
    # hook slot under the +x pocket edge
    lid = lid.cut(box3(hx + pw / 2 - 0.01, hy - 3.0, H["hatch_t"] - 0.71, 1.2, 6.0, 0.72))
    # speaker grille (7 holes, Gore GAW334 inside)
    spx, spy, spw, spl = L.PARTS["speaker_1511"][:4]
    gx, gy = spx + spw / 2, spy + spl / 2
    pts = [(gx, gy)] + [(gx + 1.4 * __import__("math").cos(i * 1.0472), gy + 1.4 * __import__("math").sin(i * 1.0472)) for i in range(6)]
    lid = lid.cut(cq.Workplane("XY").workplane(offset=-0.01).pushPoints(pts).circle(0.5).extrude(back + 0.02))
    # cell locating ribs (0.8 mm tall) at the two short ends of the cell slot
    cx0, cy0, cw, cl = L.PARTS[L.CELL][:4]
    for yy in (cy0 - 0.8, cy0 + cl):                 # end ribs
        if yy + 0.8 <= L.CAV_L:
            lid = lid.union(box3(cx0 + 4, yy, back - 0.01, cw - 8, 0.8, 0.81))
    for xx in (cx0 - 0.8, cx0 + cw):                 # side ribs
        lid = lid.union(box3(xx, cy0 + 8, back - 0.01, 0.8, cl - 16, 0.81))

    # coax clips (u.FL lead to the FPC antenna) on the lid, right strip
    for yy in (40.0, 22.0, 6.0):
        for dx in (-1.25, 0.55):
            lid = lid.union(box3(43.5 + dx, yy, back - 0.01, 0.7, 2.0, 1.4))
    # ------------------------------------------------ hatch plate
    hatch = slab(pw - 0.2, pl - 0.2, 1.4, 0, H["hatch_t"], hx, hy)
    hatch = hatch.union(slab(3.3, pl - 0.2, 0.5, 0, H["hatch_t"], hs_x, hy))
    hatch = hatch.union(box3(hx + (pw - 0.2) / 2 - 0.01, hy - 2.8, H["hatch_t"] - 0.6, 1.1, 5.6, 0.6))  # hook
    hatch = hatch.cut(cyl(hs_x, hy, -0.01, H["hatch_t"] + 0.02, 1.6))
    hatch = hatch.cut(cyl(hs_x, hy, -0.01, 0.6, 2.8))
    hatch = hatch.cut(box3(hx + pw / 2 - 3.3, hy - 3, -0.01, 0.8, 6, 0.31))   # nail notch
    # key plungers (one per key): shaft through the bore, O-ring groove, inner flange
    plungers = {}
    for n, k in enumerate(("side_key_1", "side_key_2", "side_key_3"), 1):
        _, y0, _, l = L.PARTS[k][:4]
        x_out, x_in = -wall - 0.3, K["actuator_x"] - 0.15
        pl = cq.Workplane("YZ").workplane(offset=x_out).center(y0 + l / 2, zk).circle(K["bore"] / 2 - 0.05).extrude(x_in - x_out)
        pl = pl.union(cq.Workplane("YZ").workplane(offset=-0.45).center(y0 + l / 2, zk).circle(1.5).extrude(0.3))
        gx = -wall / 2 - 0.3
        ring = (cq.Workplane("YZ").workplane(offset=gx).center(y0 + l / 2, zk).circle(K["bore"] / 2)
                .circle(0.8).extrude(0.6))
        plungers[f"key_plunger_{n}"] = pl.cut(ring)
    return dict(front_tub=tub, connector_saddle=sad, oled_spacer=spacer, back_lid=lid, hatch=hatch, **plungers), (ow, ol, T)

def export(out="."):
    os.makedirs(out, exist_ok=True)
    sizes = {}
    for v in L.VARIANTS:
        parts, size = build(v)
        sizes[v] = size
        asm = cq.Assembly(name=f"mote_{v}")
        colours = dict(front_tub=(0.6, 0.8, 0.6, 0.6), back_lid=(0.5, 0.5, 0.5, 1), hatch=(0.3, 0.3, 0.3, 1))
        for n, s in parts.items():
            cq.exporters.export(s, f"{out}/{v}_{n}.stl", tolerance=0.02, angularTolerance=0.1)
            cq.exporters.export(s, f"{out}/{v}_{n}.step")
            asm.add(s, name=n, color=cq.Color(*colours.get(n, (0.2, 0.2, 0.2, 1))))
        asm.save(f"{out}/{v}_assembly.step")
        print(v, "outer %.1f x %.1f x %.2f mm" % size)
    return sizes

if __name__ == "__main__":
    export(sys.argv[1] if len(sys.argv) > 1 else ".")
