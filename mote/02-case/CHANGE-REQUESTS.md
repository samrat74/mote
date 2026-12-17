# P2 change requests (10 Dec 2026)

| # | File | Change | Reason |
|---|---|---|---|
| CR-P2-1 | requirements R2.1 | Case 52.0 x 77.4 x 15.3 mm (CNC/SLA), 54.2 x 79.6 x 16.1 mm (A1). Width +2 mm on V10. | 603450 cell (CR-4) is 50 mm long. Board parts must sit over the cell. |
| CR-P2-2 | pinmap / P4 | USB-C and jack move to the right wall. | Bottom band holds the speaker and the microSD hatch. |
| CR-P2-3 | requirements R2.6 / BOM | Closed by WROOM-1U + FPC antenna on the bottom wall (cell 18 mm away). P1 adds the FPC antenna part (<= 35 x 8 mm, u.FL, 1.13 mm coax about 80 mm). | Samrat's choice 10 Dec. |
| CR-P2-4 | P1 BOM (A1) | Antenna = Molex **1461530100** (100 mm cable), not 1461530050 (50 mm). Route is about 81 mm (est). | Packer cable check, rev 3b. |
| CR-P2-5 | P4 / B | Side key EVP-AKE31A push plate must be at the board edge (x = 0.2 cavity frame, 0.0 board frame) or up to 0.1 mm past it; plate centre 0.8 mm below the board back face. Plunger stops 0.15 mm short. | Case plunger fit. |
| CR-P2-6 | P4 / B | Mic hole (board 4.6, 7.6): keep 1.8 mm radius of the board front free of copper features higher than 0.1 mm (silicone ring seat). | Sealed mic channel. |
| CR-P2-7 | P1 BOM (ANT1) | Antenna = Molex **2069940100** (15.4 x 6.4 mm, side feed, 100 mm cable), not 1461530100. Supersedes CR-P2-4 part number. Order 2 (one spare). | Rev 3c: clear the microSD socket (Samrat 11 Dec 16:24). |
| CR-P2-8 | P4 (PC session) | Rule area "ANT_KEEPOUT" on all copper layers: board frame x 27.1-44.5, y 0.0-3.0 (no tracks, vias, pours). `board_outline.json` key `antenna_copper_keepout`. Speaker LS1 pads stay as they are. | Antenna 2.4 mm under the board back face, rev 3c. |
| CR-P2-9 | requirements R2.1 | **Waits for Samrat.** Thickness 16.8 mm (CNC/SLA) and 17.6 mm (A1), was 15.3 and 16.1. | The jack SJ-3552B stands 1.28 mm past the board front, under the OLED. Found by the 3D check, 17 Dec. |
