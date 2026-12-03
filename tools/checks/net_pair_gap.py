"""Smallest gap between two nets on each copper layer (tracks, vias, pads, copper shapes; zone fill excluded),
and how much of net B's track length lies within 0.5 mm of net A (the two running side by side).

    net_pair_gap.py board.kicad_pcb netA netB [--min=0.5] [--max-run=1.0]
Exit status 1 when the gap is below --min or the side-by-side length exceeds --max-run (mm), when given.
Use it for nets that must stay apart, e.g. servo power and the logic supply: /BAT +3.3V."""
import sys, math, pcbnew
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
b = pcbnew.LoadBoard(args[0]); A, Bn = args[1], args[2]; T = pcbnew.ToMM; F = pcbnew.FromMM
bad = 0
def items(net, L):
    out = [t for t in b.GetTracks() if t.GetNetname() == net and t.IsOnLayer(L)]
    out += [p for fp in b.Footprints() for p in fp.Pads() if p.GetNetname() == net and p.IsOnLayer(L)]
    out += [d for d in b.GetDrawings() if isinstance(d, pcbnew.PCB_SHAPE) and d.GetLayer() == L and d.GetNetname() == net]
    return out
for L in (pcbnew.F_Cu, pcbnew.B_Cu):
    pa = pcbnew.SHAPE_POLY_SET()
    for it in items(A, L):
        s = pcbnew.SHAPE_POLY_SET(); it.TransformShapeToPolygon(s, L, 0, F(0.002), pcbnew.ERROR_INSIDE); pa.BooleanAdd(s)
    pb = pcbnew.SHAPE_POLY_SET()
    for it in items(Bn, L):
        s = pcbnew.SHAPE_POLY_SET(); it.TransformShapeToPolygon(s, L, 0, F(0.002), pcbnew.ERROR_INSIDE); pb.BooleanAdd(s)
    if pa.IsEmpty() or pb.IsEmpty(): continue
    lo, hi = 0.0, 5.0
    for _ in range(16):
        mid = (lo + hi) / 2; g = pcbnew.SHAPE_POLY_SET(pb); g.Inflate(F(mid), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, F(0.002)); g.BooleanIntersection(pa)
        if g.IsEmpty(): lo = mid
        else: hi = mid
    near = 0.0
    for t in b.GetTracks():
        if t.Type() != pcbnew.PCB_TRACE_T or t.GetNetname() != Bn or t.GetLayer() != L: continue
        s, e = t.GetStart(), t.GetEnd(); n = 200
        k_in = sum(1 for k in range(n + 1) if math.sqrt(pa.SquaredDistance(pcbnew.VECTOR2I(int(s.x + (e.x - s.x) * k / n), int(s.y + (e.y - s.y) * k / n)))) / 1e6 - T(t.GetWidth()) / 2 < 0.5)
        near += T(t.GetLength()) * k_in / (n + 1)
    ng = ('min' in opt and hi < float(opt['min'])) or ('max-run' in opt and near > float(opt['max-run']))
    bad += ng
    print('%s  %s - %s smallest gap %.3f mm, %s track within 0.5 mm of %s: %.1f mm%s' % (b.GetLayerName(L), A, Bn, hi, Bn, A, near, '  NG' if ng else ''))
sys.exit(1 if bad else 0)
