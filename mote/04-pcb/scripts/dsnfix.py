"""Specctra DSN post-processing shared by prep_route.py and redsn.py: net classes, via, In1 plane, wheel wire keep-out."""
OX, OY, H = 100.0, 100.0, 72.0
WX, WY, WR = 23.3, 18.3, 17.0
POWER = ["VBUS", "SYS", "VBAT", "+3V3", "GND", "SPK_P", "SPK_M", "+13V_OLED", "BOOST_SW", "BUCK_SW", "AVDD_3V3", "+1V8_CODEC"]
USB = ["USB_DP", "USB_DN", "USB_C_DP", "USB_C_DN"]
def fix_dsn(path):
    import re
    t = open(path).read()
    names = set(re.findall(r'\(net "?([^"\s)]+)"?', t))
    def cls(name, nets, width, clr):
        nets = [n for n in nets if n in names]
        q = " ".join(f'"{n}"' if not re.match(r'^[A-Za-z0-9_]+$', n) else n for n in nets)
        return (f'    (class {name} {q}\n      (circuit (use_via "Via[0-3]_450:200_um"))\n'
                f'      (rule (width {width * 1000:.0f}) (clearance {clr * 1000:.0f}))\n    )\n')
    for n in POWER + USB:  # take the nets out of kicad_default
        t = re.sub(r'(\(class kicad_default[^()]*?)\s"?' + re.escape(n) + r'"?(?=[\s)])', r'\1', t, count=1, flags=re.S)
    import os
    HI = ["VBUS", "SYS", "VBAT"]
    if os.environ.get("HI") == "1":
        for n in HI: POWER.remove(n) if n in POWER else None
        add = cls("PowerHi", HI, 0.4, 0.11) + cls("Power", POWER, 0.3, 0.11) + cls("USB", USB, 0.2, 0.15)
        for n in HI: t = re.sub(r'(\(class kicad_default[^()]*?)\s"?' + re.escape(n) + r'"?(?=[\s)])', r'\1', t, count=1, flags=re.S)
    else:
        add = cls("Power", POWER, 0.3, 0.11) + cls("USB", USB, 0.2, 0.15)
    i = t.index("    (class kicad_default")
    t = t[:i] + add + t[i:]
    t = re.sub(r'\(via "Via\[0-3\]_400:200_um" "Via\[0-3\]_450:200_um"\)', '(via "Via[0-3]_450:200_um")', t)
    t = re.sub(r'(\(class kicad_default.*?\(rule\s*\(width 150\)\s*\(clearance )\d+', r'\g<1>101', t, count=1, flags=re.S)
    # In1 = GND plane only; front wheel: no wires (vias allowed, the electrodes are tented)
    t = re.sub(r'(\(layer In1\.Cu\s*\(type )signal', r'\1power', t, count=1)
    import math as m_
    pts = " ".join(f"{(OX + WX + (WR + 0.8) * m_.cos(2 * m_.pi * i / 48)) * 1000:.0f} {-(OY + H - WY - (WR + 0.8) * m_.sin(2 * m_.pi * i / 48)) * 1000:.0f}" for i in range(48))
    k = t.index("    (keepout")
    vpts = " ".join(f"{(OX + WX + (WR + 0.3) * m_.cos(2 * m_.pi * i / 48)) * 1000:.0f} {-(OY + H - WY - (WR + 0.3) * m_.sin(2 * m_.pi * i / 48)) * 1000:.0f}" for i in range(48))
    t = t[:k] + f'    (wire_keepout "wheel" (polygon F.Cu 0 {pts}))\n' + t[k:]
    # board edge clearance 0.3 mm (Freerouting uses the default clearance for the boundary): shrink the boundary
    # path by 0.2 mm and grow the FPC-slot keep-out by 0.35 mm
    from shapely.geometry import Polygon
    bm = re.search(r"\(boundary\s*\(path pcb 0\s+([-\d.\s]+)\)", t)
    nums = [float(v) for v in bm.group(1).split()]
    poly = Polygon(list(zip(nums[0::2], nums[1::2]))).buffer(-float(__import__("os").environ.get("SHRINK", "0")), join_style=2)
    pts = " ".join(f"{x:.0f} {y:.0f}" for x, y in poly.exterior.coords)
    t = t[:bm.start(1)] + pts + t[bm.end(1):]
    km = re.search(r'\(keepout "" \(polygon signal 0\s+([-\d.\s]+)\)', t)
    if km:
        nums = [float(v) for v in km.group(1).split()]
        poly = Polygon(list(zip(nums[0::2], nums[1::2]))).buffer(350, join_style=2)
        t = t[:km.start(1)] + " ".join(f"{x:.0f} {y:.0f}" for x, y in poly.exterior.coords) + t[km.end(1):]
    # board edge 0.3 mm: keep-out strips along every boundary segment (Freerouting keeps only the wire clearance
    # from the boundary; a shrunk boundary made it hang, D21). Strip = segment buffered by EDGEKO um (round ends).
    eko = float(__import__("os").environ.get("EDGEKO", "220"))
    if eko > 0:
        from shapely.geometry import LineString
        segs = []
        for ring in [poly.exterior] if False else []: pass
        bm2 = re.search(r"\(boundary\s*\(path pcb 0\s+([-\d.\s]+)\)", t); nb = [float(v) for v in bm2.group(1).split()]
        bp = list(zip(nb[0::2], nb[1::2])); ko = []
        for a, c in zip(bp, bp[1:] + bp[:1]):
            if a == c: continue
            g = LineString([a, c]).buffer(eko, resolution=2)
            ko.append(f'    (keepout "edge" (polygon signal 0 ' + " ".join(f"{x:.0f} {y:.0f}" for x, y in list(g.exterior.coords)[:-1]) + "))\n")
        k = t.index("    (keepout")
        t = t[:k] + "".join(ko) + t[k:]
    open(path, "w").write(t)
