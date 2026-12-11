# Mote keys (A1, 11 Dec 2026, 00:25 GMT) - for A2 (case) and B (PCB)

## Side keys SW2, SW3, SW4 (E26): Panasonic EVP-AKE31A
- Type: SMD, right angle, **side push**, **IP67** (sealed by the maker), snap action, SPST-NO.
- Body outline: **3.9 mm (along the board edge) x 2.9 mm (into the board, with bracket) x 1.6 mm high** above the board (Panasonic EVP-AK series; DigiKey "outline 3.90 x 2.05 mm", "actuator length 2.90 mm").
- Push plate: on the long face that is at the board edge. The plate must sit at the board edge or up to 0.3 mm past it (P4: check the land drawing).
- Force 1.6 N, travel 0.12 mm (short). Life 500,000 cycles. 20 mA / 15 V.
- Case (A2): a plunger in the side wall pushes the plate straight in. Plunger travel to the plate: 0.12 mm switch travel + about 0.2 mm free play. Seal the plunger with an O-ring or a silicone boot, or use a thin flexible wall (0.6-0.8 mm PETG web). The switch itself is IP67, so a leak at the plunger does not reach the contacts, but the case must still be sealed.
- Height centre of the push plate: about 0.8 mm above the board top (back) face (est, from 1.6 mm body). Board is 1.0 mm thick.
- Stock: LCSC 305 pcs (findchips, seen 11 Dec 2026; undated), other distributors 3,000-11,000. Price about $0.18 at 5 pcs. JLCPCB class: check; consign if not stocked.
- Second choice: Panasonic EVP-AT1L1B000 (edge mount, IP67, 4.2 x 1.73 mm, 1.0 N, 0.08 mm travel; DigiKey 563).

## Centre key SW1: metal snap dome on F.Cu pads (CR-P4-4)
- 4-leg stainless dome, 4 mm diameter, about 1.6 N (for example Snaptron F04 class or a generic "4 mm 4-leg 160 gf" dome; part number at P6).
- PCB: centre pad (KEY_CENTER) diameter 1.5 mm, outer ring pad (GND) for the legs; dome held by a polyester tape (about 0.1 mm).
- Total height above F.Cu: about 0.5 mm (dome 0.3-0.4 mm + tape). The wheel centre hole (12 mm) is the dome area.
- The front wall over the dome must flex (thin centre button area) or have a small actuator nub.
