"""Track ends whose round cap sticks out of the copper they join (KiCad 9's bundled Python).

    track_end_caps.py board.kicad_pcb        (exit 1 if any end sticks out by more than 0.005 mm)

For every track end that is not covered by a pad or via, the outer half of its round cap is sampled; the report
gives how far it lies outside the other copper of the same net on that layer (tracks, pads, vias; zone fill is
ignored). A wide track that ends on the centre line of a narrower one sticks out by half the difference of the
widths: end it inside the narrow track so that the cap is flush with the outer edge.
"""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); T = pcbnew.ToMM; F = pcbnew.FromMM
tracks = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
pads = [p for fp in b.Footprints() for p in fp.Pads()]
def inside_other(pt, layer, net, me):
    v = pcbnew.VECTOR2I(F(pt[0]), F(pt[1]))
    for t in tracks:
        if t is me or t.GetLayer() != layer or t.GetNetCode() != net: continue
        if t.HitTest(v, 0): return True
    for o in vias + pads:
        if o.GetNetCode() == net and o.IsOnLayer(layer) and o.HitTest(v, 0): return True
    return False
worst = []
for t in tracks:
    w = T(t.GetWidth()); L = t.GetLayer(); n = t.GetNetCode()
    s, e = (T(t.GetStart().x), T(t.GetStart().y)), (T(t.GetEnd().x), T(t.GetEnd().y))
    for p, q in ((s, e), (e, s)):
        # covered by a pad/via -> fine
        v = pcbnew.VECTOR2I(F(p[0]), F(p[1]))
        if any(o.GetNetCode() == n and o.IsOnLayer(L) and o.HitTest(v, 0) for o in vias + pads): continue
        dx, dy = p[0] - q[0], p[1] - q[1]; l = math.hypot(dx, dy) or 1; ux, uy = dx / l, dy / l
        # outer half-circle of the cap, slightly inside the true edge (0.01 mm) to avoid rounding noise
        out = 0.0
        for k in range(-80, 81, 5):
            a = math.radians(k)
            cx, cy = ux * math.cos(a) - uy * math.sin(a), ux * math.sin(a) + uy * math.cos(a)
            r = w / 2 - 0.01
            pt = (p[0] + r * cx, p[1] + r * cy)
            if not inside_other(pt, L, n, t):
                # how far outside: step back toward the end point until inside other copper
                for j in range(1, 60):
                    rr = r - j * 0.01
                    if rr <= 0 or inside_other((p[0] + rr * cx, p[1] + rr * cy), L, n, t): break
                out = max(out, (r - rr) if rr > 0 else r)
        if out > 0.005:
            worst.append((out, b.GetLayerName(L), t.GetNetname(), p, w))
for o, L, net, p, w in sorted(worst, reverse=True):
    print('%-5s %-8s end (%.3f, %.3f) w %.2f  cap sticks out %.2f mm' % (L, net, p[0], p[1], w, o))
print('protruding ends:', len(worst))
sys.exit(1 if worst else 0)
