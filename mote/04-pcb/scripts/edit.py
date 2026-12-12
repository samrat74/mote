#!/usr/bin/env python3
"""Apply hand-routing operations to a board.
Run: edit.py in.kicad_pcb ops.json out.kicad_pcb"""
import sys, json
import pcbnew
import wx
wx.DisableAsserts()  # KiCad 9 shows dialog asserts during connectivity rebuild

MM = pcbnew.FromMM
_REMOVED = []  # removed proxies: BOARD.Remove gives Python ownership, keep alive or GC breaks connectivity


def _mm(v):
    return pcbnew.ToMM(v)


def _find_layer(board, name):
    for i in board.GetEnabledLayers().Seq():
        if pcbnew.LayerName(i) == name:
            return i
    return None


def _find_fp(board, ref):
    for f in board.GetFootprints():
        if f.GetReference() == ref:
            return f
    return None


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _point(p):
    return isinstance(p, (list, tuple)) and len(p) == 2 and _num(p[0]) and _num(p[1])


def _in_box(x, y, box):
    return box[0] <= x <= box[2] and box[1] <= y <= box[3]


def validate(board, ops):
    """Return a plan list, or raise ValueError with a short message."""
    plan = []
    for i, op in enumerate(ops, 1):
        if not isinstance(op, dict):
            raise ValueError(f"op {i}: not an object")
        kind = op.get("op")
        if kind not in ("track", "via", "move", "delete"):
            raise ValueError(f"op {i}: unknown op {kind!r}")
        if kind in ("track", "via", "delete"):
            nv = op.get("net")
            net = board.FindNet(nv) if isinstance(nv, (str, int)) and not isinstance(nv, bool) else None
            if net is None:
                raise ValueError(f"op {i}: unknown net {op.get('net')!r}")
        if kind == "track":
            layer = _find_layer(board, op.get("layer"))
            if layer is None:
                raise ValueError(f"op {i}: unknown layer {op.get('layer')!r}")
            if not _num(op.get("width")) or op["width"] <= 0:
                raise ValueError(f"op {i}: bad width")
            pts = op.get("pts")
            if not isinstance(pts, list) or len(pts) < 2 or not all(_point(p) for p in pts):
                raise ValueError(f"op {i}: pts needs 2+ [x, y] points")
            plan.append((kind, net, layer, op))
        elif kind == "via":
            if not _point(op.get("at")):
                raise ValueError(f"op {i}: bad at point")
            for key in ("size", "drill"):
                if key in op and (not _num(op[key]) or op[key] <= 0):
                    raise ValueError(f"op {i}: bad {key}")
            plan.append((kind, net, op))
        elif kind == "move":
            fp = _find_fp(board, op.get("ref"))
            if fp is None:
                raise ValueError(f"op {i}: unknown ref {op.get('ref')!r}")
            if "to" in op:
                if not _point(op["to"]):
                    raise ValueError(f"op {i}: bad to point")
            elif _num(op.get("dx")) and _num(op.get("dy")):
                pass
            else:
                raise ValueError(f"op {i}: needs to or dx/dy")
            if "rot" in op and not _num(op["rot"]):
                raise ValueError(f"op {i}: bad rot")
            plan.append((kind, fp, op))
        else:
            if not (isinstance(op.get("box"), (list, tuple)) and len(op["box"]) == 4
                    and all(_num(v) for v in op["box"])):
                raise ValueError(f"op {i}: bad box")
            layer = None
            if "layer" in op:
                layer = _find_layer(board, op["layer"])
                if layer is None:
                    raise ValueError(f"op {i}: unknown layer {op['layer']!r}")
            plan.append((kind, net, layer, op))
    return plan


def apply_track(board, net, layer, op):
    pts = op["pts"]
    for p, q in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pcbnew.VECTOR2I(MM(p[0]), MM(p[1])))
        t.SetEnd(pcbnew.VECTOR2I(MM(q[0]), MM(q[1])))
        t.SetWidth(MM(op["width"]))
        t.SetLayer(layer)
        t.SetNet(net)
        board.Add(t)
    return f"track {net.GetNetname()}: added {len(pts) - 1} segments on {op['layer']}"


def apply_via(board, net, op):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(MM(op["at"][0]), MM(op["at"][1])))
    nc = board.GetDesignSettings().m_NetSettings.GetEffectiveNetClass(net.GetNetname())
    v.SetWidth(MM(op["size"]) if "size" in op else nc.GetViaDiameter())
    v.SetDrill(MM(op["drill"]) if "drill" in op else nc.GetViaDrill())
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetNet(net)
    board.Add(v)
    return f"via {net.GetNetname()}: added at ({op['at'][0]:g}, {op['at'][1]:g})"


def apply_move(board, fp, op):
    old = fp.GetPosition()
    if "to" in op:
        new = pcbnew.VECTOR2I(MM(op["to"][0]), MM(op["to"][1]))
    else:
        new = pcbnew.VECTOR2I(old.x + MM(op["dx"]), old.y + MM(op["dy"]))
    fp.SetPosition(new)
    if "rot" in op:
        fp.SetOrientationDegrees(op["rot"])
    return (f"move {fp.GetReference()}: ({_mm(old.x):.3f}, {_mm(old.y):.3f}) -> "
            f"({_mm(new.x):.3f}, {_mm(new.y):.3f})")


def apply_delete(board, net, layer, op):
    box = op["box"]
    removed = skipped = 0
    for t in list(board.GetTracks()):
        if t.GetNetCode() != net.GetNetCode():
            continue
        if layer is not None:
            if t.Type() == pcbnew.PCB_VIA_T:
                if layer not in list(t.GetLayerSet().Seq()):
                    continue
            elif t.GetLayer() != layer:
                continue
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            inside = _in_box(_mm(p.x), _mm(p.y), box)
        elif t.Type() == pcbnew.PCB_TRACE_T:
            s, e = t.GetStart(), t.GetEnd()
            inside = (_in_box(_mm(s.x), _mm(s.y), box)
                      and _in_box(_mm(e.x), _mm(e.y), box))
        else:
            continue
        if not inside:
            continue
        if t.IsLocked():
            skipped += 1
        else:
            board.Remove(t)
            _REMOVED.append(t)
            removed += 1
    return (f"delete {net.GetNetname()}: removed {removed} item(s), "
            f"skipped {skipped} locked")


def unconnected(board):
    board.BuildConnectivity()
    return board.GetConnectivity().GetUnconnectedCount(True)


def main(argv):
    if len(argv) != 4:
        print("usage: edit.py in.kicad_pcb ops.json out.kicad_pcb")
        return 2
    try:
        ops = json.load(open(argv[2], encoding="utf-8"))
    except Exception as e:
        print(f"error: cannot read ops: {e}")
        return 2
    if not isinstance(ops, list):
        print("error: ops.json must be a list")
        return 2
    board = pcbnew.LoadBoard(argv[1])
    try:
        plan = validate(board, ops)
    except ValueError as e:
        print(f"error: {e}")
        return 2
    before = unconnected(board)
    for item in plan:
        kind = item[0]
        if kind == "track":
            print(apply_track(board, item[1], item[2], item[3]))
        elif kind == "via":
            print(apply_via(board, item[1], item[2]))
        elif kind == "move":
            print(apply_move(board, item[1], item[2]))
        else:
            print(apply_delete(board, item[1], item[2], item[3]))
    after = unconnected(board)
    board.Save(argv[3])
    print(f"unconnected before {before} after {after}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
