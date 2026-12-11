#!/usr/bin/env python3
"""Export a DSN from a partly routed board (tracks kept, Freerouting continues). Run: redsn.py board.kicad_pcb out.dsn"""
import sys, os, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsnfix import fix_dsn
b = pcbnew.LoadBoard(sys.argv[1])
for z in list(b.Zones()):            # electrode zones off for export (Freerouting may route vias in the ring)
    if z.GetNetname().startswith("WHEEL_"): b.Remove(z)
print("export", pcbnew.ExportSpecctraDSN(b, sys.argv[2])); fix_dsn(sys.argv[2])
