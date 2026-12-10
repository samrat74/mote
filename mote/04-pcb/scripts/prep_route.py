#!/usr/bin/env python3
"""P4 step 6a: add planes, keep-outs and net classes, then export Specctra DSN for Freerouting.
Run: python3 prep_route.py in.kicad_pcb out.kicad_pcb out.dsn
Layers: F.Cu signals (no tracks inside the wheel), In1.Cu GND plane (hatched under the wheel),
In2.Cu signals (+3V3 pour added after routing), B.Cu parts + signals."""
import sys, math, pcbnew
IN, OUT, DSN = sys.argv[1:4]
mm = pcbnew.FromMM; OX, OY, H = 100.0, 100.0, 72.0
def kp(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + H - y))
b = pcbnew.LoadBoard(IN)
WX, WY, WR = 23.3, 18.3, 17.0

def circle_pts(cx, cy, r, n=64): return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
def zone(layer, pts, net=None, hatch=False, keepout=None, prio=0, holes=()):
    z = pcbnew.ZONE(b); z.SetLayer(layer)
    sps = z.Outline(); sps.NewOutline()     # edit in place (SetOutline with a Python object crashes on save)
    for x, y in pts: sps.Append(mm(OX + x), mm(OY + H - y))
    for h in holes:
        sps.NewHole()
        for x, y in h: sps.Append(mm(OX + x), mm(OY + H - y))
    if keepout:
        z.SetIsRuleArea(True); z.SetDoNotAllowTracks("tracks" in keepout); z.SetDoNotAllowVias("vias" in keepout)
        z.SetDoNotAllowCopperPour("pour" in keepout); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    else:
        z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio)
        z.SetLocalClearance(mm(0.2)); z.SetMinThickness(mm(0.15))
        z.SetThermalReliefGap(mm(0.2)); z.SetThermalReliefSpokeWidth(mm(0.25))
        if hatch:
            z.SetFillMode(pcbnew.ZONE_FILL_MODE_HATCH_PATTERN)
            z.SetHatchThickness(mm(0.25)); z.SetHatchGap(mm(0.75))
    b.Add(z); return z

BOARD = [(0, 0), (46.6, 0), (46.6, 72), (0, 72)]           # zones are clipped by the outline
wheel = circle_pts(WX, WY, WR + 0.5)
zone(pcbnew.In1_Cu, BOARD, "GND", holes=[wheel])            # solid GND
zone(pcbnew.In1_Cu, wheel, "GND", hatch=True, prio=1)       # hatched GND under the electrodes
zone(pcbnew.F_Cu, circle_pts(WX, WY, WR + 1.0), keepout="tracks pour")   # only electrodes on the front in the wheel

# Net classes: KiCad 7 Python crashes when it makes NETCLASS objects, so the classes go into the DSN
# file (Freerouting reads them) by fix_dsn() below.
POWER = ["VBUS", "SYS", "VBAT", "+3V3", "GND", "SPK_P", "SPK_M", "+13V_OLED", "BOOST_SW", "BUCK_SW", "AVDD_3V3", "+1V8_CODEC"]
USB = ["USB_DP", "USB_DN", "USB_C_DP", "USB_C_DN"]
b.Save(OUT)
print("export", pcbnew.ExportSpecctraDSN(b, DSN))

def fix_dsn(path):
    import re
    t = open(path).read()
    names = set(re.findall(r'\(net "?([^"\s)]+)"?', t))
    def cls(name, nets, width, clr):
        nets = [n for n in nets if n in names]
        q = " ".join(f'"{n}"' if not re.match(r'^[A-Za-z0-9_]+$', n) else n for n in nets)
        return (f'    (class {name} {q}\n      (circuit (use_via "Via[0-3]_500:250_um"))\n'
                f'      (rule (width {width * 1000:.0f}) (clearance {clr * 1000:.0f}))\n    )\n')
    for n in POWER + USB:  # take the nets out of kicad_default
        t = re.sub(r'(\(class kicad_default[^()]*?)\s"?' + re.escape(n) + r'"?(?=[\s)])', r'\1', t, count=1, flags=re.S)
    add = cls("Power", POWER, 0.3, 0.12) + cls("USB", USB, 0.2, 0.15)
    i = t.index("    (class kicad_default")
    t = t[:i] + add + t[i:]
    if "Via[0-3]_500:250_um" not in t:
        j = t.index("(padstack")
        t = t[:j] + ('(padstack "Via[0-3]_500:250_um"\n      (shape (circle F.Cu 500 0 0))\n      (shape (circle In1.Cu 500 0 0))\n'
                     '      (shape (circle In2.Cu 500 0 0))\n      (shape (circle B.Cu 500 0 0))\n      (attach off)\n    )\n    ') + t[j:]
        t = t.replace("(via ", '(via "Via[0-3]_500:250_um" ', 1)
    # In1 = GND plane only; front wheel: no wires (vias allowed, the electrodes are tented)
    t = re.sub(r'(\(layer In1\.Cu\s*\(type )signal', r'\1power', t, count=1)
    import math as m_
    pts = " ".join(f"{(OX + WX + (WR + 0.8) * m_.cos(2 * m_.pi * i / 48)) * 1000:.0f} {-(OY + H - WY - (WR + 0.8) * m_.sin(2 * m_.pi * i / 48)) * 1000:.0f}" for i in range(48))
    k = t.index("    (keepout")
    t = t[:k] + f'    (wire_keepout "wheel" (polygon F.Cu 0 {pts}))\n' + t[k:]
    open(path, "w").write(t)
fix_dsn(DSN)
