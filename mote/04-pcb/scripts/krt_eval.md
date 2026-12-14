# KiCadRoutingTools evaluation (rev4e copy, measurement only)

- Repo: https://github.com/atomic14/KiCadRoutingTools cloned to `tmp_test/krt/repo`
- Commit: `6ab59a6a97f7bc489f72cc965a4dba4a1ce29f72` (2026-07-11)
- Module source: release v0.24.18 of drandyhaas/KiCadRoutingTools (prebuilt grid_router.pyd, Python 3.11).
- License: MIT (permissive)
- Board rules: Default netclass clearance 0.10 mm (Power 0.11, USB 0.15); never lowered.
- Open nets from `scripts/opens.py rev4e/drc-step4.txt`: +13V_OLED, CC1, CC2,
  CODEC_GPIO1, CODEC_MICBIAS, GND, OLED_DC, PDM_CLK_TXD0, SD_CMD, SD_D2,
  SD_SW_CT, SPK_P, SPK_P_OUT, SYS, USB_C_DN, VBAT, WHEEL_1 (17 nets, 23 opens).

## Dependencies
- numpy, shapely: already in KiCad 9 python (2.4.1 / 2.2.0).
- scipy: NOT in KiCad 9 python; installed into `tmp_test/krt/venv` (1.17.1).
- Rust router module `grid_router`: prebuilt `grid_router.pyd` v0.24.18 is present
  (built for Python 3.11). The checked-out source is older (Cargo.toml 0.17.4);
  its version gate was aligned to 0.24.18 to run the supplied binary. Binary and
  source are incompatible (Rust API + Python diffs), so b1/b3/b4 fail. Pure-Python
  checkers work.

## Commands (run from `mote/04-pcb/tmp_test/krt`)
- Copy: `cp rev4e/mote.kicad_pcb|.kicad_pro|.kicad_dru tmp_test/krt/b0.kicad_*`
- b1: `cd repo && ../venv/Scripts/python.exe route_disconnected_planes.py ../b0.kicad_pcb ../b1.kicad_pcb --nets GND --plane-layers In1.Cu`
- b2: `cd repo && <kicad python> check_connected.py ../b0.kicad_pcb > ../b2_check_connected.txt`
- b3: `cd repo && ../venv/Scripts/python.exe route.py ../b0.kicad_pcb ../b3.kicad_pcb --nets +13V_OLED CC1 CC2 CODEC_GPIO1 CODEC_MICBIAS GND OLED_DC PDM_CLK_TXD0 SD_CMD SD_D2 SD_SW_CT SPK_P SPK_P_OUT SYS USB_C_DN VBAT WHEEL_1 --clearance 0.1` (MAX_RIPUP=3 default)
- b4: b1 then b3 on fresh b0 copy.
- DRC: `<kicad python> mote/04-pcb/scripts/drc.py <board> <out.txt>`

## Results
| board | unconnected | clearance | hole_clearance | track_dangling | copper_edge_clearance | other new types vs b0 |
|---|---|---|---|---|---|---|
| b0 | 23 | 0 | 3 | 9 | 40 | silk_over_copper 2, silk_overlap 4 (baseline) |
| b1 | 19 | 0 | 3 | 9 | 40 | track_width 50 (0.15 mm drawn vs 0.2 mm min; old source crashed, repo2 v0.24.18 ran) |
| b2 | 23 (b0 unchanged) | 0 | 3 | 9 | 40 | none (same as b0) |
| b3 | no board saved: EXIT=1 | - | - | - | - | gap (112.751,134.578)->(111.750,119.362) no route (15.25 mm), net CODEC_MICBIAS unrecovered; run died before write |
| b1w | 19 | 0 | 3 | 9 | 40 | track_width 23 (down from 50; `--escalation off`, pad-entry neck still 0.15 mm) |
| b1x | 19 | 12 | 3 | 9 | 40 | b1w with all 23 GND tracks <0.2 mm set to 0.2 mm (Opus): track_width 0, clearance 12 new |
| b4 | not rerun this round | - | - | - | - | b1 now succeeds under repo2; b1+b3 not measured |

## b1w flag (repair_planes.py)
`--escalation off` (fab_tiers add_fab_tier_args): never narrows below the net's own width;
`--min-track-width` default is already 0.2. Result: track_width 50 -> 23, no other change.
Remaining 23 are pad-entry necks (short 0.15 mm edges, 2.0 mm allowance) still present.

## b3p flag (route.py)
No flag to save the board when some nets fail (no partial/keep-going/best-effort option in
argparse). route.py already always writes the output file (docs/configuration.md:28); b3 saved
nothing because the run exited 1 in the rescue pass before writing. Skipped per FIX.md.

## b2 connectivity checker on b0
`check_connected.py`: 20 issues = 1 unrouted net (CODEC_MICBIAS) + 19 connectivity
issues (+13V_OLED, CC1, CC2, CODEC_GPIO1, GND [4 pads on SW1], KEY_CENTER, OLED_DC,
PDM_CLK_TXD0, SD_CMD, SD_D2, SD_SW_CT, SPK_P, SPK_P_OUT, SYS, USB_C_DN, VBAT,
WHEEL_0, WHEEL_1, WHEEL_2). It does NOT flag the 6 GND plane-zone opens that
KiCad DRC lists (GND zone vs zone/In1.Cu); net lists differ from DRC's 23 opens
(e.g. it adds KEY_CENTER/WHEEL_0/WHEEL_2, lacks GND plane-split opens).
b0 DRC matches rev4e/drc-step4.txt exactly (9/3/40/23 + 2 silk_over_copper, 4 silk_overlap).

## Verdict (Opus)
Router (route.py) unusable here: dies on CODEC_MICBIAS before writing. Plane repair (b1w) closes 4 GND opens
but no version is DRC-clean as a whole. Next: adopt b1w repairs one by one under the Step 4b accept rule (krt_adopt).
