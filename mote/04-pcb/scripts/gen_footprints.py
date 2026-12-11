#!/usr/bin/env python3
"""P4: make the 13 Mote:* footprints (KiCad 7/9 .kicad_mod).
Run: python3 gen_footprints.py <KiCad footprint dir> <out Mote.pretty>
'copy' footprints are KiCad library footprints with the same land, renamed.
'est' footprints are drawn from the data-sheet numbers that P4 could read: P6 must check
them against the vendor drawing (or the vendor KiCad file) before an order.
"""
import math, re, sys, os
KI, OUT = sys.argv[1], sys.argv[2]

def copy(src, name, note):
    s = open(os.path.join(KI, src)).read()
    old = re.search(r'\(footprint "?([^"\s]+)"?', s).group(1)
    s = re.sub(r'\(footprint "?' + re.escape(old) + '"?', f'(footprint "{name}"', s, count=1)
    s = re.sub(r'\(descr "[^"]*"', f'(descr "{note} - copy of KiCad lib {old}."', s, count=1)
    s = s.replace(f'"{old}"', f'"{name}"').replace(f' {old})', f' "{name}")')
    open(os.path.join(OUT, name + ".kicad_mod"), "w").write(s)

def pad(num, x, y, w, h, shape="roundrect", layers='"F.Cu" "F.Paste" "F.Mask"', extra=""):
    rr = " (roundrect_rratio 0.25)" if shape == "roundrect" else ""
    return f'  (pad "{num}" smd {shape} (at {x:.4f} {y:.4f}) (size {w:.4f} {h:.4f}) (layers {layers}){rr}{extra})\n'

def rect(layer, x0, y0, x1, y1, w=0.05):
    return f'  (fp_rect (start {x0:.3f} {y0:.3f}) (end {x1:.3f} {y1:.3f}) (stroke (width {w}) (type solid)) (fill none) (layer "{layer}"))\n'

def write(name, descr, body, bx, by, attr="smd", crt=True):
    s = f'(footprint "{name}" (version 20221018) (generator mote_p4)\n  (layer "F.Cu")\n  (descr "{descr}")\n  (attr {attr})\n'
    s += f'  (fp_text reference "REF**" (at 0 {-by/2-0.8:.2f}) (layer "F.SilkS") (effects (font (size 0.6 0.6) (thickness 0.1))))\n'
    s += f'  (fp_text value "{name}" (at 0 {by/2+0.8:.2f}) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))\n'
    s += rect("F.Fab", -bx/2, -by/2, bx/2, by/2, 0.1)
    if crt: s += rect("F.CrtYd", -bx/2-0.25, -by/2-0.25, bx/2+0.25, by/2+0.25)
    s += body + ")\n"
    open(os.path.join(OUT, name + ".kicad_mod"), "w").write(s)

# ---- copies (same land as KiCad library parts) ----
copy("Package_DFN_QFN.pretty/TDFN-14-1EP_3x3mm_P0.4mm_EP1.78x2.35mm.kicad_mod", "Maxim_TDFN-14-1EP_3x3mm_P0.4mm",
     "MAX17260 TDFN-14 T1433, Maxim land")
copy("Package_SON.pretty/VSON-8_1.5x2mm_P0.5mm.kicad_mod", "TI_VSON-8_1.5x2mm_DLC",
     "TPS62840 DLC VSON-8 1.5x2 P0.5. CHECK pin 1 corner and land vs TI DLC0008A")
copy("Package_BGA.pretty/Texas_DSBGA-6_0.855x1.255mm_Layout2x3_P0.4mm_LevelB.kicad_mod", "TI_DSBGA-6_0.8x1.2mm_YFF",
     "TPS61046 YFF DSBGA-6 P0.4. Standard PCBA; no via in pad")
copy("Sensor_Audio.pretty/Infineon_PG-LLGA-5-1.kicad_mod", "Infineon_LLGA-5_4x3mm",
     "IM72D128 4x3 LLGA-5. Sound port on the PCB side? CHECK IM72D128 drawing (bottom-port needs a board hole)")
copy("Button_Switch_SMD.pretty/SW_Push_1P1T_NO_CK_KSC6xxJ.kicad_mod", "CK_KSC3_IP67",
     "C&K KSC3 6.2x6.2 J-bend, same body as KSC6 (est)")
copy("Button_Switch_SMD.pretty/SW_Push_1P1T_NO_CK_KMR2.kicad_mod", "CK_KMR7_IP67",
     "C&K KMR7 4.6x2.8 IP67 (est from KMR2 land; KMR7 has no ground pin)")
copy("Connector_USB.pretty/USB_C_Receptacle_HCTL_HC-TYPE-C-16P-01A.kicad_mod", "SameSky_UJ20-C-H-G-MSMT-P16-67",
     "UJ20 IP67 mid-mount USB-C 16P (est: standard 16P signal land; mid-mount board notch and shell tabs MUST be checked vs Same Sky drawing)")

# ---- WSON-10 DLH (TI DLH0010A: 2.2 x 2.0, P0.4, b 0.2, L 0.3, EP ~1.5 x 0.9) ----
b = ""
for i in range(5):
    y = -0.8 + 0.4 * i
    b += pad(i + 1, -0.9, y, 0.5, 0.2)          # pins 1-5 left, top to bottom
    b += pad(10 - i, 0.9, y, 0.5, 0.2)          # pins 10-6 right
b += pad(11, 0, 0, 0.9, 1.5, "rect", '"F.Cu" "F.Mask"')
b += pad(11, 0, -0.38, 0.7, 0.6, "rect", '"F.Paste"') + pad(11, 0, 0.38, 0.7, 0.6, "rect", '"F.Paste"')
b += '  (fp_circle (center -1.25 -1.15) (end -1.15 -1.15) (stroke (width 0.1) (type solid)) (fill solid) (layer "F.SilkS"))\n'
write("TI_WSON-10_2.2x2mm_DLH", "BQ25186 DLH WSON-10 2.0x2.2 P0.4 (TI SLUSF69A pkg DLH0010A; est land)", b, 2.0, 2.2)

# ---- SJ-3552B-MSMT-TR-67 (est; 6 pins, mid-mount, body 14 x 6; plug opening at -x) ----
b = ""
for num, x, y in ((1, -3.5, -4.25), (4, 0.5, -4.25), (6, 4.5, -4.25), (2, 6.4, 4.25), (3, 2.0, 4.25), (5, -2.0, 4.25)):   # rev 4: pads 0.3 mm clear of the 6.2 mm notch
    b += pad(num, x, y, 1.2, 1.6)
write("SameSky_SJ-3552B-MSMT-TR-67", "Same Sky SJ-3552B-MSMT-TR-67 IP67 mid-mount jack. EST LAND: replace with vendor footprint (SnapMagic/SamacSys) before order. Board cut-out 14 x 5.2", b, 14.0, 6.0)

# ---- Hirose DM3CS-SF (est from catalog: 8 contacts P1.1 w0.7, 4 shell GND, 2 detect pads) ----
b = ""
for i in range(8):
    b += pad(i + 1, -3.85 + 1.1 * i, -5.6, 0.7, 1.4)      # card contacts #1..#8 (DAT2..DAT1)
for (x, y) in ((-6.45, -4.6), (6.45, -4.6), (-6.45, 4.6), (6.45, 4.6)):
    b += pad("SH", x, y, 1.2, 2.6)
b += pad(9, -5.3, 6.4, 1.0, 1.2) + pad(10, -3.6, 6.4, 1.0, 1.2)  # card detect switch
write("Hirose_DM3CS-SF", "Hirose DM3CS-SF hinge microSD. EST LAND from catalog numbers (P1.1, 14.1 x 13.8): CHECK vs Hirose drawing before order", b, 14.1, 13.8)

# ---- 2-pad items ----
write("Pads_2x_1.5mm", "Two 1.5 mm solder pads, 3.0 mm pitch (speaker / LRA leads)",
      pad(1, -1.5, 0, 1.5, 1.5, layers='"F.Cu" "F.Mask"') + pad(2, 1.5, 0, 1.5, 1.5, layers='"F.Cu" "F.Mask"'), 4.6, 1.8)
write("Pad_Boot_2x1mm", "BOOT test pads (short with tweezers), 1.0 x 1.0 at 1.6 mm",
      pad(1, -0.8, 0, 1.0, 1.0, layers='"F.Cu" "F.Mask"') + pad(2, 0.8, 0, 1.0, 1.0, layers='"F.Cu" "F.Mask"'), 2.8, 1.2)

# ---- 34 mm 3-channel interpolated wheel (AT42QT2120 wheel on KEY0-2, Microchip QTAN0079 style) ----
R_IN, R_OUT, GAP, TEETH = 6.0, 17.0, 0.6, 4      # inner hole for the centre key dome (11 mm + margin)
def electrode(k):
    """Polygon for electrode k (0..2): a 120 deg sector whose two side edges are zig-zags,
    so each electrode interleaves with its neighbours (interpolation)."""
    def edge(a0, sign):
        pts = []
        n = TEETH * 2
        for i in range(n + 1):
            r = R_IN + (R_OUT - R_IN) * i / n
            a = a0 + sign * (0 if i % 2 == 0 else math.radians(14))
            pts.append((r, a))
        return pts
    half = math.radians(60) - GAP / R_IN   # gap >= 0.6 mm even at the inner radius
    c = math.radians(90 + 120 * k)
    a_l, a_r = c - half, c + half
    left = edge(a_l, +1)                     # teeth into own sector on left edge ...
    right = edge(a_r, +1)                    # ... and into the neighbour on the right edge
    poly = []
    for r, a in left: poly.append((r * math.cos(a), -r * math.sin(a)))
    steps = 24
    for i in range(steps + 1):               # outer arc
        a = a_l + (a_r - a_l) * i / steps
        poly.append((R_OUT * math.cos(a), -R_OUT * math.sin(a)))
    for r, a in reversed(right): poly.append((r * math.cos(a), -r * math.sin(a)))
    for i in range(steps + 1):               # inner arc
        a = a_r - (a_r - a_l) * i / steps
        poly.append((R_IN * math.cos(a), -R_IN * math.sin(a)))
    return c, poly
# Electrodes are F.Cu ZONES (made by prep_route.py from wheel_electrodes.json), so vias of other nets can
# pass through the ring with a 0.2 mm void each (rev 4 decision: the ring is 2/3 of the lower board).
# The footprint keeps only the anchor pads (pins 1-3) and the outlines on F.Fab.
import json
b = ""; elec = {}
for k in range(3):
    c, poly = electrode(k)
    ax, ay = (R_IN + 1.0) * math.cos(c), -(R_IN + 1.0) * math.sin(c)
    elec[k + 1] = [(round(x, 3), round(y, 3)) for x, y in poly]
    b += f'  (pad "{k + 1}" smd circle (at {ax:.3f} {ay:.3f}) (size 1.0 1.0) (layers "F.Cu"))\n'
    b += "  (fp_poly (pts " + " ".join(f"(xy {x:.3f} {y:.3f})" for x, y in poly) + ') (stroke (width 0.05) (type solid)) (fill none) (layer "F.Fab"))\n'
json.dump({"note": "local coords (KiCad y down) of wheel electrode polygons, origin = wheel centre", "electrodes": elec},
          open(os.path.join(os.path.dirname(OUT.rstrip("/")), "wheel_electrodes.json"), "w"))
b += f'  (fp_circle (center 0 0) (end {R_OUT + 0.5} 0) (stroke (width 0.05) (type solid)) (fill none) (layer "F.Fab"))\n'   # no courtyard: the dome SW1 sits inside by design
b += '  (fp_text user "Under the wheel: hatched GND on In1 only (no solid copper); no other traces on F.Cu" (at 0 18.5) (layer "Cmts.User") (effects (font (size 0.5 0.5) (thickness 0.08))))\n'
write("Wheel_34mm_3ch_interpolated", "34 mm 3-channel interpolated touch wheel, F.Cu electrodes, 0.5 mm gaps, 12 mm centre hole for the key dome (est geometry, Microchip QTAN0079 rules)", b, 34.0, 34.0, crt=False)
print("footprints:", sorted(os.listdir(OUT)))

# ---- Panasonic EVP-AKE31A side-push key (IP67). Land from Panasonic catalog ANCTB22E "PWB land pattern for
# reference" (numbers read from a text copy of the drawing: est, P6 must check against the PDF page 2).
# Origin = push-plate face (board edge). Plate faces -x; body goes +x into the board.
b = ""
b += pad(1, 2.6, -0.7, 1.1, 0.65) + pad(2, 2.6, 0.7, 1.1, 0.65)          # terminals (1.4 apart), body rear
b += pad("", 1.6, -1.85, 0.95, 0.8, layers='"F.Cu" "F.Paste" "F.Mask"') + pad("", 1.6, 1.85, 0.95, 0.8, layers='"F.Cu" "F.Paste" "F.Mask"')  # bracket tabs (3.7 apart)
for yy in (-1.15, 1.15):                                                  # 2 x d0.55 locating holes, 2.3 apart
    b += f'  (pad "" np_thru_hole circle (at 0.6 {yy}) (size 0.55 0.55) (drill 0.55) (layers "*.Cu" "*.Mask"))\n'
s_ = f'(footprint "Panasonic_EVP-AKE31A" (version 20221018) (generator mote_p4)\n  (layer "F.Cu")\n'
s_ += '  (descr "Panasonic EVP-AKE31A side-push IP67 key, 3.9 x 2.9 x 1.6. Origin = push plate face at the board edge (CR-P2-5). EST land from catalog text; P6 check vs PDF.")\n  (attr smd)\n'
s_ += '  (fp_text reference "REF**" (at 1.5 -2.8) (layer "F.SilkS") (effects (font (size 0.6 0.6) (thickness 0.1))))\n'
s_ += '  (fp_text value "EVP-AKE31A" (at 1.5 2.8) (layer "F.Fab") (effects (font (size 0.6 0.6) (thickness 0.1))))\n'
s_ += rect("F.Fab", 0.0, -1.95, 2.9, 1.95, 0.1) + rect("F.CrtYd", -0.05, -2.3, 3.4, 2.3) + b + ")\n"
open(os.path.join(OUT, "Panasonic_EVP-AKE31A.kicad_mod"), "w").write(s_)

# ---- 4 mm 4-leg metal snap dome on F.Cu: centre pad 1.5 mm (pin 1), 4 leg pads on GND (pin 2) ----
b = '  (pad "1" smd circle (at 0 0) (size 1.5 1.5) (layers "F.Cu" "F.Mask"))\n'
for k in range(4):
    a = math.radians(45 + 90 * k)
    b += f'  (pad "2" smd rect (at {1.75 * math.cos(a):.3f} {1.75 * math.sin(a):.3f} {45 + 90 * k}) (size 0.8 0.6) (layers "F.Cu" "F.Mask"))\n'
b += '  (fp_circle (center 0 0) (end 2.0 0) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))\n'
write("SnapDome_4mm_4leg_FCu", "4 mm 4-leg metal snap dome on F.Cu, held by 0.1 mm tape (KEYS.md). Centre 1.5 mm, legs at r 1.75 on GND", b, 4.6, 4.6)

# ---- check-thread (C) fixes override generated files (11 Dec): copy, with the inner quotes of descr removed ----
FIXES = "/mnt/project-files/mote/06-check/fixes"
if os.path.isdir(FIXES):
    for fn in os.listdir(FIXES):
        if fn.endswith(".kicad_mod") and os.path.exists(os.path.join(OUT, fn)):
            t = open(os.path.join(FIXES, fn)).read()
            t = re.sub(r'\(descr "(.*?)"\)\n', lambda m: '(descr "' + m.group(1).replace('"', "'") + '")\n', t, count=1)
            open(os.path.join(OUT, fn), "w").write(t); print("fix from check thread:", fn)
