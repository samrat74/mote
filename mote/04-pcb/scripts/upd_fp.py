#!/usr/bin/env python3
"""Update named footprints from a library (keep place/side/nets/fields), then
delete tracks/vias that now touch a new pad or dangle.
Run: upd_fp.py in.kicad_pcb lib.pretty out.kicad_pcb REF[,REF...]
REF=NAME swaps in the library footprint Mote:NAME (same pad numbers).
REF@x;y;rot (KiCad mm, deg) only moves that footprint (no lib reload), with the same cleanup."""
import sys, pcbnew
import wx; wx.DisableAsserts()
CLR, TOL = pcbnew.FromMM(0.10), pcbnew.FromMM(0.001)


def copy_fields(new, old):
    for nf in new.GetFields():
        of = old.GetFieldByName(nf.GetName())
        if of:
            nf.SetText(of.GetText()); nf.SetVisible(of.IsVisible())
            nf.SetLayer(of.GetLayer()); nf.SetPosition(of.GetPosition())


def touches(board, pt, layer, net, skip):
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if (p.GetNetCode() == net and p.IsOnLayer(layer)
                    and p.GetEffectiveShape(layer).Collide(pt, TOL)):
                return True
    for t in board.GetTracks():
        if t is skip or t.GetNetCode() != net:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            if t.IsOnLayer(layer) and t.GetEffectiveShape(layer).Collide(pt, TOL):
                return True
        elif t.GetLayer() == layer and t.GetEffectiveShape(layer).Collide(pt, TOL):
            return True
    for z in board.Zones():
        if z.GetIsRuleArea() or z.GetNetCode() != net or not z.IsOnLayer(layer):
            continue
        poly = z.GetFilledPolysList(layer)
        if poly.OutlineCount() and poly.Collide(pt, TOL):
            return True
    return False


def short_hit(t, pads):
    for p in pads:
        if p.GetNetCode() == t.GetNetCode():
            continue
        for layer in p.GetLayerSet().CuStack():
            if (t.IsOnLayer(layer)
                    and p.GetEffectiveShape(layer).Collide(t.GetEffectiveShape(layer), CLR)):
                return True
    return False


def main():
    brd_path, lib, out, refs = sys.argv[1:5]
    board = pcbnew.LoadBoard(brd_path)
    newfps = []
    for ref in refs.split(','):
        ref, _, mv = ref.strip().partition('@'); ref, _, name = ref.partition('=')
        old = next(f for f in board.GetFootprints() if f.GetReference() == ref)
        if mv:
            x, y, rot = map(float, mv.split(';'))
            old.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
            old.SetOrientationDegrees(rot); newfps.append(old)
            print(f"{ref}: moved to ({x}, {y}) rot {rot}")
            continue
        new = pcbnew.FootprintLoad(lib, name or old.GetFPID().GetLibItemName())
        new.SetFPID(pcbnew.LIB_ID('Mote', name) if name else old.GetFPID()); board.Add(new)
        if old.IsFlipped():
            new.Flip(new.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
        new.SetPosition(old.GetPosition()); new.SetOrientation(old.GetOrientation())
        copy_fields(new, old)
        new.SetReference(old.GetReference()); new.SetValue(old.GetValue())
        new.SetPath(old.GetPath())
        new.SetSheetname(old.GetSheetname()); new.SetSheetfile(old.GetSheetfile())
        oldpads = {}
        for p in old.Pads():
            oldpads.setdefault(p.GetNumber(), p)
        for p in new.Pads():
            num = p.GetNumber()
            if num and num in oldpads:
                p.SetNet(oldpads[num].GetNet())
            elif num:
                print(f"{ref}: pad {num} not on old, no net")
        board.Delete(old); newfps.append(new)
        no_net = [p.GetNumber() or "(blank)" for p in new.Pads() if not p.GetNetCode()]
        kept = sorted({p.GetNetname() for p in new.Pads() if p.GetNetCode()})
        print(f"{ref}: {len(new.Pads())} pads, nets kept {kept}, pads with no net {no_net}")

    pads = [p for f in newfps for p in f.Pads()]
    nt = nv = 0
    for t in list(board.GetTracks()):
        if short_hit(t, pads):
            via = t.Type() == pcbnew.PCB_VIA_T
            board.Delete(t)
            if via:
                nv += 1
            else:
                nt += 1
    nets = {p.GetNetCode() for p in pads} - {0}
    changed = True
    while changed:
        changed = False
        for t in list(board.GetTracks()):
            if t.GetNetCode() not in nets:
                continue
            if t.Type() == pcbnew.PCB_VIA_T:
                live = any(touches(board, t.GetPosition(), l, t.GetNetCode(), t)
                           for l in t.GetLayerSet().CuStack())
            else:
                live = (touches(board, t.GetStart(), t.GetLayer(), t.GetNetCode(), t)
                        and touches(board, t.GetEnd(), t.GetLayer(), t.GetNetCode(), t))
            if not live:
                via = t.Type() == pcbnew.PCB_VIA_T
                board.Delete(t)
                if via:
                    nv += 1
                else:
                    nt += 1
                changed = True
    print(f"cleanup: {nt} tracks, {nv} vias deleted")
    pcbnew.SaveBoard(out, board)


main()
