"""What lies under the screw head / washer of each mounting hole, and inside the copper keep-outs around them.

Run with KiCad 9's bundled Python (pcbnew).

    mounting_holes.py board.kicad_pcb [--prefix=H] [--radius=4.0] [--allow-gnd]
                      [--cpl=production/cpl_jlcpcb.csv --lands=tools/jlc_land_patterns.pretty] [--keepout=washer]

For every footprint whose reference starts with --prefix (the mounting holes), within --radius mm of its centre
(the washer or screw head: an M3 flat washer is 7 mm across (ISO 7089), 9 mm for the large one; 8 mm is a safe
estimate) it reports the nearest
  - part body (bounding box of the F.Fab drawing), and with --cpl / --lands the outline of the JLCPCB (LCSC)
    land pattern placed as the CPL says (that is what JLCPCB assembles, and it can be larger),
  - pad, via, track, copper shape (with its net), zone fill (sampled on a 0.05 mm ring), silkscreen.
Touching the circle is allowed (the check is r < radius). With --allow-gnd copper of the GND net may lie inside
(a hole that grounds the screw); everything else, and all bodies and silkscreen, may not.
With --keepout=<text>, copper of any kind inside a rule area whose name contains <text> is also reported
(pads and copper shapes too: such a rule area usually allows pads, and this does not rely on the DRC).
Exit status 1 when anything is inside.
"""
import csv
import math
import os
import sys

import pcbnew

T, F = pcbnew.ToMM, pcbnew.FromMM
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = dict((a[2:].split('=', 1) + [''])[:2] for a in sys.argv[1:] if a.startswith('--'))
b = pcbnew.LoadBoard(args[0])
PREFIX = opt.get('prefix', 'H')
R = float(opt.get('radius', 4.0))
ALLOW_GND = 'allow-gnd' in opt


def bbox_dist(hx, hy, x1, y1, x2, y2):
    return math.hypot(max(x1 - hx, 0, hx - x2), max(y1 - hy, 0, hy - y2))


def extent(fp, layers):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() in layers:
            q = g.GetBoundingBox()
            xs += [T(q.GetLeft()), T(q.GetRight())]; ys += [T(q.GetTop()), T(q.GetBottom())]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def poly_dist(poly, hx, hy):
    return math.sqrt(poly.SquaredDistance(pcbnew.VECTOR2I(F(hx), F(hy)))) / 1e6


holes = sorted((f for f in b.GetFootprints() if f.GetReference().startswith(PREFIX)), key=lambda f: f.GetReference())
parts = [f for f in b.GetFootprints() if not f.GetReference().startswith(PREFIX)]
lands = {}
if 'cpl' in opt and 'lands' in opt:
    rows = {r[0]: r for r in csv.reader(open(opt['cpl']))}
    for f in parts:
        r = rows.get(f.GetReference())
        lcsc = f.GetFieldText('LCSC') if f.HasFieldByName('LCSC') else ''
        land = pcbnew.FootprintLoad(opt['lands'], lcsc) if (r and lcsc) else None
        if land is not None:
            land.SetPosition(pcbnew.VECTOR2I(F(float(r[1].rstrip('m'))), F(-float(r[2].rstrip('m')))))
            land.SetOrientationDegrees(float(r[4]))
            lands[f.GetReference()] = land
silk = []
for d in b.GetDrawings():
    if d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        silk.append(('text ' + getattr(d, 'GetText', lambda: '')(), d.GetBoundingBox()))
for f in b.GetFootprints():
    for fld in f.GetFields():
        if fld.IsVisible() and fld.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            silk.append(('%s %s' % (f.GetReference(), fld.GetName()), fld.GetBoundingBox()))
    for g in f.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            silk.append(('%s silk' % f.GetReference(), g.GetBoundingBox()))
copper = []   # (kind, name, net, layer, poly)
for L in (pcbnew.F_Cu, pcbnew.B_Cu):
    for t in b.GetTracks():
        if t.IsOnLayer(L):
            s = pcbnew.SHAPE_POLY_SET(); t.TransformShapeToPolygon(s, L, 0, F(0.002), pcbnew.ERROR_INSIDE)
            copper.append(('via' if t.Type() == pcbnew.PCB_VIA_T else 'track', t.GetNetname(), t.GetNetname(), L, s))
    for f in parts:
        for p in f.Pads():
            if p.IsOnLayer(L) and p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
                s = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, L, 0, F(0.002), pcbnew.ERROR_INSIDE)
                copper.append(('pad', '%s.%s' % (f.GetReference(), p.GetNumber()), p.GetNetname(), L, s))
    for d in b.GetDrawings():
        if isinstance(d, pcbnew.PCB_SHAPE) and d.GetLayer() == L:
            s = pcbnew.SHAPE_POLY_SET(); d.TransformShapeToPolygon(s, L, 0, F(0.002), pcbnew.ERROR_INSIDE)
            copper.append(('copper shape', d.GetNetname(), d.GetNetname(), L, s))
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(L) and z.HasFilledPolysForLayer(L):
            copper.append(('fill', 'fill %s' % z.GetNetname(), z.GetNetname(), L, pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(L))))

ok = True
for h in holes:
    hx, hy = T(h.GetPosition().x), T(h.GetPosition().y)
    rows_out, bad = [], []
    ext = [(bbox_dist(hx, hy, *extent(f, (pcbnew.F_Fab,))), f.GetReference()) for f in parts if extent(f, (pcbnew.F_Fab,))]
    if ext:
        rows_out.append(('body', min(ext)))
    lext = [(bbox_dist(hx, hy, *extent(l, (pcbnew.F_SilkS, pcbnew.F_CrtYd))), ref) for ref, l in lands.items()
            if extent(l, (pcbnew.F_SilkS, pcbnew.F_CrtYd))]
    if lext:
        rows_out.append(('body (LCSC outline)', min(lext)))
    for kind in ('pad', 'via', 'track', 'copper shape', 'fill'):
        ds = [(poly_dist(p, hx, hy), name) for k, name, net, L, p in copper
              if k == kind and not (ALLOW_GND and net == 'GND')]
        if ds:
            rows_out.append((kind, min(ds)))
    if silk:
        rows_out.append(('silk', min((bbox_dist(hx, hy, T(q.GetLeft()), T(q.GetTop()), T(q.GetRight()), T(q.GetBottom())), n)
                                     for n, q in silk)))
    bad = [k for k, (d, _) in rows_out if d < R - 1e-3]
    ok &= not bad
    print('%s (%.2f, %.2f) r < %.2f: ' % (h.GetReference(), hx, hy, R) +
          ' | '.join('%s %.2f %s' % (k, d, n) for k, (d, n) in rows_out) + ' -> ' + ('OK' if not bad else 'NG ' + ', '.join(bad)))

if 'keepout' in opt:
    for z in b.Zones():
        if not (z.GetIsRuleArea() and opt['keepout'] in z.GetZoneName()):
            continue
        n = 0
        for kind, name, net, L, p in copper:
            if not z.IsOnLayer(L):
                continue
            x = pcbnew.SHAPE_POLY_SET(p); x.BooleanIntersection(z.Outline())
            if not x.IsEmpty() and x.Area() / 1e12 > 1e-6:
                n += 1; print('  copper inside %s: %s %s %s' % (z.GetZoneName(), b.GetLayerName(L), kind, name))
        ok &= n == 0
        print('%s: %s' % (z.GetZoneName(), 'no copper inside' if n == 0 else '%d copper items inside -> NG' % n))
sys.exit(0 if ok else 1)
