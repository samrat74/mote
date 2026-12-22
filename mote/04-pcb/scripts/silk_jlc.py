"""Make the silkscreen agree with JLCPCB (line >= 0.15 mm, >= 0.15 mm from mask openings and holes). Changes no copper.
Run with the KiCad python: silk_jlc.py in.kicad_pcb out.kicad_pcb
Thin lines get 0.15 mm. A shape that is then too near: ring = larger, line = shorter, pin 1 mark = moved away.
A line with less than 0.3 mm left is deleted (the two short lines of each 0402 part)."""
import collections, math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../06-check/scripts"))
import mask_silk as m
import pcbnew
NM, V = pcbnew.FromMM, pcbnew.VECTOR2I
GAP, KEEP, STEP = NM(m.SILK + 0.005), NM(0.3), NM(0.02)


def main():
    board = pcbnew.LoadBoard(sys.argv[1]); n = collections.Counter(); gone = []
    for cu, mask, silk in m.SIDES:
        stop = m.openings(board, cu, mask) + [(p, m.hole(p)) for p in board.GetPads() if p.HasHole()]
        for ref, g in list(m.silk_items(board, silk)):
            if g.GetClass() != "PCB_SHAPE":
                sys.exit(f"{ref}: silkscreen text found, this script only does shapes")
            if g.GetWidth() < NM(m.LINE):
                g.SetWidth(NM(m.LINE)); n["wider"] += 1
            block = [q for p, q in stop if m.near(p, g, NM(1))]
            bad = lambda: any(m.poly(g, silk).Collide(q, GAP) for q in block)
            if not bad():
                continue
            kind = g.GetShape()
            if kind == pcbnew.SHAPE_T_CIRCLE and not g.IsFilled():
                c, r = g.GetCenter(), g.GetRadius()
                while bad() and g.GetRadius() < r + NM(0.1):
                    g.SetEnd(V(c.x + g.GetRadius() + NM(0.01), c.y))
                n["ring larger"] += 1
            elif kind == pcbnew.SHAPE_T_SEGMENT:
                a, b = g.GetStart(), g.GetEnd(); size = math.hypot(b.x - a.x, b.y - a.y); steps = max(1, int(size // STEP))
                at = lambda k: V(round(a.x + (b.x - a.x) * k / steps), round(a.y + (b.y - a.y) * k / steps))
                run = best = ()
                for k in range(steps + 1):   # longest part that is free
                    g.SetStart(at(k)); g.SetEnd(at(k)); run = () if bad() else (run[0] if run else k, k)
                    best = max(best, run, key=lambda r: r[1] - r[0] if r else -1)
                if best and (best[1] - best[0]) * size / steps >= KEEP:
                    g.SetStart(at(best[0])); g.SetEnd(at(best[1])); n["line shorter"] += 1
                else:
                    g.GetParentFootprint().Delete(g); n["line deleted"] += 1; gone.append(ref); continue
            else:   # solid dot or arrow (pin 1): the shortest move that is sufficient
                for k, a in ((k, a) for k in range(1, 13) for a in range(0, 360, 45)):
                    d = V(round(k * STEP * math.cos(math.radians(a))), round(k * STEP * math.sin(math.radians(a))))
                    g.Move(d)
                    if not bad():
                        n["pin 1 mark moved"] += 1; print(f"{ref} pin 1 mark moved {k * 0.02:.2f} mm")
                        break
                    g.Move(V(-d.x, -d.y))
            if bad():
                sys.exit(f"{ref}: {g.SHAPE_T_asString()} is still too near")
    board.Save(sys.argv[2])
    print(dict(n)); print("deleted lines at:", " ".join(sorted(set(gone))))


if __name__ == "__main__":
    main()
