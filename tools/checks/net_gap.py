"""Smallest gap between copper of different nets (tracks, vias, pads, copper shapes; zone fill excluded), per layer.
Usage: net_gap.py board.kicad_pcb [min_mm=0.2]   (exit 1 if any gap is below min_mm)"""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); T = pcbnew.ToMM; F = pcbnew.FromMM
MIN = float(sys.argv[2]) if len(sys.argv) > 2 else 0.2
items = []
for L in (pcbnew.F_Cu, pcbnew.B_Cu):
    for t in b.GetTracks():
        if t.IsOnLayer(L): items.append((L, t.GetNetCode(), '%s %s' % ('via' if t.Type() == pcbnew.PCB_VIA_T else 'track', t.GetNetname()), t))
    for fp in b.Footprints():
        for p in fp.Pads():
            if p.IsOnLayer(L) and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                items.append((L, p.GetNetCode(), '%s.%s %s' % (fp.GetReference(), p.GetNumber(), p.GetNetname()), p))
    for d in b.GetDrawings():
        if isinstance(d, pcbnew.PCB_SHAPE) and d.GetLayer() == L and d.GetNetCode() > 0:
            items.append((L, d.GetNetCode(), 'chamfer %s' % d.GetNetname(), d))
polys = []
for L, n, name, it in items:
    s = pcbnew.SHAPE_POLY_SET(); it.TransformShapeToPolygon(s, L, 0, F(0.002), pcbnew.ERROR_INSIDE)
    bb = s.BBox(); polys.append((L, n, name, s, (T(bb.GetLeft()), T(bb.GetTop()), T(bb.GetRight()), T(bb.GetBottom()))))
bad = []; worst = {}
for i in range(len(polys)):
    for j in range(i + 1, len(polys)):
        L1, n1, a, p1, b1 = polys[i]; L2, n2, c, p2, b2 = polys[j]
        if L1 != L2 or n1 == n2: continue
        if b1[0] - b2[2] > 1 or b2[0] - b1[2] > 1 or b1[1] - b2[3] > 1 or b2[1] - b1[3] > 1: continue
        # distance by bisection on inflation
        lo, hi = 0.0, 1.0
        g = pcbnew.SHAPE_POLY_SET(p1); g.Inflate(F(hi), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, F(0.002)); x = pcbnew.SHAPE_POLY_SET(g); x.BooleanIntersection(p2)
        if x.IsEmpty(): continue
        for _ in range(12):
            mid = (lo + hi) / 2
            g = pcbnew.SHAPE_POLY_SET(p1); g.Inflate(F(mid), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, F(0.002)); x = pcbnew.SHAPE_POLY_SET(g); x.BooleanIntersection(p2)
            if x.IsEmpty(): lo = mid
            else: hi = mid
        key = b.GetLayerName(L1)
        if key not in worst or hi < worst[key][0]: worst[key] = (hi, a, c)
        if hi < MIN: bad.append((hi, key, a, c))
for k, (d, a, c) in sorted(worst.items()):
    print('%s smallest gap %.3f mm  (%s / %s)' % (k, d, a, c))
for d, k, a, c in sorted(bad):
    print('  below %.2f: %s %.3f mm  %s / %s' % (MIN, k, d, a, c))
print('gaps below %.2f mm: %d' % (MIN, len(bad)))
sys.exit(1 if bad else 0)
