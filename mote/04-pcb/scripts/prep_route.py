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
# keyhole outline (board minus wheel circle): a zone with a hole crashes KiCad 7 on load
R1 = WR + 0.5; a0 = math.asin(0.05 / R1)
arc = [(WX + R1 * math.cos(-math.pi / 2 - a0 - (2 * math.pi - 2 * a0) * i / 96), WY + R1 * math.sin(-math.pi / 2 - a0 - (2 * math.pi - 2 * a0) * i / 96)) for i in range(97)]
key = [(0, 0), (WX - 0.05, 0)] + arc + [(WX + 0.05, 0), (46.6, 0), (46.6, 72), (0, 72)]
zone(pcbnew.In1_Cu, key, "GND")                              # solid GND
zone(pcbnew.In1_Cu, wheel, "GND", hatch=True, prio=1)       # hatched GND under the electrodes
zone(pcbnew.F_Cu, circle_pts(WX, WY, WR + 1.0), keepout="tracks")   # only electrodes on the front in the wheel
zone(pcbnew.F_Cu, circle_pts(4.6, 7.6, 1.8), keepout="tracks pour vias")  # CR-P2-6: mic silicone-ring seat, no front copper

# Hand-placed (locked) vias: wheel electrodes, centre key, dome legs. A via in an electrode or a dome
# pad is not a solder joint (no paste, tented), so this is not via-in-pad in the assembly sense.
def via(x, y, net, d=0.45, drill=0.2):
    v = pcbnew.PCB_VIA(b); v.SetPosition(kp(x, y)); v.SetWidth(mm(d)); v.SetDrill(mm(drill))
    v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetNet(b.FindNet(net)); v.SetLocked(True); b.Add(v)
for ref in ("E1", "SW1"):
    for p in b.FindFootprintByReference(ref).Pads():
        c = p.GetPosition(); x, y = pcbnew.ToMM(c.x) - OX, OY + H - pcbnew.ToMM(c.y)
        via(x, y, p.GetNetname())

# Net classes: KiCad 7 Python crashes when it makes NETCLASS objects, so the classes go into the DSN
# file (Freerouting reads them) by fix_dsn() below.
POWER = ["VBUS", "SYS", "VBAT", "+3V3", "GND", "SPK_P", "SPK_M", "+13V_OLED", "BOOST_SW", "BUCK_SW", "AVDD_3V3", "+1V8_CODEC"]
USB = ["USB_DP", "USB_DN", "USB_C_DP", "USB_C_DN"]
print("export", pcbnew.ExportSpecctraDSN(b, DSN))   # before the electrode zones: Freerouting may put vias in the ring
import json, os
E = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib", "wheel_electrodes.json")))["electrodes"]
for k, poly in E.items():
    z = zone(pcbnew.F_Cu, [(WX + x, WY - y) for x, y in poly], f"WHEEL_{int(k) - 1}", prio=3)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetMinThickness(mm(0.2))
b.Save(OUT)

from dsnfix import fix_dsn
fix_dsn(DSN)
