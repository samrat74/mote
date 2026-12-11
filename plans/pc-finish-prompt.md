# Prompt for the PC Claude Code session (KiCad 9): finish the Mote board

Copy everything under the line into the PC session.

---

Finish the Mote PCB rev 4e and make the order pack ready. Reply in ASD-STE100 Simplified Technical English. Use few tokens. Do not write duplicate code: change the scripts that exist.

Hard rules:
- 4 copper layers only. Never 6.
- Ask me before you remove any part. Moving parts is permitted.
- Never make a gate, DRC rule, tolerance or clearance weaker. If a gate script has a bug, fix the bug, log it in 04-pcb/STATUS.md, and show the before/after output.
- Pass or fail only from tool output (gates.py, kicad-cli DRC, fp_table.py, order_files.py). Never from your own reading.
- Log each decision in 04-pcb/STATUS.md (decision table) with the reason.

Steps:
1. `git pull` on main (cloud commit b6e1e64 or later). Read 04-pcb/STATUS.md (section "J5 + SW2-SW4") and plans/pc-kicad9-session-plan.md.
2. Footprints (G11):
   a. Take the new J5 (Mote:Hirose_DM3CS-SF) and SW2-SW4 (Mote:Panasonic_EVP-AKE31A) footprints from 04-pcb/lib/Mote.pretty into rev4e: PCB Editor > Tools > Update Footprints from Library, for J5, SW2, SW3, SW4 only. Keep the positions. The pads moved: delete the old tracks/vias that now hit the pads, then re-route those nets.
   b. J1: apply option A (vendor land exactly, Same Sky drawing, 06-check/footprint-drawings/J1_UJ20.csv), unless I told you a different option. Run fp_table.py to PASS. Log each J1 notch-edge DRC item that stays, by name and position, as an accepted exception in STATUS.md, to check in JLCPCB DFM on 16 Jan. No other DRC exception is permitted.
   c. J3 (Same Sky SJ-3552B-MSMT-TR-67) and U9: add vendor rows to a CSV in 06-check/footprint-drawings/, fix the footprint source (gen_footprints.py or fp_j5_sw.py style) to the vendor land exactly, and run fp_table.py to PASS. Put the vendor PDFs in 06-check/footprint-drawings/ref/.
   d. Run `python 06-check/scripts/test_fp_table.py` (must print ALL TESTS PASS) and fp_table.py on J1, J3, J5, SW (EVP-AKE31A), U9. Write all tables to 06-check/FOOTPRINT-CHECK.md. All must PASS.
3. J1 mechanical: update the USB-C notch in Edge.Cuts to the vendor drawing (9.72 x 5.85 with corner reliefs), and update 02-case (layout.py, then the case scripts) so the case opening matches. Run the case packer and keep 02-case/packer-report.txt current.
4. Routing: route the F1 fast-charge parts (R42, R43, C41, net CC_SENSE) and every open connection. Keep the J5 no-pattern rule areas (J5_NOPAT_*) and ANT_KEEPOUT clear. Move tracks/vias out of ANT_KEEPOUT. Check the J5 card overhang (1.35 mm past the body, F.Fab) and the courtyards of J5 and SW2-SW4.
5. Clear DRC: 0 errors with mote.kicad_dru. Explain each warning type in STATUS.md (via_dangling, silk_over_copper, silk_overlap): fix it, or say why it is safe.
6. G7: tune the USB pair (USB_DP/USB_DN, USB_C_DP/USB_C_DN) to a total D+ vs D- mismatch < 0.15 mm. U2 stays next to J1.
7. Gates: run `gates.py rev4e/mote.kicad_pcb 01-schematic/mote.net <outdir>` and kicad-cli DRC. G1-G9, G11, G12 must PASS (G5 with the inner-layer 0.8 mm F1 rule; G8 = 0 ANT_KEEPOUT items; G9 2D and 3D if possible). G10 is the JLCPCB DFM after upload on 16 Jan: mark it "open, order day". If a gate fails, fix the board and run again. If the same gate fails 3 times with no gain, stop and tell me.
8. Order pack: run 06-check/scripts/order_files.py (G12 PASS), refresh the Gerbers/drill/BOM/CPL and 06-check/ORDER-PACK.md (stencil 0.12 mm: J5 asks t = 0.12, SW asks 0.10-0.12; SW2-SW4 consign; J5 detect is LOW = card in).
9. Commit and push to main with a short message per step. At the end, give me one table: gate, PASS/FAIL, the tool line that shows it, and the list of accepted exceptions (J1 only).
