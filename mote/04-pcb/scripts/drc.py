import pcbnew, sys, re, collections
import wx; wx.DisableAsserts()  # KiCad 9: a wxDateTime assert dialog in WriteDRCReport blocks unattended runs
b = pcbnew.LoadBoard(sys.argv[1]); out = sys.argv[2]
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.WriteDRCReport(b, out, pcbnew.EDA_UNITS_MM, True)
t = open(out).read()
c = collections.Counter(re.findall(r"^\[(\w+)\]", t, re.M))
print(dict(c)); print([l for l in t.splitlines() if "**" in l])
