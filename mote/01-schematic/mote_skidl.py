#!/usr/bin/env python3
"""Mote V1 main board netlist (P1, 10 Dec 2026).

Run:  python3 mote_skidl.py   ->  writes mote.net (KiCad netlist) and mote_nets.txt.
Needs: pip install skidl (3.x). No KiCad symbol libraries are needed: every part
is defined here with its pin numbers from the data sheet (source in each part).
Footprints: KiCad 9 standard names where they exist; "Mote:" names are custom
footprints that P4 must make (list in STATUS.md).
Pin numbers marked VERIFY in CHANGE-REQUESTS.md must be checked before layout.
Status: Planned hardware. Not yet built.
"""
from skidl import Part, Pin, Net, SKIDL, generate_netlist, set_default_tool, KICAD9
import skidl

set_default_tool(KICAD9)
P = Pin.types

def part(ref, name, value, fp, pins, mpn="", lcsc=""):
    """pins: dict pin_number -> pin_name. Returns one part instance."""
    pl = [Pin(num=str(n), name=nm, func=P.PASSIVE) for n, nm in pins.items()]
    p = Part(tool=SKIDL, name=name, ref_prefix=ref.rstrip("0123456789"), pins=pl,
             footprint=fp, dest=skidl.NETLIST)
    p.ref = ref
    p.tag = ref
    p.value = value
    p.fields["MPN"] = mpn
    p.fields["LCSC"] = lcsc
    return p

def two(ref, value, fp, a, b, mpn="", lcsc=""):
    p = part(ref, ref[0] + "2", value, fp, {1: "1", 2: "2"}, mpn, lcsc)
    p["1"] += a
    p["2"] += b
    return p

R0402 = "Resistor_SMD:R_0402_1005Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
TP = "TestPoint:TestPoint_Pad_D1.0mm"

# ---------------- nets ----------------
N = {}
def n(name):
    if name not in N:
        N[name] = Net(name)
    return N[name]

GND, VBUS, SYS, VBAT, BATN, V3 = n("GND"), n("VBUS"), n("SYS"), n("VBAT"), n("BAT_N"), n("+3V3")
V18A, AVDD, V13 = n("+1V8_CODEC"), n("AVDD_3V3"), n("+13V_OLED")
SDA, SCL = n("I2C_SDA"), n("I2C_SCL")

# ---------------- U1 ESP32-S3-WROOM-1-N16R8 ----------------
# Pins: KiCad RF_Module:ESP32-S3-WROOM-1 symbol (matches Espressif module DS).
esp_pins = {1: "GND", 2: "3V3", 3: "EN", 4: "IO4", 5: "IO5", 6: "IO6", 7: "IO7", 8: "IO15",
            9: "IO16", 10: "IO17", 11: "IO18", 12: "IO8", 13: "IO19_USB_D-", 14: "IO20_USB_D+",
            15: "IO3", 16: "IO46", 17: "IO9", 18: "IO10", 19: "IO11", 20: "IO12", 21: "IO13",
            22: "IO14", 23: "IO21", 24: "IO47", 25: "IO48", 26: "IO45", 27: "IO0", 28: "IO35",
            29: "IO36", 30: "IO37", 31: "IO38", 32: "IO39", 33: "IO40", 34: "IO41", 35: "IO42",
            36: "IO44_RXD0", 37: "IO43_TXD0", 38: "IO2", 39: "IO1", 40: "GND", 41: "GND_EP"}
# Samrat 10 Dec 2026 23:37: WROOM-1U (u.FL) + FPC antenna on the bottom wall (antenna was 1.5 mm from the cell).
# Same 40 edge pads as WROOM-1. Antenna: 2.4 GHz FPC with u.FL lead, not on the board (P2 places it). LCSC C3013946 (from P1).
U1 = part("U1", "ESP32-S3-WROOM-1U", "ESP32-S3-WROOM-1U-N16R8", "RF_Module:ESP32-S3-WROOM-1U",
          esp_pins, "ESP32-S3-WROOM-1U-N16R8", "C3013946")
g = {  # GPIO -> net (pinmap.md, with CHANGE-REQUESTS CR-2)
    19: "USB_DN", 20: "USB_DP",
    12: "OLED_SCLK", 11: "OLED_MOSI", 10: "OLED_CS", 9: "OLED_DC", 8: "OLED_RES", 13: "BOOST_EN",
    1: "I2C_SDA", 2: "I2C_SCL", 4: "TOUCH_INT", 5: "CHG_INT", 6: "GAUGE_ALRT",
    7: "KEY_CENTER", 15: "KEY_S1", 16: "KEY_S2", 17: "KEY_S3", 18: "HAPTIC_EN",
    14: "I2S_BCLK", 21: "I2S_WS", 38: "I2S_DOUT", 39: "AUDIO_PWR_EN", 40: "CODEC_RESET",
    41: "SD_CLK", 42: "SD_CMD", 47: "SD_D0", 48: "SD_CD", 43: "PDM_CLK_TXD0", 44: "PDM_DATA_RXD0",
    0: "BOOT_IO0", 3: "CC_SENSE", 45: "SD_PWR_EN", 46: "IO46_SPARE",
}
for pnum, pname in esp_pins.items():
    if pname.startswith("IO"):
        gp = int(pname[2:].split("_")[0])
        if gp in (35, 36, 37):
            continue  # used by octal PSRAM inside module: leave unconnected
        U1[str(pnum)] += n(g[gp])
U1["1"] += GND; U1["40"] += GND; U1["41"] += GND; U1["2"] += V3; U1["3"] += n("ESP_EN")
two("R1", "10k", R0402, V3, n("ESP_EN"), lcsc="C25744")
two("C1", "1uF", C0402, n("ESP_EN"), GND, lcsc="C52923")
two("R2", "10k", R0402, V3, n("BOOT_IO0"), lcsc="C25744")
two("C2", "22uF", C0805, V3, GND, lcsc="C45783")
two("C3", "100nF", C0402, V3, GND, lcsc="C1525")
for i, nm in enumerate(["CC_SENSE", "IO46_SPARE"]):
    part(f"TP{31+i}", "TP", "TP", TP, {1: "1"})["1"] += n(nm)

two("R34", "2.2k", R0402, V3, SDA)   # I2C pull-ups, 400 kHz, 8 devices
two("R35", "2.2k", R0402, V3, SCL)

# ---------------- USB-C, ESD ----------------
J1 = part("J1", "USB_C_UJ20", "UJ20-C-H-G-MSMT-1A-P16-TR-67", "Mote:SameSky_UJ20-C-H-G-MSMT-P16-67",
          {"A1": "GND", "A4": "VBUS", "A5": "CC1", "A6": "DP1", "A7": "DN1", "A8": "SBU1", "A9": "VBUS",
           "A12": "GND", "B1": "GND", "B4": "VBUS", "B5": "CC2", "B6": "DP2", "B7": "DN2", "B8": "SBU2",
           "B9": "VBUS", "B12": "GND", "S1": "SHIELD"}, "UJ20-C-H-G-MSMT-1A-P16-TR-67")
for p_ in ("A1", "A12", "B1", "B12"): J1[p_] += GND
for p_ in ("A4", "A9", "B4", "B9"): J1[p_] += VBUS
J1["A6"] += n("USB_C_DP"); J1["B6"] += n("USB_C_DP"); J1["A7"] += n("USB_C_DN"); J1["B7"] += n("USB_C_DN")
J1["A5"] += n("CC1"); J1["B5"] += n("CC2"); J1["S1"] += n("USB_SHIELD")
two("R3", "5.1k 1%", R0402, n("CC1"), GND, lcsc="C25905")
two("R4", "5.1k 1%", R0402, n("CC2"), GND, lcsc="C25905")
# F1 fast charge (Samrat 11 Dec 16:24): read the source Rp level (USB Type-C 2.x, vRd ranges) on GPIO3 = ADC1_CH2.
# CC_SENSE = about 0.51 x the active CC voltage (other CC = 0 V through its 5.1k Rd). Rd load 5.1k || 205k = 4.98k
# (-2.4 %, inside the Rd +/-10 % limit). 100k limits back-feed into an off S3 to < 25 uA. No PD, no BMC.
# GPIO3 is a JTAG strap only if EFUSE_STRAP_JTAG_SEL is burned: never burn it (03-firmware/STATUS.md F1).
two("R42", "100k 1%", R0402, n("CC1"), n("CC_SENSE"), lcsc="C25741")
two("R43", "100k 1%", R0402, n("CC2"), n("CC_SENSE"), lcsc="C25741")
two("C41", "10nF", C0402, n("CC_SENSE"), GND, lcsc="C15195")   # ADC hold cap; tau 0.5 ms << tSinkAdj 60 ms
two("R5", "1M", R0402, n("USB_SHIELD"), GND)
two("C4", "4.7nF", C0402, n("USB_SHIELD"), GND)
# USBLC6-2SC6 (ST DS): 1 I/O1, 2 GND, 3 I/O2, 4 I/O2, 5 VBUS, 6 I/O1 (flow-through)
U2 = part("U2", "USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
          {1: "IO1_A", 2: "GND", 3: "IO2_A", 4: "IO2_B", 5: "VBUS", 6: "IO1_B"}, "USBLC6-2SC6", "C7519")
U2["1"] += n("USB_C_DP"); U2["6"] += n("USB_DP"); U2["3"] += n("USB_C_DN"); U2["4"] += n("USB_DN")
U2["2"] += GND; U2["5"] += VBUS

# ---------------- U3 BQ25186 charger (TI SLUSF69A, DLH WSON-10) ----------------
# Pins checked on TI SLUSF69A table 4-1 by P4 (10 Dec 2026, CR-6): SYS 1, BAT 2, /PG 3, /CE 4,
# GND 5, TS/MR 6, SDA 7, SCL 8, /INT 9, IN 10. (P1 had IN/GND/BAT/SYS on 1/2/5/10: wrong, fixed by P4.)
U3 = part("U3", "BQ25186", "BQ25186DLHR", "Mote:TI_WSON-10_2.2x2mm_DLH",
          {1: "SYS", 2: "BAT", 3: "nPG_GPO", 4: "nCE", 5: "GND", 6: "TS_MR", 7: "SDA", 8: "SCL",
           9: "nINT", 10: "IN", 11: "EP"}, "BQ25186DLHR", "C44639442")
U3["10"] += VBUS; U3["5"] += GND; U3["11"] += GND; U3["2"] += VBAT; U3["1"] += SYS
U3["7"] += SDA; U3["8"] += SCL; U3["9"] += n("CHG_INT"); U3["4"] += GND  # charge enabled; firmware sets ICHG/ILIM from CC_SENSE (F1)
# F1: up to ICHG 1000 mA / ILIM 1050 mA (DS SLUSF69A max; IN abs max 1.1 A DC). Linear: up to (5 V - VBAT) x 1 A = 1.3-2 W in U3.
# Layout (CR-P1-F1 in CHANGE-REQUESTS.md): EP to GND with >= 6 x 0.3 mm vias; IN/SYS/BAT/VBUS copper >= 0.5 mm.
U3["3"] += n("CHG_nPG"); U3["6"] += n("CHG_TS")
two("C5", "1uF 25V", C0402, VBUS, GND)
two("C6", "10uF", C0603, SYS, GND, lcsc="C19702")
two("C7", "1uF", C0402, VBAT, GND, lcsc="C52923")
two("R6", "100k", R0402, V3, n("CHG_nPG"))
two("RT1", "10k NTC B3435", R0402, n("CHG_TS"), GND, mpn="NCP15XH103F03RC")  # board NTC, touch the cell
two("R7", "10k", R0402, V3, n("CHG_INT"), lcsc="C25744")

# ---------------- Cell, gauge U4 MAX17260 TDFN-14 (ADI DS) ----------------
J2 = part("J2", "Conn_Cell", "Cell 603450 1200mAh, JST SH 3p", "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal",
          {1: "BAT+", 2: "NTC", 3: "BAT-", "MP": "MP"})
J2["1"] += VBAT; J2["2"] += n("CELL_NTC"); J2["3"] += BATN
two("R8", "10m 1%", "Resistor_SMD:R_0603_1608Metric", BATN, GND, mpn="10 mOhm 0603 1%")  # low-side sense
U4 = part("U4", "MAX17260", "MAX17260SETD+T", "Mote:Maxim_TDFN-14-1EP_3x3mm_P0.4mm",
          {1: "TH", 2: "NC", 3: "NC", 4: "NC", 5: "NC", 6: "BATT", 7: "CSN", 8: "GND", 9: "CSPL",
           10: "CSPH", 11: "REG", 12: "ALRT", 13: "SDA", 14: "SCL", 15: "EP"}, "MAX17260SETD+T")
# Low-side sensing: GND/CSPL/EP Kelvin to cell side (BAT_N); CSN to system GND side; CSPH tied to BATT.
U4["8"] += BATN; U4["9"] += BATN; U4["15"] += BATN; U4["7"] += n("GAUGE_CSN"); U4["6"] += VBAT; U4["10"] += VBAT
U4["1"] += n("CELL_NTC"); U4["11"] += n("GAUGE_REG"); U4["12"] += n("GAUGE_ALRT"); U4["13"] += SDA; U4["14"] += SCL
two("R9", "0R kelvin", R0402, n("GAUGE_CSN"), GND)  # net-tie: route as Kelvin to the GND end of R8
two("C8", "0.47uF", C0402, n("GAUGE_REG"), BATN)
two("C9", "100nF", C0402, VBAT, BATN, lcsc="C1525")
two("R10", "10k", R0402, V3, n("GAUGE_ALRT"), lcsc="C25744")

# ---------------- U5 TPS62840 3.3 V buck (TI SLVSEC6D, DLC VSON-8) ----------------
U5 = part("U5", "TPS62840", "TPS62840DLCR", "Mote:TI_VSON-8_1.5x2mm_DLC",
          {1: "GND", 2: "VIN", 3: "MODE", 4: "EN", 5: "VSET", 6: "STOP", 7: "SW", 8: "VOS"}, "TPS62840DLCR", "C2071859")
U5["1"] += GND; U5["2"] += SYS; U5["3"] += GND; U5["4"] += SYS; U5["6"] += GND
U5["7"] += n("BUCK_SW"); U5["8"] += V3; U5["5"] += n("BUCK_VSET")
two("R11", "267k 1%", R0402, n("BUCK_VSET"), GND)  # 3.3 V (DS table 1)
two("L1", "2.2uH", "Inductor_SMD:L_0806_2016Metric", n("BUCK_SW"), V3, mpn="Murata DFE201612E-2R2M")
two("C10", "4.7uF", C0402, SYS, GND)
two("C11", "10uF", C0603, V3, GND, lcsc="C19702")

# ---------------- Audio: U6 TLV320DAC3100 (TI SLAS671C, RHB VQFN-32) ----------------
U6 = part("U6", "TLV320DAC3100", "TLV320DAC3100IRHBR", "Package_DFN_QFN:QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm",
          {1: "IOVSS", 2: "IOVDD", 3: "DVDD", 4: "NC", 5: "DIN", 6: "WCLK", 7: "BCLK", 8: "MCLK", 9: "SDA",
           10: "SCL", 11: "VOL_MICDET", 12: "MICBIAS", 13: "AIN1", 14: "AIN2", 15: "NC", 16: "AVSS",
           17: "AVDD", 18: "DVSS", 19: "SPKM", 20: "SPKVSS", 21: "SPKVDD", 22: "SPKP", 23: "SPKM",
           24: "SPKVDD", 25: "SPKVSS", 26: "SPKP", 27: "HPL", 28: "HPVDD", 29: "HPVSS", 30: "HPR",
           31: "RESET", 32: "GPIO1", 33: "EP"}, "TLV320DAC3100IRHBR", "C179677")
# Pin 6 = WCLK: not in the fetched excerpt table but the only pin left (1-32); VERIFY (CR-6).
for p_ in (1, 16, 18, 20, 25, 29, 33): U6[str(p_)] += GND
U6["2"] += V3; U6["3"] += V18A; U6["17"] += AVDD; U6["28"] += AVDD
U6["21"] += SYS; U6["24"] += SYS
U6["5"] += n("I2S_DOUT"); U6["6"] += n("I2S_WS"); U6["7"] += n("I2S_BCLK"); U6["8"] += n("CODEC_MCLK")
U6["9"] += SDA; U6["10"] += SCL; U6["31"] += n("CODEC_RESET"); U6["32"] += n("CODEC_GPIO1")
U6["11"] += n("CODEC_VOL"); U6["19"] += n("SPK_M"); U6["23"] += n("SPK_M"); U6["22"] += n("SPK_P"); U6["26"] += n("SPK_P")
U6["27"] += n("HPL"); U6["30"] += n("HPR"); U6["13"] += n("CODEC_AIN"); U6["14"] += n("CODEC_AIN"); U6["12"] += n("CODEC_MICBIAS")
two("R12", "10k", R0402, n("CODEC_MCLK"), GND, lcsc="C25744")  # PLL uses BCLK; MCLK not driven (CR-2)
part("TP1", "TP", "TP", TP, {1: "1"})["1"] += n("CODEC_MCLK")
two("R13", "100k", R0402, n("CODEC_RESET"), GND)
two("R14", "10k", R0402, n("CODEC_AIN"), GND, lcsc="C25744")
two("R15", "10k", R0402, n("CODEC_VOL"), GND, lcsc="C25744")  # pin volume off (register control)
part("TP2", "TP", "TP", TP, {1: "1"})["1"] += n("CODEC_GPIO1")
part("TP3", "TP", "TP", TP, {1: "1"})["1"] += n("CODEC_MICBIAS")
for ref, net_, v in (("C12", V3, "100nF"), ("C13", V18A, "1uF"), ("C14", AVDD, "10uF"), ("C15", AVDD, "100nF"),
                     ("C16", SYS, "10uF"), ("C17", SYS, "100nF")):
    two(ref, v, C0603 if "10uF" in v else C0402, net_, GND)
# headphone AC coupling (DS 6.3: single-ended with dc-blocking cap)
two("C18", "47uF 6.3V", C0805, n("HPL"), n("HP_L_JACK"))
two("C19", "47uF 6.3V", C0805, n("HPR"), n("HP_R_JACK"))
# Jack pins checked on Same Sky SJ-3552B-MSMT-TR-67 DS p.2 by P4 (CR-6): 1 sleeve, 2 tip, 3 ring 1,
# 4 ring 2, 5 isolated tip, 6 isolated tip switch (N-O, closes when a plug is in).
# Detect: pin 6 -> CODEC_GPIO1 (DAC GPIO1 as GPI, read over I2C), 100k pull-up; pin 5 -> GND. Low = plug in.
J3 = part("J3", "Jack_3.5", "SJ-3552B-MSMT-TR-67", "Mote:SameSky_SJ-3552B-MSMT-TR-67",
          {1: "SLEEVE", 2: "TIP", 3: "RING1", 4: "RING2", 5: "ISO_TIP", 6: "ISO_SW"}, "SJ-3552B-MSMT-TR-67")
J3["1"] += GND; J3["4"] += GND; J3["5"] += GND
J3["2"] += n("HP_L_JACK"); J3["3"] += n("HP_R_JACK"); J3["6"] += n("CODEC_GPIO1")
two("R40", "100k", R0402, V3, n("CODEC_GPIO1"))  # jack detect pull-up (P4)
two("FB1", "600R@100MHz", "Inductor_SMD:L_0402_1005Metric", n("SPK_P"), n("SPK_P_OUT"))
two("FB2", "600R@100MHz", "Inductor_SMD:L_0402_1005Metric", n("SPK_M"), n("SPK_M_OUT"))
LS1 = part("LS1", "Speaker", "8R 0.5-1W 15x11 mm", "Mote:Pads_2x_1.5mm", {1: "+", 2: "-"})
LS1["1"] += n("SPK_P_OUT"); LS1["2"] += n("SPK_M_OUT")
# separate codec rails (idea from Rhythm player), both switched by AUDIO_PWR_EN
U7 = part("U7", "TPS7A20", "TPS7A2033PDBVR", "Package_TO_SOT_SMD:SOT-23-5",
          {1: "IN", 2: "GND", 3: "EN", 4: "NC", 5: "OUT"}, "TPS7A2033PDBVR", "C2862740")
U7["1"] += SYS; U7["2"] += GND; U7["3"] += n("AUDIO_PWR_EN"); U7["5"] += AVDD
U8 = part("U8", "TLV755P", "TLV75518PDBVR", "Package_TO_SOT_SMD:SOT-23-5",
          {1: "IN", 2: "GND", 3: "EN", 4: "NC", 5: "OUT"}, "TLV75518PDBVR", "C2877863")
U8["1"] += V3; U8["2"] += GND; U8["3"] += n("AUDIO_PWR_EN"); U8["5"] += V18A
two("R16", "100k", R0402, n("AUDIO_PWR_EN"), GND)
two("C20", "1uF", C0402, SYS, GND, lcsc="C52923")
two("C21", "1uF", C0402, V3, GND, lcsc="C52923")

# ---------------- PDM mic U9 IM72D128 (Infineon DS table 9) ----------------
U9 = part("U9", "IM72D128", "IM72D128VV01XTMA1", "Mote:Infineon_LLGA-5_4x3mm",
          {1: "DATA", 2: "VDD", 3: "CLOCK", 4: "SELECT", 5: "GND"}, "IM72D128VV01XTMA1", "C36405960")
U9["2"] += V3; U9["5"] += GND; U9["4"] += GND; U9["3"] += n("PDM_CLK_TXD0")
two("R17", "100R", R0402, n("MIC_DATA"), n("PDM_DATA_RXD0"))
U9["1"] += n("MIC_DATA")
two("C22", "100nF", C0402, V3, GND, lcsc="C1525")

# ---------------- OLED: FPC J4 (ER-OLED015-1C, 30 pin 0.5 mm), boost U10 TPS61046 ----------------
# Known from DS: 1/30 NC(GND), 6/25/29 NC, 7-14 D7..D0, 17 BS0, 18 BS1, 26 VDD, 27 VCI.
# Other numbers come from the drawing text order: VERIFY against the panel drawing (CR-6).
oled = {1: "NC_GND", 2: "VCC", 3: "VCOMH", 4: "VDDIO", 5: "VSL", 6: "NC", 7: "D7", 8: "D6", 9: "D5",
        10: "D4", 11: "D3", 12: "D2", 13: "D1_SDIN", 14: "D0_SCLK", 15: "E_RD", 16: "RW_WR", 17: "BS0",
        18: "BS1", 19: "CS", 20: "DC", 21: "RES", 22: "IREF", 23: "GPIO1", 24: "GPIO0", 25: "NC",
        26: "VDD", 27: "VCI", 28: "VSS", 29: "NC", 30: "NC_GND"}
J4 = part("J4", "FPC_30", "FH12-30S-0.5SH(55)", "Connector_FFC-FPC:Hirose_FH12-30S-0.5SH_1x30-1MP_P0.50mm_Horizontal",
          {**oled, "MP": "MP"}, "Hirose FH12-30S-0.5SH(55)")
for p_ in (1, 30, 28, 7, 8, 9, 10, 11, 15, 16, 17, 18, "MP"): J4[str(p_)] += GND  # 4-wire SPI: BS0=BS1=0
J4["13"] += n("OLED_MOSI"); J4["14"] += n("OLED_SCLK"); J4["19"] += n("OLED_CS"); J4["20"] += n("OLED_DC")
J4["21"] += n("OLED_RES"); J4["2"] += V13; J4["4"] += V3; J4["27"] += V3
J4["26"] += n("OLED_VDD"); J4["3"] += n("OLED_VCOMH"); J4["22"] += n("OLED_IREF"); J4["5"] += n("OLED_VSL")
# D2 (pin 12), GPIO0/1 (24/23), NC 6/25/29: left open (DS: D2 not to VSS)
two("C23", "1uF", C0402, n("OLED_VDD"), GND, lcsc="C52923")
two("C24", "4.7uF 25V", C0805, n("OLED_VCOMH"), GND)
two("R18", "560k", R0402, n("OLED_IREF"), GND)
two("C25", "4.7uF 25V", C0805, V13, GND)
two("C26", "100nF", C0402, V3, GND, lcsc="C1525")
part("TP5", "TP", "TP", TP, {1: "1"})["1"] += n("OLED_VSL")  # VSL open by default (DS option: 50R + diode)
U10 = part("U10", "TPS61046", "TPS61046YFFR", "Mote:TI_DSBGA-6_0.8x1.2mm_YFF",
           {"A1": "VIN", "A2": "GND", "B1": "FB", "B2": "SW", "C1": "EN", "C2": "VOUT"}, "TPS61046YFFR", "C181551")
U10["A1"] += SYS; U10["A2"] += GND; U10["B2"] += n("BOOST_SW"); U10["C1"] += n("BOOST_EN"); U10["C2"] += V13; U10["B1"] += n("BOOST_FB")
two("L2", "10uH", "Inductor_SMD:L_1008_2520Metric", SYS, n("BOOST_SW"))
two("R19", "1.5M 1%", R0402, V13, n("BOOST_FB"))   # Vout = 0.795 * (1 + 1500/97.6) = 13.0 V
two("R20", "97.6k 1%", R0402, n("BOOST_FB"), GND)
two("R21", "100k", R0402, n("BOOST_EN"), GND)       # boost off at reset (pinmap)
two("C27", "1uF 25V", C0603, V13, GND)
two("C28", "10uF", C0603, SYS, GND, lcsc="C19702")

# ---------------- Sensors and touch ----------------
U11 = part("U11", "LTR-303ALS-01", "LTR-303ALS-01", "OptoDevice:Lite-On_LTR-303ALS-01",
           {1: "VDD", 2: "NC", 3: "GND", 4: "SCL", 5: "INT", 6: "SDA"}, "LTR-303ALS-01", "C364577")
U11["1"] += V3; U11["3"] += GND; U11["4"] += SCL; U11["6"] += SDA; U11["5"] += n("ALS_INT")
part("TP6", "TP", "TP", TP, {1: "1"})["1"] += n("ALS_INT")
two("C29", "1uF", C0402, V3, GND, lcsc="C52923")
# AT42QT2120 TSSOP-20 (Microchip DS table 1-1, comms mode). Pins 8-11 (KEY1, KEY0, VSS, VDD) from
# the pinout drawing: VERIFY (CR-6).
U12 = part("U12", "AT42QT2120", "AT42QT2120-XU", "Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm",
           {1: "KEY8", 2: "KEY7", 3: "KEY6", 4: "KEY5", 5: "KEY4", 6: "KEY3", 7: "KEY2", 8: "KEY1",
            9: "KEY0", 10: "VSS", 11: "VDD", 12: "MODE", 13: "SDA", 14: "RESET", 15: "NC", 16: "SCL",
            17: "CHANGE", 18: "KEY11", 19: "KEY10", 20: "KEY9"}, "AT42QT2120-XU")
U12["10"] += GND; U12["12"] += GND; U12["11"] += V3; U12["13"] += SDA; U12["16"] += SCL
U12["17"] += n("TOUCH_INT"); U12["14"] += n("TOUCH_RESET")
two("R22", "10k", R0402, V3, n("TOUCH_INT"), lcsc="C25744")
part("TP7", "TP", "TP", TP, {1: "1"})["1"] += n("TOUCH_RESET")  # internal 60k pull-up
two("C30", "100nF", C0402, V3, GND, lcsc="C1525")
WH = part("E1", "Wheel_34mm", "Wheel 34 mm, 3 ch", "Mote:Wheel_34mm_3ch_interpolated", {1: "W0", 2: "W1", 3: "W2"})
for k, (kp, w) in enumerate(((9, "1"), (8, "2"), (7, "3"))):
    two(f"R{23+k}", "4.7k", R0402, n(f"QT_KEY{k}"), n(f"WHEEL_{k}"))
    U12[str(kp)] += n(f"QT_KEY{k}")
    WH[w] += n(f"WHEEL_{k}")

# ---------------- Haptic U13 DRV2605L (TI DS, DGS VSSOP-10) ----------------
U13 = part("U13", "DRV2605L", "DRV2605LDGSR", "Package_SO:VSSOP-10_3x3mm_P0.5mm",
           {1: "REG", 2: "SCL", 3: "SDA", 4: "IN_TRIG", 5: "EN", 6: "VDD_NC", 7: "OUT+", 8: "GND",
            9: "OUT-", 10: "VDD"}, "DRV2605LDGSR", "C527464")
U13["10"] += SYS; U13["6"] += SYS; U13["8"] += GND; U13["4"] += GND; U13["2"] += SCL; U13["3"] += SDA
U13["5"] += n("HAPTIC_EN"); U13["1"] += n("HAPTIC_REG"); U13["7"] += n("LRA_P"); U13["9"] += n("LRA_N")
two("C31", "1uF", C0402, n("HAPTIC_REG"), GND, lcsc="C52923")
two("C32", "1uF", C0402, SYS, GND, lcsc="C52923")
two("R26", "100k", R0402, n("HAPTIC_EN"), GND)
M1 = part("M1", "LRA", "VG0832012 LRA 8 mm", "Mote:Pads_2x_1.5mm", {1: "+", 2: "-"}, "Vybronics VG0832012")
M1["1"] += n("LRA_P"); M1["2"] += n("LRA_N")

# ---------------- microSD J5 (hinge) ----------------
J5 = part("J5", "microSD", "DM3CS-SF", "Mote:Hirose_DM3CS-SF",
          {1: "DAT2", 2: "CD_DAT3", 3: "CMD", 4: "VDD", 5: "CLK", 6: "VSS", 7: "DAT0", 8: "DAT1", 9: "CD_A", 10: "CD_B", "SH": "SHELL"},
          "Hirose DM3CS-SF", "C202111")
J5["4"] += n("SD_VDD"); J5["6"] += GND; J5["SH"] += GND; J5["3"] += n("SD_CMD"); J5["7"] += n("SD_D0")
J5["8"] += n("SD_D1"); J5["1"] += n("SD_D2"); J5["2"] += n("SD_D3"); J5["9"] += n("SD_CD"); J5["10"] += GND  # DM3CS switch: OPEN without card, CLOSED to GND with card (Hirose CL0609-0032-3-00 p1 note 2) -> SD_CD LOW = card in
two("R27", "33R", R0402, n("SD_CLK"), n("SD_CLK_J")); J5["5"] += n("SD_CLK_J")
for k, nm in enumerate(("SD_CMD", "SD_D0", "SD_D1", "SD_D2", "SD_D3")):
    two(f"R{28+k}", "10k", R0402, n("SD_VDD"), n(nm), lcsc="C25744")  # pull-ups on the switched rail: no back-power
two("R33", "10k", R0402, V3, n("SD_CD"), lcsc="C25744")  # detect switch to GND: stays on 3V3
for k, nm in enumerate(("SD_D1", "SD_D2", "SD_D3")):
    part(f"TP{8+k}", "TP", "TP", TP, {1: "1"})["1"] += n(nm)   # for a later 4-bit mode
# E25 card power switch: TPS22917 (TI SLVSDW8B table 6-1: 1 VIN, 2 GND, 3 ON, 4 CT, 5 QOD, 6 VOUT).
# Active-high ON with smart pull-down + R41: card OFF while GPIO45 is low (reset, strap). Nothing pulls GPIO45 high.
U14 = part("U14", "TPS22917", "TPS22917DBVR", "Package_TO_SOT_SMD:SOT-23-6",
           {1: "VIN", 2: "GND", 3: "ON", 4: "CT", 5: "QOD", 6: "VOUT"}, "TPS22917DBVR", "C2681320")
U14["1"] += V3; U14["2"] += GND; U14["3"] += n("SD_PWR_EN"); U14["4"] += n("SD_SW_CT")
U14["5"] += n("SD_VDD"); U14["6"] += n("SD_VDD")          # QOD to VOUT: card rail discharged when off
two("C39", "1nF", C0402, n("SD_SW_CT"), V3)              # CT to VIN: about 1-2 ms soft start (DS 9.3)
two("R41", "100k", R0402, n("SD_PWR_EN"), GND)           # keeps ON low; same level as GPIO45 strap
two("C40", "1uF", C0402, V3, GND, lcsc="C52923")
two("C33", "10uF", C0603, n("SD_VDD"), GND, lcsc="C19702")
two("C34", "100nF", C0402, n("SD_VDD"), GND, lcsc="C1525")
part("TP30", "TP", "TP", TP, {1: "1"})["1"] += n("SD_VDD")

# ---------------- Keys (to GND, internal pull-ups) ----------------
# E26 / CR-P4-4 (see KEYS.md): centre = 4 mm snap dome on F.Cu pads; sides = Panasonic EVP-AKE31A side push, IP67.
for k, (nm, fp, mpn) in enumerate((("KEY_CENTER", "Mote:SnapDome_4mm_4leg_FCu", "4 mm 4-leg metal dome 1.6 N"),
                                   ("KEY_S1", "Mote:Panasonic_EVP-AKE31A", "Panasonic EVP-AKE31A"),
                                   ("KEY_S2", "Mote:Panasonic_EVP-AKE31A", "Panasonic EVP-AKE31A"),
                                   ("KEY_S3", "Mote:Panasonic_EVP-AKE31A", "Panasonic EVP-AKE31A"))):
    sw = part(f"SW{k+1}", "SW_Push", mpn, fp, {1: "1", 2: "2"}, mpn)
    sw["1"] += n(nm); sw["2"] += GND
    two(f"C{35+k}", "10nF", C0402, n(nm), GND)  # debounce + ESD help
SWB = part("SW5", "SW_Push", "BOOT pad (GPIO0)", "Mote:Pad_Boot_2x1mm", {1: "1", 2: "2"})
SWB["1"] += n("BOOT_IO0"); SWB["2"] += GND

# ---------------- Recovery and test ----------------
J6 = part("J6", "TC2030", "Tag-Connect TC2030 (no legs)", "Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical",
          {1: "3V3", 2: "EN", 3: "TXD0", 4: "GND", 5: "RXD0", 6: "IO0"})
J6["1"] += V3; J6["2"] += n("ESP_EN"); J6["3"] += n("PDM_CLK_TXD0"); J6["4"] += GND
J6["5"] += n("PDM_DATA_RXD0"); J6["6"] += n("BOOT_IO0")
for k, nm in enumerate(("VBUS", "SYS", "VBAT", "+3V3", "+13V_OLED", "GND", "I2C_SDA", "I2C_SCL",
                        "AVDD_3V3", "+1V8_CODEC")):
    part(f"TP{11+k}", "TP", "TP", TP, {1: "1"})["1"] += n(nm)

if __name__ == "__main__":
    generate_netlist(file_="mote.net")
    with open("mote_nets.txt", "w") as f:
        for name in sorted(N):
            pins = [f"{p.part.ref}.{p.num}" for p in N[name].pins]
            f.write(f"{name}: {' '.join(pins)}\n")
            if len(pins) < 2:
                print("single-pin net:", name)
    print("nets:", len(N))
