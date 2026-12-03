#!/usr/bin/env python3
"""Draw the dimension drawing of the board (outline, corner radius, mounting hole positions and diameter).

Run with the Python bundled with KiCad 9 (it provides pcbnew), from anywhere:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
        tools/render_dimensions.py

Every number is read from the board file, not typed in: the outline from the lines and arcs on Edge.Cuts, the
corner radius from its arcs, the holes from the pads of the footprints H1-H4. The front silkscreen is drawn in
light grey so that the drawing shows which way up the board is. Writes docs/images/dimensions.png (and the SVG it
is made from to a temporary folder). Needs rsvg-convert (librsvg; RSVG_CONVERT overrides its path) and a font
with Japanese glyphs (Hiragino Sans on macOS).
"""
import math
import os
import shutil
import subprocess
import sys
import tempfile

import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(ROOT, 'm5stack_board_feetech_ttl_rs3485.kicad_pcb')
OUT = os.path.join(ROOT, 'docs', 'images', 'dimensions.png')
RSVG = os.environ.get('RSVG_CONVERT') or shutil.which('rsvg-convert') or '/opt/homebrew/bin/rsvg-convert'
WIDTH_PX = 2000
FONT = "'Hiragino Sans', 'Hiragino Kaku Gothic ProN', 'Noto Sans CJK JP', sans-serif"

T = pcbnew.ToMM
board = pcbnew.LoadBoard(BOARD)


def fmt(v):
    """A length as drawings print it: one decimal place, two when the value needs them."""
    return '%.1f' % v if abs(v * 10 - round(v * 10)) < 1e-6 else '%.2f' % v


# ---- geometry from the board (board coordinates in mm, y down)
lines, arcs = [], []
for d in board.GetDrawings():
    if d.GetLayer() != pcbnew.Edge_Cuts:
        continue
    if d.GetShape() == pcbnew.SHAPE_T_SEGMENT:
        lines.append(((T(d.GetStart().x), T(d.GetStart().y)), (T(d.GetEnd().x), T(d.GetEnd().y))))
    elif d.GetShape() == pcbnew.SHAPE_T_ARC:
        arcs.append(((T(d.GetCenter().x), T(d.GetCenter().y)), T(d.GetRadius())))
    else:
        sys.exit('Edge.Cuts: shape %s is not handled' % d.GetShapeStr())
xs = [p[0] for seg in lines for p in seg]
ys = [p[1] for seg in lines for p in seg]
X0, X1, Y0, Y1 = min(xs), max(xs), min(ys), max(ys)
W, H = X1 - X0, Y1 - Y0
radii = sorted({round(r, 4) for _, r in arcs})
if len(arcs) != 4 or len(radii) != 1:
    sys.exit('expected four corner arcs of one radius, found %d arcs with radii %s' % (len(arcs), radii))
R = radii[0]

holes = []
for f in board.GetFootprints():
    if f.GetReference().startswith('H'):
        for p in f.Pads():
            holes.append((T(p.GetPosition().x) - X0, T(p.GetPosition().y) - Y0, T(p.GetDrillSize().x),
                          p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH))
if len(holes) != 4 or len({round(h[2], 4) for h in holes}) != 1:
    sys.exit('expected four mounting holes of one diameter, found %s' % holes)
hx = sorted({round(h[0], 4) for h in holes})
hy = sorted({round(h[1], 4) for h in holes})
if len(hx) != 2 or len(hy) != 2:
    sys.exit('the mounting holes are not on a rectangle: %s' % holes)
D = holes[0][2]
npth = all(h[3] for h in holes)

# ---- front silkscreen as polygons (board coordinates shifted to the board's top-left corner)
silk = pcbnew.SHAPE_POLY_SET()
err = pcbnew.FromMM(0.005)
items = list(board.GetDrawings())
for f in board.GetFootprints():
    items += list(f.GraphicalItems())
    items += [fld for fld in f.GetFields() if fld.IsVisible()]
for it in items:
    if it.GetLayer() != pcbnew.F_SilkS:
        continue
    if isinstance(it, (pcbnew.PCB_TEXT, pcbnew.PCB_FIELD)):
        it.TransformTextToPolySet(silk, 0, err, pcbnew.ERROR_INSIDE)
    else:
        it.TransformShapeToPolygon(silk, pcbnew.F_SilkS, 0, err, pcbnew.ERROR_INSIDE)
silk.Simplify()


def poly_path(ps):
    out = []
    for i in range(ps.OutlineCount()):
        for chain in [ps.Outline(i)] + [ps.Hole(i, j) for j in range(ps.HoleCount(i))]:
            pts = [chain.CPoint(k) for k in range(chain.PointCount())]
            out.append('M' + ' L'.join('%.3f,%.3f' % (T(p.x) - X0, T(p.y) - Y0) for p in pts) + ' Z')
    return ' '.join(out)


# ---- SVG in mm, origin at the board's top-left corner
LW, THIN, TXT, ARROW = 0.16, 0.10, 1.5, 1.1    # outline and dimension line widths, text height, arrow length [mm]
G1, G2 = 4.5, 9.5                                # distance of the first and second dimension rows from the board
VB = (-G2 - 4.0, -G2 - 3.0, W + G2 + 26.0, H + G2 + 13.0)   # left, top, width, height
svg = []


def line(x1, y1, x2, y2, w=THIN, dash=None):
    style = ' stroke-dasharray="%s"' % dash if dash else ''
    svg.append('<line x1="%.3f" y1="%.3f" x2="%.3f" y2="%.3f" stroke="black" stroke-width="%.3f"%s/>'
               % (x1, y1, x2, y2, w, style))


def arrow(x, y, ux, uy):
    """A filled arrowhead with its tip at (x, y) pointing along (ux, uy)."""
    bx, by = x - ux * ARROW, y - uy * ARROW
    px, py = -uy * ARROW * 0.3, ux * ARROW * 0.3
    svg.append('<polygon points="%.3f,%.3f %.3f,%.3f %.3f,%.3f" fill="black"/>'
               % (x, y, bx + px, by + py, bx - px, by - py))


def text(x, y, s, size=TXT, anchor='middle', rot=0):
    tr = ' transform="rotate(%d %.3f %.3f)"' % (rot, x, y) if rot else ''
    svg.append('<text x="%.3f" y="%.3f" font-family="%s" font-size="%.3f" text-anchor="%s"%s>%s</text>'
               % (x, y, FONT, size, anchor, tr, s))


def hdim(xa, xb, y, label):
    """Horizontal dimension from xa to xb on the row y, arrows inside, label above the line."""
    line(xa, y, xb, y)
    arrow(xa, y, -1, 0)
    arrow(xb, y, 1, 0)
    text((xa + xb) / 2, y - 0.6, label)


def vdim(ya, yb, x, label):
    """Vertical dimension from ya to yb on the column x, label left of the line, read from the right."""
    line(x, ya, x, yb)
    arrow(x, ya, 0, -1)
    arrow(x, yb, 0, 1)
    text(x - 0.6, (ya + yb) / 2, label, rot=-90)


svg.append('<path d="%s" fill="#b8b8b8" fill-rule="evenodd"/>' % poly_path(silk))
# outline: four lines and four corner arcs as one path, clockwise from the top edge
svg.append('<path d="M%.3f,0 L%.3f,0 A%.3f,%.3f 0 0 1 %.3f,%.3f L%.3f,%.3f A%.3f,%.3f 0 0 1 %.3f,%.3f L%.3f,%.3f '
           'A%.3f,%.3f 0 0 1 0,%.3f L0,%.3f A%.3f,%.3f 0 0 1 %.3f,0 Z" fill="none" stroke="black" stroke-width="%.3f"/>'
           % (R, W - R, R, R, W, R, W, H - R, R, R, W - R, H, R, H, R, R, H - R, R, R, R, R, LW))
for x, y, d, _ in holes:
    svg.append('<circle cx="%.3f" cy="%.3f" r="%.3f" fill="none" stroke="black" stroke-width="%.3f"/>'
               % (x, y, d / 2, LW))
    line(x - d / 2 - 0.8, y, x + d / 2 + 0.8, y, THIN, '1.2,0.4,0.2,0.4')   # centre lines
    line(x, y - d / 2 - 0.8, x, y + d / 2 + 0.8, THIN, '1.2,0.4,0.2,0.4')

# extension lines: board edges and hole centres up to the top rows and left to the left rows
for x in (0, W):
    line(x, -0.8, x, -G2 - 1.0)
for x in hx:
    line(x, min(hy) - D / 2 - 0.8, x, -G1 - 1.0, THIN, '1.2,0.4,0.2,0.4')
for y in (0, H):
    line(-0.8, y, -G2 - 1.0, y)
for y in hy:
    line(min(hx) - D / 2 - 0.8, y, -G1 - 1.0, y, THIN, '1.2,0.4,0.2,0.4')

# the holes are placed by their distance from the edges only; the hole spacing is not dimensioned (user's choice)
hdim(0, hx[0], -G1, fmt(hx[0]))
hdim(hx[1], W, -G1, fmt(W - hx[1]))
hdim(0, W, -G2, fmt(W))
vdim(0, hy[0], -G1, fmt(hy[0]))
vdim(hy[1], H, -G1, fmt(H - hy[1]))
vdim(0, H, -G2, fmt(H))

# leaders: hole diameter from the lower right hole, corner radius from the upper right corner
x, y = hx[1], hy[1]
sx, sy = x + D / 2 * math.cos(math.radians(45)), y + D / 2 * math.sin(math.radians(45))
ex, ey = W + 4.0, H + 3.0
line(sx, sy, ex, ey)
arrow(sx, sy, (sx - ex) / math.hypot(sx - ex, sy - ey), (sy - ey) / math.hypot(sx - ex, sy - ey))
line(ex, ey, ex + 8.0, ey)
text(ex + 0.3, ey - 0.6, '4 × φ%s' % fmt(D), anchor='start')
text(ex + 0.3, ey + 2.0, '%s，M3 のねじ用' % ('めっきなし' if npth else 'めっきあり'), size=1.3, anchor='start')
cx, cy = W - R, R
sx, sy = cx + R * math.cos(math.radians(-45)), cy + R * math.sin(math.radians(-45))
ex, ey = W + 4.0, -3.0
line(sx, sy, ex, ey)
arrow(sx, sy, (sx - ex) / math.hypot(sx - ex, sy - ey), (sy - ey) / math.hypot(sx - ex, sy - ey))
line(ex, ey, ex + 8.0, ey)
text(ex + 0.3, ey - 0.6, '4 × R%s' % fmt(R), anchor='start')

text(VB[0] + 1.0, VB[1] + VB[3] - 1.2, '単位：mm．表（部品の面）から見た図．灰色は表のシルク．', size=1.3, anchor='start')

doc = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="%.3f %.3f %.3f %.3f" width="%.3fmm" height="%.3fmm">\n'
       '<rect x="%.3f" y="%.3f" width="%.3f" height="%.3f" fill="white"/>\n%s\n</svg>\n'
       % (VB + (VB[2], VB[3]) + VB + ('\n'.join(svg),)))
tmp = tempfile.mkdtemp()
src = os.path.join(tmp, 'dimensions.svg')
open(src, 'w', encoding='utf-8').write(doc)
subprocess.run([RSVG, '-w', str(WIDTH_PX), '-b', 'white', src, '-o', OUT], check=True)
print('outline %s x %s mm, corner R%s, holes %d x %s mm %s at x %s, y %s from the top-left corner'
      % (fmt(W), fmt(H), fmt(R), len(holes), fmt(D), 'NPTH' if npth else 'PTH', [fmt(v) for v in hx], [fmt(v) for v in hy]))
print('wrote', OUT, '(SVG: %s)' % src)
