#!/usr/bin/env python3
"""Fill zones, save, then Gerbers + drill (zip), layer PNGs, STEP (board + any 3D models found). Run: export.py board.kicad_pcb outdir"""
import sys, os, subprocess, zipfile, glob, pcbnew
BRD, OD = sys.argv[1:3]; os.makedirs(OD, exist_ok=True)
b = pcbnew.LoadBoard(BRD); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(BRD)
g = os.path.join(OD, "gerber"); os.makedirs(g, exist_ok=True)
for f in glob.glob(g + "/*"): os.remove(f)
L = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
def run(*a): r = subprocess.run(a, capture_output=True, text=True); print(" ".join(a[:4]), "->", r.returncode, (r.stderr or "")[-200:].strip())
run("kicad-cli", "pcb", "export", "gerbers", "--layers", L, "--subtract-soldermask", "--no-x2", "-o", g + "/", BRD)
run("kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2", "-o", g + "/", BRD)
with zipfile.ZipFile(os.path.join(OD, "mote_gerbers_jlcpcb.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(g)): z.write(os.path.join(g, f), f)
print("gerber files", len(os.listdir(g)))
p = os.path.join(OD, "layers"); os.makedirs(p, exist_ok=True)
for lay in ("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"):
    svg = os.path.join(p, lay.replace(".", "_") + ".svg")
    run("kicad-cli", "pcb", "export", "svg", "--layers", lay + ",Edge.Cuts", "--page-size-mode", "2", "--exclude-drawing-sheet", "--black-and-white", "-o", svg, BRD)
    subprocess.run(["convert", "-density", "1000", "-background", "white", "-flatten", svg, svg[:-4] + ".png"]); os.remove(svg)
run("kicad-cli", "pcb", "export", "step", "--subst-models", "--force", "-o", os.path.join(OD, "mote_pcb.step"), BRD)
