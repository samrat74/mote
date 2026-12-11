"""PNG views for Mote P2 (matplotlib, no display). python render.py <stl_folder> <out_folder>
Concept render. Designed for IP67, not yet tested."""
import sys, os
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import cadquery as cq
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layout as L, case as C

def tris(shape, dz=0.0):
    v, t = shape.val().tessellate(0.05, 0.3)
    v = np.array([(p.x, p.y, p.z + dz) for p in v])
    return v[np.array(t)]

def view(parts, elev, azim, title, fn, colours):
    fig = plt.figure(figsize=(6, 7), dpi=130)
    ax = fig.add_subplot(projection="3d")
    light = np.array([0.3, -0.5, 0.8]); light /= np.linalg.norm(light)
    for (tr, col) in zip(parts, colours):
        n = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0])
        n /= (np.linalg.norm(n, axis=1)[:, None] + 1e-12)
        sh = 0.45 + 0.55 * np.abs(n @ light)
        fc = np.clip(np.array(col[:3])[None, :] * sh[:, None], 0, 1)
        pc = Poly3DCollection(tr, facecolors=fc, edgecolor="none")
        ax.add_collection3d(pc)
    allv = np.concatenate([p.reshape(-1, 3) for p in parts])
    mn, mx = allv.min(0), allv.max(0); c = (mn + mx) / 2; r = (mx - mn).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev, azim); ax.set_axis_off()
    ax.set_title(title + "\nConcept render. Designed for IP67, not yet tested.", fontsize=8)
    fig.savefig(fn, bbox_inches="tight"); plt.close(fig)

def board_png(fn):
    fig, ax = plt.subplots(figsize=(6, 8.5), dpi=130)
    b = L.board_outline()
    x, y = b.exterior.xy; ax.fill(x, y, color="#2e6b3a", alpha=0.35); ax.plot(x, y, "k", lw=1)
    for i in b.interiors:
        x, y = i.xy; ax.fill(x, y, color="white"); ax.plot(x, y, "k", lw=0.8)
    for k, v in L.PARTS.items():
        x0, y0, w, l, side = v[:5]
        col = {"B": "tab:blue", "F": "tab:red", "L": "tab:orange", "W": "tab:purple"}[side]
        ax.add_patch(plt.Rectangle((x0, y0), w, l, fill=False, ec=col, lw=1.2,
                                   ls="--" if side == "L" else "-"))
        ax.text(x0 + 0.4, y0 + 0.4, k.replace("_", " "), fontsize=5, color=col)
    ax.add_patch(plt.Circle(L.WHEEL_C, L.WHEEL_D / 2, fill=False, ec="tab:red"))
    ax.add_patch(plt.Rectangle((L.OLED["x0"], L.OLED["y0"]), L.OLED["w"], L.OLED["l"], fill=False, ec="tab:red", ls=":"))
    for s in L.SCREWS:
        ax.add_patch(plt.Circle(s, L.BOSS_R, color="grey"))
    hx, hy = L.HATCH["c"]
    ax.add_patch(plt.Rectangle((hx - L.HATCH["w"] / 2, hy - L.HATCH["l"] / 2), L.HATCH["w"], L.HATCH["l"],
                               fill=False, ec="purple", lw=1.5))
    ax.text(hx - 7, hy + 5, "microSD hatch (lid)", fontsize=5, color="purple")
    ax.set_aspect("equal"); ax.set_xlim(-1, L.CAV_W + 1); ax.set_ylim(-1, L.CAV_L + 1)
    ax.set_title("Mote board outline + parts (cavity frame, seen from the FRONT)\n"
                 "blue = board back, red = front, orange dashed = cell on the lid, purple = on the wall", fontsize=7)
    fig.savefig(fn, bbox_inches="tight"); plt.close(fig)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    board_png(f"{out}/board_layout.png")
    for v in L.VARIANTS:
        parts, (ow, ol, T) = C.build(v)
        tub, lid, hat = tris(parts["front_tub"]), tris(parts["back_lid"]), tris(parts["hatch"])
        green, grey, dark = (0.55, 0.85, 0.55), (0.6, 0.6, 0.62), (0.3, 0.3, 0.32)
        view([tub], 90, -90, f"{v} front ({ow:.1f} x {ol:.1f} x {T:.2f} mm)", f"{out}/{v}_front.png", [green])
        view([lid, hat], -90, -90, f"{v} back (lid + microSD hatch)", f"{out}/{v}_back.png", [grey, dark])
        exp = [tris(parts["front_tub"], 12), tris(parts["back_lid"]), tris(parts["hatch"], -6)]
        view(exp, 25, -60, f"{v} exploded", f"{out}/{v}_exploded.png", [green, grey, dark])
        view([tris(parts["front_tub"])], -90, -90, f"{v} tub inside (rim, groove, bosses)", f"{out}/{v}_tub_inside.png", [green])
        print("rendered", v)
