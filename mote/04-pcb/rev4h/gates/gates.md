# P4 gates (tool output)

| Gate | Pass | Result |
|---|---|---|
| G1 netlist compare | PASS | 430 pad-net pairs, 0 diffs, missing parts [] |
| G2 unconnected | PASS | 0 unconnected |
| G3 DRC errors | FAIL | errors {'copper_edge_clearance': 6}; warnings {'via_dangling': 3, 'track_dangling': 2, 'lib_footprint_issues': 3} |
| G4 DRC repeat | PASS | 14 vs 14 items |
| G5 power widths | PASS | battery minus J2 to R8 wide enough: True; inner-layer SYS/VBAT/VBUS runs < 0.8 mm wide and > 1 mm long (length, mm): {}; SYS/VBAT/VBUS segments < 0.4 mm and > 1 mm: {} (plan: >= 0.4 or pour); other power segments < 0.3 mm and > 1 mm long: {}; short neck-downs at pads (<= 1 mm): {'+13V_OLED': 2, 'GND': 42, 'SPK_M': 6, 'SPK_P': 3, 'SYS': 7, 'VBAT': 10, 'VBUS': 3} (0.3 mm outer 1 oz ~1.0 A, inner 0.5 oz ~0.5 A at 10 C rise, IPC-2152 est; SYS/VBAT max ~1 A) |
| G6 plane census | PASS | filled fragments per zone layer/net: {'F.Cu GND': 112, 'F.Cu WHEEL_2': 1, 'F.Cu WHEEL_1': 1, 'F.Cu WHEEL_0': 1, 'F.Cu +3V3': 9} (see layer PNGs) |
| G7 USB pair | PASS | lengths {'USB_DP': 26.19, 'USB_DN': 23.74, 'USB_C_DP': 7.78, 'USB_C_DN': 10.23}; total D+ vs D- mismatch 0.00 mm (limit 0.15); 12 Mb/s FS so 90 ohm is not critical |
| G8 antenna keep-out | PASS | 0 DRC items in ANT_KEEPOUT |
| G9 fit (2D keep-outs) | PASS | 11 back-side keep-outs checked; intrusions: none; 3D height check NOT run (no 3D models in cloud KiCad 7) |
| G12 BOM/CPL | PASS | 52 BOM lines; parts with no LCSC number (consign or add): []. CPL rotations are KiCad values: JLCPCB rotation offsets must be checked in their viewer (est) |
| G13 parts near their chip | PASS | 28 of 28 coils and capacitors within their limit |
