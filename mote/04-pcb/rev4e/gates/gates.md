# P4 gates (tool output)

| Gate | Pass | Result |
|---|---|---|
| G1 netlist compare | PASS | 430 pad-net pairs, 0 diffs, missing parts [] |
| G2 unconnected | FAIL | 18 unconnected |
| G3 DRC errors | FAIL | errors {'copper_edge_clearance': 9, 'hole_clearance': 1, 'items_not_allowed': 18}; warnings {'silk_overlap': 4, 'silk_over_copper': 2, 'lib_footprint_issues': 135, 'via_dangling': 4} |
| G4 DRC repeat | PASS | 191 vs 191 items |
| G5 power widths | PASS | SYS/VBAT/VBUS segments < 0.4 mm and > 1 mm: {} (plan: >= 0.4 or pour); other power segments < 0.3 mm and > 1 mm long: {}; short neck-downs at pads (<= 1 mm): {'BOOST_SW': 2, 'BUCK_SW': 2, 'GND': 8, 'SYS': 4, 'VBAT': 2, 'VBUS': 2} (0.3 mm outer 1 oz ~1.0 A, inner 0.5 oz ~0.5 A at 10 C rise, IPC-2152 est; SYS/VBAT max ~1 A) |
| G6 plane census | PASS | filled fragments per zone layer/net: {'F.Cu GND': 60, 'F.Cu WHEEL_2': 1, 'F.Cu WHEEL_1': 1, 'F.Cu WHEEL_0': 1, 'F.Cu +3V3': 6} (see layer PNGs) |
| G7 USB pair | FAIL | lengths {'USB_DP': 26.19, 'USB_DN': 21.45, 'USB_C_DP': 5.51, 'USB_C_DN': 8.79}; total D+ vs D- mismatch 1.46 mm (limit 0.15); 12 Mb/s FS so 90 ohm is not critical |
| G9 fit (2D keep-outs) | PASS | 11 back-side keep-outs checked; intrusions: none; 3D height check NOT run (no 3D models in cloud KiCad 7) |
| G12 BOM/CPL | PASS | 52 BOM lines; parts with no LCSC number (consign or add): []. CPL rotations are KiCad values: JLCPCB rotation offsets must be checked in their viewer (est) |
