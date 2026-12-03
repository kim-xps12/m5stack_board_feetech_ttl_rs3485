"""Distance from every part body to the board edge (JLCPCB's assembly rule: 2.5 mm or more, THT and SMD alike).

Run with KiCad 9's bundled Python (pcbnew).

    body_edge.py board.kicad_pcb [--min=2.5] [--skip=H] [--cpl=production/cpl_jlcpcb.csv --lands=tools/jlc_land_patterns.pretty]
                 [--allow=FILE]

The body is the bounding box of the footprint's F.Fab drawing. With --cpl / --lands the outline of the JLCPCB
(LCSC) land pattern placed as the CPL says is measured as well (silkscreen and courtyard of the land pattern):
JLCPCB checks with that outline, and it can be larger than the KiCad one. The distance is to the bounding box of
the board outline. Footprints whose reference starts with --skip (mounting holes) are left out.
--allow names a file of accepted exceptions, one per line "REF reason" (a part whose position a standard fixes,
such as the 40-pin header of a Raspberry Pi HAT; JLCPCB may then refuse it for Economic PCBA). They are reported but
do not fail; an exception without a reason is an error.
Exit status 1 when a body is closer than --min and not accepted.
"""
import csv
import sys

import pcbnew

T, F = pcbnew.ToMM, pcbnew.FromMM
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = dict((a[2:].split('=', 1) + [''])[:2] for a in sys.argv[1:] if a.startswith('--'))
b = pcbnew.LoadBoard(args[0])
MIN = float(opt.get('min', 2.5))
SKIP = opt.get('skip', 'H')
ALLOW = {}
if opt.get('allow'):
    for line in open(opt['allow']):
        if line.strip() and not line.startswith('#'):
            ref, _, why = line.strip().partition(' ')
            if not why.strip():
                sys.exit('%s: exception without a reason: %s' % (opt['allow'], line.strip()))
            ALLOW[ref] = why.strip()
e = b.GetBoardEdgesBoundingBox(); w = 0.05          # half the outline line width
L, R, TOP, BOT = T(e.GetLeft()) + w, T(e.GetRight()) - w, T(e.GetTop()) + w, T(e.GetBottom()) - w


def extent(fp, layers):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() in layers:
            q = g.GetBoundingBox()
            xs += [T(q.GetLeft()), T(q.GetRight())]; ys += [T(q.GetTop()), T(q.GetBottom())]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def to_edge(x1, y1, x2, y2):
    return min(x1 - L, R - x2, y1 - TOP, BOT - y2)


parts = [f for f in b.GetFootprints() if not f.GetReference().startswith(SKIP)]
res = []
for f in parts:
    ex = extent(f, (pcbnew.F_Fab, pcbnew.B_Fab))
    if ex:
        res.append((to_edge(*ex), f.GetReference(), 'KiCad F.Fab'))
if 'cpl' in opt and 'lands' in opt:
    rows = {r[0]: r for r in csv.reader(open(opt['cpl']))}
    for f in parts:
        r = rows.get(f.GetReference()); lcsc = f.GetFieldText('LCSC') if f.HasFieldByName('LCSC') else ''
        land = pcbnew.FootprintLoad(opt['lands'], lcsc) if (r and lcsc) else None
        if land is None:
            continue
        land.SetPosition(pcbnew.VECTOR2I(F(float(r[1].rstrip('m'))), F(-float(r[2].rstrip('m')))))
        land.SetOrientationDegrees(float(r[4]))
        ex = extent(land, (pcbnew.F_SilkS, pcbnew.F_CrtYd))
        if ex:
            res.append((to_edge(*ex), f.GetReference(), 'LCSC outline'))
print('board %.1f x %.1f mm' % (R - L, BOT - TOP))
near = [x for x in res if x[0] < MIN]
bad = [x for x in near if x[1] not in ALLOW]
for d, ref, src in sorted(near):
    print('  %s %s %.2f mm (%s)%s' % ('NG' if ref not in ALLOW else 'accepted', ref, d, src,
                                       '' if ref not in ALLOW else ': ' + ALLOW[ref]))
for src in ('KiCad F.Fab', 'LCSC outline'):
    xs = [x for x in res if x[2] == src]
    if xs:
        d, ref, _ = min(xs)
        print('  closest body to the edge (%s): %s %.2f mm' % (src, ref, d))
print('bodies closer than %.1f mm: %d (accepted %d)' % (MIN, len(bad), len(near) - len(bad)))
sys.exit(1 if bad else 0)
