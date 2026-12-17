#!/usr/bin/env python3
"""Make bom.csv from mote.net. Supply data (stock, class) is in table S below; edit it there.
Run in this folder: python3 bom_gen.py"""
import re, csv
D = "2026-12-10"; D2 = "2026-12-11"
S = {  # value -> (JLCPCB class, stock, stock source/date, unit USD, consign, note)
"ESP32-S3-WROOM-1U-N16R8": ("Extended, Standard PCBA only", "8415", "LCSC page " + D + " (DigiKey 1,654)", "5.02", "no", "u.FL module, 18 x 19.2 mm; same pad pattern as WROOM-1 (body 6.3 mm shorter); MSL3"),
"TLV320DAC3100IRHBR": ("Extended", "913", "LCSC via DigiPart, undated (seen " + D + ")", "1.98", "maybe", "TI and DigiKey 0 on " + D + "; buy early or consign"),
"BQ25186DLHR": ("Extended", "1350", "JLCPCB (V9 notes, early Dec 2026)", "1.91", "no", "LCSC own stock 0"),
"MAX17260SETD+T": ("not stocked", "8", "LCSC (V9 notes); DigiKey 23632", "3.29 (DigiKey)", "yes", "buy at DigiKey, consign (E14)"),
"TPS62840DLCR": ("Extended", "5964", "LCSC page 2026-10-23", "3.70", "no", "TI and DigiKey 0 on " + D),
"TPS61046YFFR": ("Extended", "130", "LCSC (V9 notes)", "0.85", "no", "WCSP 0.4 mm pitch: Standard PCBA"),
"TPS7A2033PDBVR": ("Extended", "82623", "JLCPCB page " + D, "0.19", "no", ""),
"TLV75518PDBVR": ("Extended", "not shown", "JLCPCB page " + D, "?", "no", "check stock"),
"TPS22917DBVR": ("Extended", "13255", "LCSC page " + D2 + " (DigiKey 118,701)", "0.37", "no", "E25 microSD power switch"),
"USBLC6-2SC6": ("Extended", "36998", "JLCPCB page " + D, "0.16", "no", ""),
"LTR-303ALS-01": ("Extended", "not shown", "LCSC page " + D, "?", "no", "check stock"),
"AT42QT2120-XU": ("check", "not checked", "SOIC -SUR C614938 had 991 at JLCPCB (V9)", "1.48 (SOIC)", "yes", "TSSOP per E21; if no stock use -SUR SOIC-20"),
"DRV2605LDGSR": ("Extended", "6581", "JLCPCB (V9 notes)", "0.95", "no", "first part to remove if routing fails (E27)"),
"IM72D128VV01XTMA1": ("Extended", "not shown", "LCSC page " + D, "?", "maybe", "IP57 PDM mic; check stock"),
"DM3CS-SF": ("Extended", "9426", "LCSC (V9 notes)", "0.98", "no", "hinge microSD"),
"UJ20-C-H-G-MSMT-1A-P16-TR-67": ("not stocked", "1308", "Mouser 2026-09-12 (stale)", "1.94", "yes", "IP67 mid-mount, 1.0 mm PCB"),
"SJ-3552B-MSMT-TR-67": ("not stocked", "not checked", "-", "?", "yes", "IP67 jack, 6 pins (P4 fix)"),
"FH12-30S-0.5SH(55)": ("check", "not checked", "-", "?", "maybe", "or BuyDisplay ZIF 30p 0.5 mm (US$0.16)"),
"Panasonic EVP-AKE31A": ("check", "305", "LCSC via findchips, seen " + D2 + " (undated)", "0.18", "yes", "P6: no LCSC number found 2026-12-11, consign (DigiKey/Mouser stock ~11000 via findchips); side push IP67, 3.9 x 2.9 x 1.6 mm (KEYS.md); 2nd choice EVP-AT1L1B000"),
"4 mm 4-leg metal dome 1.6 N": ("hand fit", "-", "-", "~0.05", "n/a", "on F.Cu pads with 0.1 mm tape (KEYS.md); part number at P6"),
"VG0832012 LRA 8 mm": ("hand fit", "830", "DigiKey UK (V9)", "2.40", "n/a", "wires to pads"),
"8R 0.5-1W 15x11 mm": ("hand fit", "-", "-", "~0.5", "n/a", "type 1511 micro speaker; part number to choose with case (P2/P6)"),
"Cell 603450 1200mAh, JST SH 3p": ("hand fit", "-", "-", "~4", "n/a", "6.0 x 34 x 50 mm + PCM; ask for 10k NTC lead and JST SH 3p"),
}
EXTRA = [["ANT1", 1, "2.4/5 GHz FPC antenna, side-fed, u.FL, 100 mm cable (case rev 3c, CR-P2-7: moved away from microSD)", "off-board (adhesive on case wall)", "Molex 2069940100", "", "hand fit", "check", "DigiKey/Mouser (stock not checked)", "check", "n/a",
          "15.4 x 6.4 x 0.15 mm, >55 % eff. at 2.4 GHz (Molex PS-2069940100). Was 1461530100 (34.9 x 9 mm), which could not clear the microSD socket"]]
# JLCPCB Basic passives seen in public BOMs / JLCPCB basic list (lrks.github.io, rljacobson), 11 Dec 2026
PASSIVE_LCSC = {("100k", "R_0402"): "C25741", ("4.7k", "R_0402"): "C25900", ("1M", "R_0402"): "C26083",
                ("10nF", "C_0402"): "C15195", ("1nF", "C_0402"): "C14442", ("100R", "R_0402"): "C25076"}
BASIC_OK = {"C25744", "C1525", "C52923", "C19702", "C45783", "C25905"}  # confirmed on JLCPCB/LCSC pages 11 Dec
# P6 check (11 Dec 2026): LCSC numbers for G12, from LCSC/JLCPCB part pages via web search. key = first ref of the BOM line
P6 = "P6 LCSC no. from lcsc.com/jlcpcb.com page 2026-12-11"
REF_LCSC = {"C4": ("C1538", "Basic, 4.7nF 50V X7R"), "C5": ("C52923", "Basic, 1uF 25V X5R"), "C8": ("C47339", "0.47uF 10V X5R, GAUGE_REG 1.8 V"),
            "C10": ("C23733", "Basic, 4.7uF 10V X5R, SYS"), "C12": ("C1525", "Basic"), "C13": ("C52923", "Basic"), "C14": ("C19702", "Basic, 10V"),
            "C18": ("C16780", "Basic, 47uF 6.3V X5R"), "C24": ("C1779", "Basic, 4.7uF 25V X5R; at 13 V about 40 % of C stays (DC bias, est)"),
            "C27": ("C15849", "Basic, 1uF 50V X5R 0603"), "FB1": ("C160977", "BLM15PX601SN1D, 600R, 900 mA (speaker peak ~0.5 A; BLM15AG601 300 mA is too low)"),
            "L1": ("C337893", "DFE201612E-2R2M=P2"), "L2": ("C167706", "FNR252012S100MT 10uH Isat 0.88 A 1008"), "R9": ("C17168", "Basic 0R"),
            "R11": ("C270622", "267k 1%, LCSC stock 8100"), "R18": ("C132339", "560k 1%"), "R19": ("C22276", "1.5M 1%"), "R20": ("C62742", "97.6k 1%, LCSC stock low (2300)"),
            "R27": ("C25105", "Basic 33R"), "R34": ("C25879", "Basic 2.2k"), "RT1": ("C77131", "NCP15XH103F03RC is NRND; alt NCU15XH103F60RC"),
            "J2": ("C160403", "SM03B-SRSS-TB(LF)(SN)"), "J4": ("C506793", "FH12-30S-0.5SH(55), LCSC stock 9538")}
t = open("mote.net").read().split("(libparts")[0]
comps = re.findall(r'\(comp\s*\(ref "([^"]+)"\)\s*\(value "([^"]*)"\).*?\(footprint "([^"]*)"\).*?\(name "MPN"\)\s*("([^"]*)")?\).*?\(name "LCSC"\)\s*("([^"]*)")?\)', t, re.S)
rows = {}
for ref, val, fp, _, mpn, _, lcsc in comps:
    if ref.startswith("TP"):
        continue
    rows.setdefault((val, fp, mpn, lcsc), []).append(ref)
rk = lambda r: (re.match(r"[A-Z]+", r).group(0), int(re.search(r"\d+", r).group(0)))
out = []
for (val, fp, mpn, lcsc), refs in rows.items():
    refs.sort(key=rk)
    passive = refs[0][0] in "RCL" or refs[0].startswith("FB")
    cls, stock, src, price, cons, note = S.get(val, S.get(mpn, ("Basic (passive)" if passive else "check", "-", "-", "-", "no", "")))
    if refs[0] == "J6": cls, cons, note = "no part", "n/a", "PCB pads only"
    if refs[0] == "E1": cls, cons, note = "no part", "n/a", "copper on top layer"
    if refs[0] == "SW5": cls, cons, note = "no part", "n/a", "PCB pads only"
    if not lcsc and (val, fp.split(":")[-1][:6]) in PASSIVE_LCSC:
        lcsc = PASSIVE_LCSC[(val, fp.split(":")[-1][:6])]
    if not lcsc and refs[0] in REF_LCSC:
        lcsc, n2 = REF_LCSC[refs[0]]; note = (note + "; " if note else "") + n2 + " (" + P6 + ")"
    if refs[0] == "J2":
        cls, cons = "Extended", "no"; note = "JLCPCB places the JST SH 3p header only; buy the 603450 cell (10k NTC, JST SH 3p plug) separately (P6 2026-12-11)"
    if refs[0] == "R8" and not lcsc:
        cons = "yes"; note = "P6: no 0603 10 mOhm LCSC number found 2026-12-11; consign, e.g. Yageo PE0603FRE570R01L (RS, seen 2026-12-17; land pattern not checked)"
    if lcsc in BASIC_OK:
        note = (note + "; " if note else "") + "LCSC number checked " + D2
    out.append([" ".join(refs), len(refs), val, fp, mpn, lcsc, cls, stock, src, price, cons, note])
out += EXTRA
out.sort(key=lambda r: rk(r[0].split()[0]))
with open("bom.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["refs", "qty", "value", "footprint", "maker_part", "lcsc", "jlcpcb_class", "stock", "stock_source_date", "unit_usd", "consign", "note"])
    w.writerows(out)
print(len(out), "lines,", sum(int(r[1]) for r in out), "parts")
