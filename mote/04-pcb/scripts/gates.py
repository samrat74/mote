#!/usr/bin/env python3
"""P4 gates from tool output. Run: gates.py board.kicad_pcb mote.net outdir
G1 netlist compare, G2/G3 DRC (unconnected, errors), G4 DRC repeat, G5 power widths, G6 plane census,
G7 USB pair lengths, G8 ANT_KEEPOUT items (DRC), G12 BOM + CPL (JLCPCB format), G13 coil and capacitor distance to the chip pin."""
import sys, os, re, math, csv, collections, sexpdata, pcbnew
from shapely.geometry import LineString; from shapely.ops import unary_union
import wx; wx.DisableAsserts()  # KiCad 9: a wxDateTime assert dialog in WriteDRCReport blocks unattended runs
BRD, NET, OD = sys.argv[1:4]
def S(x): return x.value() if isinstance(x, sexpdata.Symbol) else str(x)
def kids(n, k): return [c for c in n if isinstance(c, list) and c and S(c[0]) == k]
def one(n, k): r = kids(n, k); return r[0] if r else None
net = sexpdata.loads(open(NET).read())
comps = {}
for c in kids(one(net, "components"), "comp"):
    f = {S(one(x, "name")[1]): (S(x[2]) if len(x) > 2 else "") for x in kids(one(c, "fields"), "field")} if one(c, "fields") else {}
    comps[S(one(c, "ref")[1])] = dict(value=S(one(c, "value")[1]), fp=S(one(c, "footprint")[1]), **f)
BOMCSV = os.path.join(os.path.dirname(os.path.abspath(NET)), "bom.csv")   # A1 BOM (LCSC numbers) wins over netlist fields
if os.path.exists(BOMCSV):
    for row in csv.DictReader(open(BOMCSV)):
        for r in row["refs"].split():
            if r in comps and row.get("lcsc"): comps[r]["LCSC"] = row["lcsc"]
            if r in comps and row.get("consign", "").lower().startswith("yes"): comps[r]["consign"] = True
            if r in comps and row.get("consign", "").lower() == "n/a": comps[r]["nofit"] = True   # no part / hand fit: not in JLCPCB BOM/CPL
want = {}
for n in kids(one(net, "nets"), "net"):
    name = S(one(n, "name")[1]).lstrip("/")
    for nd in kids(n, "node"): want[(S(one(nd, "ref")[1]), S(one(nd, "pin")[1]))] = name
b = pcbnew.LoadBoard(BRD); pcbnew.ZONE_FILLER(b).Fill(b.Zones())
rep = []
# G1
have = {}
for m in b.GetFootprints():
    for p in m.Pads():
        if p.GetNumber(): have.setdefault((m.GetReference(), p.GetNumber()), set()).add(p.GetNetname())
d1 = [f"{k}: net {want[k]} vs board {sorted(have.get(k, {'(missing)'}))}" for k in want if want[k] not in have.get(k, set()) or len(have.get(k, ())) > 1]
d1 += [f"{k}: on board, not in netlist ({sorted(v)})" for k, v in have.items() if k not in want and v - {""}]
missing = sorted(set(comps) - {m.GetReference() for m in b.GetFootprints()})
rep.append(("G1 netlist compare", not d1 and not missing, f"{len(want)} pad-net pairs, {len(d1)} diffs, missing parts {missing}", d1[:20]))
# G2/G3/G4
def drc(path):
    bb = pcbnew.LoadBoard(BRD); pcbnew.ZONE_FILLER(bb).Fill(bb.Zones())
    pcbnew.WriteDRCReport(bb, path, pcbnew.EDA_UNITS_MM, True); t = open(path).read()
    items = re.findall(r"^\[(\w+)\]: (.*)\n\s+(.*?)(?:Severity: |; )(\w+)$", t, re.M)
    return t, items
t1, it1 = drc(os.path.join(OD, "drc_final.txt")); t2, it2 = drc(os.path.join(OD, "drc_repeat.txt"))
unc = [i for i in it1 if i[0] == "unconnected_items"]
err = collections.Counter(i[0] for i in it1 if i[3] == "error" and i[0] != "unconnected_items")
war = collections.Counter(i[0] for i in it1 if i[3] == "warning")
rep.append(("G2 unconnected", not unc, f"{len(unc)} unconnected", []))
rep.append(("G3 DRC errors", not err, f"errors {dict(err)}; warnings {dict(war)}", []))
rep.append(("G4 DRC repeat", sorted(it1) == sorted(it2), f"{len(it1)} vs {len(it2)} items", []))
# G5 power widths
POWER = {"VBUS", "SYS", "VBAT", "+3V3", "GND", "SPK_P", "SPK_M", "+13V_OLED", "BOOST_SW", "BUCK_SW", "AVDD_3V3", "+1V8_CODEC", "SPK_P_OUT", "SPK_M_OUT"}
thin4 = collections.Counter(); thin = collections.Counter(); neck = collections.Counter(); length = collections.defaultdict(float)
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_TRACE_T: continue
    n = t.GetNetname(); length[n] += pcbnew.ToMM(t.GetLength())
    if n in ("SYS", "VBAT", "VBUS") and pcbnew.ToMM(t.GetWidth()) < 0.399 and pcbnew.ToMM(t.GetLength()) > 1.0: thin4[n] += 1
    if n in POWER and pcbnew.ToMM(t.GetWidth()) < 0.299:
        if pcbnew.ToMM(t.GetLength()) > 1.0: thin[n] += 1
        else: neck[n] += 1
# F1 fast charge (1.05 A): SYS/VBAT/VBUS on In1/In2 (0.5 oz) >= 0.8 mm; a joined narrow run may be 1 mm long in total
inner = collections.defaultdict(list)
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetname() in ("SYS", "VBAT", "VBUS") and t.GetLayer() in (pcbnew.In1_Cu, pcbnew.In2_Cu) and pcbnew.ToMM(t.GetWidth()) < 0.799:
        inner[t.GetNetname(), t.GetLayer()].append(LineString([(pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)) for p in (t.GetStart(), t.GetEnd())]))
thin8 = {}
for (n, l), v in inner.items():
    runs = unary_union([s.buffer(0.01) for s in v])
    bad = [round(r, 2) for r in (sum(s.length for s in v if s.intersects(g)) for g in getattr(runs, "geoms", [runs])) if r > 1.0]
    if bad: thin8[f"{n} {b.GetLayerName(l)}"] = bad
# battery current J2.3 -> R8.1: joined by BAT_N copper >= 0.4 mm (inner 0.8), thinner BAT_N tracks are gauge sense lines
pad = {f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}": p for p in b.GetPads() if p.GetNetname() == "BAT_N"}
wide = [t for t in b.GetTracks() if t.GetNetname() == "BAT_N" and (t.Type() == pcbnew.PCB_VIA_T or pcbnew.ToMM(t.GetWidth()) >= (0.399 if t.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu) else 0.799))]
got = [pad["J2.3"]]
for i in got: got += [t for t in wide + [pad["R8.1"]] if t not in got and any(i.IsOnLayer(l) and t.IsOnLayer(l) and i.GetEffectiveShape(l).Collide(t.GetEffectiveShape(l), 0) for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu))]
batn = pad["R8.1"] in got
rep.append(("G5 power widths", not thin and not thin4 and not thin8 and batn, f"battery minus J2 to R8 wide enough: {batn}; inner-layer SYS/VBAT/VBUS runs < 0.8 mm wide and > 1 mm long (length, mm): {thin8}; SYS/VBAT/VBUS segments < 0.4 mm and > 1 mm: {dict(thin4)} (plan: >= 0.4 or pour); other power segments < 0.3 mm and > 1 mm long: {dict(thin)}; short neck-downs at pads (<= 1 mm): {dict(neck)} (0.3 mm outer 1 oz ~1.0 A, inner 0.5 oz ~0.5 A at 10 C rise, IPC-2152 est; SYS/VBAT max ~1 A)", []))
# G6 planes
frag = {}
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    fp = z.GetFilledPolysList(z.GetLayer())
    frag[f"{z.GetLayerName()} {z.GetNetname()}"] = frag.get(f"{z.GetLayerName()} {z.GetNetname()}", 0) + fp.OutlineCount()
rep.append(("G6 plane census", True, f"filled fragments per zone layer/net: {frag} (see layer PNGs)", []))
# G7 USB
pair = {k: round(length.get(k, 0), 2) for k in ("USB_DP", "USB_DN", "USB_C_DP", "USB_C_DN")}
dm = abs(pair["USB_DP"] + pair["USB_C_DP"] - pair["USB_DN"] - pair["USB_C_DN"])
rep.append(("G7 USB pair", dm < 0.15, f"lengths {pair}; total D+ vs D- mismatch {dm:.2f} mm (limit 0.15); 12 Mb/s FS so 90 ohm is not critical", []))
# G8 antenna keep-out: DRC items_not_allowed for ANT_KEEPOUT must be 0
ant = [i for i in it1 if i[0] == "items_not_allowed" and "ANT_KEEPOUT" in i[1]]
rep.append(("G8 antenna keep-out", not ant, f"{len(ant)} DRC items in ANT_KEEPOUT", []))
# G9 (2D part): keep-out rects from 02-case/board_outline.json vs part courtyards (heights need 3D models: not in this KiCad 7 install)
import json
OUTL = os.path.join(os.path.dirname(os.path.abspath(NET)), "..", "02-case", "board_outline.json")
if not os.path.exists(OUTL): OUTL = "/mnt/project-files/mote/02-case/board_outline.json"
K = json.load(open(OUTL))["keepouts"]
OWN = {"module_ESP32S3_WROOM1U": "U1", "uFL_plug_clearance": "U1", "oled_fpc_connector": "J4", "microSD_hinge_DM3CS": "J5",
       "usbc_UJ20_67_midmount": "J1", "jack_SJ3552B_67": "J3", "speaker_1511": "LS1", "LRA_VG0832012": "M1",
       "side_key_1": "SW2", "side_key_2": "SW3", "side_key_3": "SW4"}
def cbox(m):
    m.BuildCourtyardCaches(); c = m.GetCourtyard(pcbnew.B_CrtYd if m.IsFlipped() else pcbnew.F_CrtYd)
    bb = c.BBox() if c.OutlineCount() else m.GetBoundingBox(False, False)
    return pcbnew.ToMM(bb.GetX()) - 100, 172 - pcbnew.ToMM(bb.GetBottom()), pcbnew.ToMM(bb.GetRight()) - 100, 172 - pcbnew.ToMM(bb.GetY())
hits = []
for k, own in OWN.items():
    x, y, w, h = K[k]["rect"]
    for m in b.GetFootprints():
        if not m.IsFlipped() or m.GetReference() == own: continue
        a = cbox(m)
        if a[0] < x + w - 0.05 and a[2] > x + 0.05 and a[1] < y + h - 0.05 and a[3] > y + 0.05: hits.append(f"{m.GetReference()} in {k}")
rep.append(("G9 fit (2D keep-outs)", not hits, f"{len(OWN)} back-side keep-outs checked; intrusions: {hits or 'none'}; 3D height check NOT run (no 3D models in cloud KiCad 7)", []))
# G12 BOM + CPL
groups = collections.defaultdict(list)
for r, c in comps.items():
    if not c.get("nofit") and not r.startswith("TP"): groups[(c["value"], c["fp"], c.get("LCSC", ""))].append(r)
with open(os.path.join(OD, "mote_bom_jlcpcb.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for (v, fp, l), rs in sorted(groups.items()): w.writerow([v, ",".join(sorted(rs)), fp.split(":")[-1], l])
nolcsc = sorted(r for r, c in comps.items() if not c.get("LCSC") and not c.get("consign") and not c.get("nofit") and not r.startswith("TP"))
with open(os.path.join(OD, "mote_cpl_jlcpcb.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for m in sorted(b.GetFootprints(), key=lambda m: m.GetReference()):
        if m.GetReference().startswith("TP") or comps.get(m.GetReference(), {}).get("nofit") or m.GetAttributes() & pcbnew.FP_EXCLUDE_FROM_POS_FILES: continue
        p = m.GetPosition()
        w.writerow([m.GetReference(), f"{pcbnew.ToMM(p.x) - 100:.3f}mm", f"{172 - pcbnew.ToMM(p.y):.3f}mm", "Bottom" if m.IsFlipped() else "Top", f"{m.GetOrientationDegrees() % 360:.0f}"])
rep.append(("G12 BOM/CPL", not nolcsc, f"{len(groups)} BOM lines; parts with no LCSC number (consign or add): {nolcsc}. CPL rotations are KiCad values: JLCPCB rotation offsets must be checked in their viewer (est)", []))
# G13 coils and capacitors next to their chip pin (list and limits in decouple.py)
import decouple
far = [f"{p} to {c}: {d:.1f} mm (limit {lim})" for p, c, d, lim in decouple.table(b) if d > lim]
rep.append(("G13 parts near their chip", not far, f"{len(decouple.table(b)) - len(far)} of {len(decouple.table(b))} coils and capacitors within their limit", far))
with open(os.path.join(OD, "gates.md"), "w") as f:
    f.write("# P4 gates (tool output)\n\n| Gate | Pass | Result |\n|---|---|---|\n")
    for g, ok, s, det in rep: f.write(f"| {g} | {'PASS' if ok else 'FAIL'} | {s} |\n")
    for g, ok, s, det in rep:
        if det: f.write(f"\n## {g} details\n" + "\n".join("- " + x for x in det) + "\n")
for g, ok, s, det in rep: print(("PASS " if ok else "FAIL ") + g + ": " + s[:300])
