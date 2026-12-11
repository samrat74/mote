import pcbnew, sys, collections
b = pcbnew.LoadBoard(sys.argv[1]); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.BuildConnectivity()
c = b.GetConnectivity(); print("unconnected", c.GetUnconnectedCount(True))
nets = collections.Counter()
for net in b.GetNetsByName().values() if False else []: pass
cnt = collections.Counter()
for e in c.GetRatsnestForNet(0).GetEdges() if False else []: pass
for code, n in b.GetNetsByNetcode().items():
    if code == 0: continue
    rn = c.GetRatsnestForNet(code)
    if rn and rn.GetEdges(): cnt[n.GetNetname()] = len([e for e in rn.GetEdges() if not e.IsVisible() is False])
print(sorted(cnt.items(), key=lambda x: -x[1])[:60])
