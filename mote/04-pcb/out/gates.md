# P4 gates (tool output)

| Gate | Pass | Result |
|---|---|---|
| G1 netlist compare | PASS | 424 pad-net pairs, 0 diffs, missing parts [] |
| G2 unconnected | FAIL | 39 unconnected |
| G3 DRC errors | FAIL | errors {'copper_edge_clearance': 39, 'courtyards_overlap': 1, 'hole_clearance': 8, 'clearance': 5}; warnings {'lib_footprint_issues': 132} |
| G4 DRC repeat | PASS | 224 vs 224 items |
| G5 power widths | PASS | power segments < 0.3 mm and > 1 mm long: {}; short neck-downs at pads (<= 1 mm): {'BOOST_SW': 2, 'GND': 4, 'VBAT': 3} (0.3 mm outer 1 oz ~1.0 A, inner 0.5 oz ~0.5 A at 10 C rise, IPC-2152 est; SYS/VBAT max ~1 A) |
| G6 plane census | PASS | filled fragments per zone layer/net: {'F.Cu WHEEL_0': 1, 'F.Cu GND': 64, 'F.Cu WHEEL_2': 1, 'F.Cu WHEEL_1': 1, 'F.Cu +3V3': 5} (see layer PNGs) |
| G7 USB pair | FAIL | lengths {'USB_DP': 23.42, 'USB_DN': 23.12, 'USB_C_DP': 4.31, 'USB_C_DN': 7.64}; total D+ vs D- mismatch 3.03 mm (limit 0.15); 12 Mb/s FS so 90 ohm is not critical |
| G9 fit (2D keep-outs) | FAIL | 11 back-side keep-outs checked; intrusions: ['U7 in speaker_1511', 'U13 in LRA_VG0832012']; 3D height check NOT run (no 3D models in cloud KiCad 7) |
| G12 BOM/CPL | FAIL | 61 BOM lines; parts with no LCSC number (consign or add): ['C10', 'C12', 'C13', 'C14', 'C15', 'C16', 'C17', 'C18', 'C19', 'C24', 'C25', 'C27', 'C4', 'C5', 'C8', 'E1', 'FB1', 'FB2', 'J2', 'J4', 'J6', 'L1', 'L2', 'LS1', 'M1', 'R11', 'R18', 'R19', 'R20', 'R27', 'R34', 'R35', 'R8', 'R9', 'RT1', 'SW1', 'SW2', 'SW3', 'SW4', 'SW5']. CPL rotations are KiCad values: JLCPCB rotation offsets must be checked in their viewer (est) |
