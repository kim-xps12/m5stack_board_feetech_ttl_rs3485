"""Sharp copper corners on a KiCad board: find them, and fill the concave ones with 45-degree chamfers.

Run with KiCad's bundled Python (pcbnew), KiCad 9.

Check (exit 1 if a sharp corner is left that is not the land shape of a single pad and not in the accepted list):
    pcb_corners.py board.kicad_pcb [--all] [--allow=accepted_corners.txt]
      accepted_corners.txt: one corner per line, "<layer> <x> <y> <reason>", e.g. "F.Cu 140.842 121.904 pour pinch"
Use from a board generator, after the zones are filled (chamfers are filled PCB_SHAPE polygons of the net):
    import pcb_corners
    pcb_corners.fill_concave(board, refill=lambda: pcbnew.ZONE_FILLER(board).Fill(board.Zones()))

What counts as a sharp corner
- The copper of each net on each layer is merged: tracks, arcs, vias, pads, copper shapes and zone fill.
  Vertices closer than SIMPLIFY_TOL to the line through their neighbours (micro-steps of the fill) are dropped.
- A corner is where the outline turns by TURN_MIN (75) degrees or more: interior angles of 105 degrees or less,
  i.e. right angles and acute angles. It is one vertex, or one corner vertex (>= BIG) with the arc steps
  (< ARC) next to it within WINDOW mm, or an arc rounded with a radius below R_MIN (e.g. KiCad's rounding of
  convex fill corners with min_width / 2 when that is small). Vertices between ARC and BIG (the 45 degree
  bends at both ends of a chamfer) stand alone, so a chamfer is not counted as a corner.
- A concave corner whose edge on one side is shorter than STEP_MAX and then turns the other way by TIGHT_TURN
  within TIGHT_PATH (a track meeting a pad just before the pad's small rounded corner) is a small step, not a
  corner. A straight edge meeting a gentle arc (a spoke meeting a round or oval pad) is a corner.
- Each corner is labelled convex (copper fills the small angle) or concave (the small angle is empty) and with
  the kinds of object that meet there: track, via, pad-smd, pad-tht, shape, fill.

How concave corners are filled (fill_concave)
- The two leg ends are found by walking LEG mm along the actual outline from the corner (so they lie on the
  copper edge also where an edge is an arc). The chamfer shape is the chord between them, then straight into
  the copper (DEEP mm) at both ends and at the corner: it covers the region between the chord and the outline,
  crosses the outline only at the two leg ends (no hairline slivers) and overlaps the copper (a shape that only
  touches along a line is not connected for KiCad).
- LEG is LEG_WIDE next to tracks >= 1.0 mm, LEG_MID next to tracks >= 0.5 mm or through-hole pads, LEG_THIN
  otherwise, and at most 0.45 x a straight edge that ends in another corner (both ends of a short relief spoke).
- A chamfer is shrunk (x0.7) until it keeps CLEAR_MIN (or the netclass clearance, if larger) from copper of other
  nets and the copper-to-edge clearance from the board outline, its chord lies outside the copper, and a local
  re-check within VERIFY_R mm shows the corner gone and no new sharp corner; below LEG_MIN it is dropped.
- Corners made by earlier chamfers are never chamfered again. Zones are refilled after each pass.
Convex corners are not changed: those of your own shapes (rule areas, notches) are fixed in their outlines;
those KiCad's fill makes where two clearance outlines meet are not acid traps and KiCad cannot chamfer them.
"""
import sys, math, collections
import pcbnew

TURN_MIN = 75.0      # deg within WINDOW counts as a corner (interior angle 105 deg or less: right and acute angles)
WINDOW = 0.2         # mm of outline path
ARC = 30.0           # deg; a vertex turning less than this is a step of an approximated arc
BIG = 50.0           # deg; a vertex turning at least this much is a corner vertex. Vertices in between
                     # (e.g. the 45 deg bends at both ends of a chamfer) stand alone and never merge
R_MIN = 0.2          # mm; a corner rounded with at least this radius is a fillet, not a sharp corner
LEG_WIDE, LEG_MID, LEG_THIN, LEG_MIN = 0.6, 0.35, 0.25, 0.06
MAX_PASS = 4
CLEAR_MIN = 0.2      # mm; a chamfer keeps at least this much from copper of other nets
STEP_MAX = 0.1       # mm; a concave corner whose edge on one side is shorter than this and then turns the
TIGHT_TURN, TIGHT_PATH = 60.0, 0.3   # other way by TIGHT_TURN within TIGHT_PATH mm is a small step, not a corner
VERIFY_R = 0.6       # mm; a chamfer may not create a new sharp corner within this distance
MATCH = 0.06         # mm; a corner after a chamfer within this of one before is the same corner
DEEP = 0.05          # mm; how far a chamfer shape reaches into the copper it joins
EPS = 0.02           # mm; an object meets a corner if its outline is this close
SIMPLIFY_TOL = 0.005 # mm; outline vertices closer than this to the line through their neighbours are dropped

T = pcbnew.ToMM
F = pcbnew.FromMM
MAXERR = F(0.002)


def _poly(item, layer):
    s = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(s, layer, 0, MAXERR, pcbnew.ERROR_INSIDE)
    return s


def _simplify(q, tol=SIMPLIFY_TOL):
    """Drop vertices that lie within tol of the segment between their current neighbours (micro-steps of the
    fill). Each pass removes no two adjacent vertices; passes repeat until nothing changes."""
    def segdist(c, a, d):
        dx, dy = d[0] - a[0], d[1] - a[1]; L2 = dx * dx + dy * dy
        t = 0.0 if L2 < 1e-18 else max(0.0, min(1.0, ((c[0] - a[0]) * dx + (c[1] - a[1]) * dy) / L2))
        return math.hypot(c[0] - a[0] - t * dx, c[1] - a[1] - t * dy)
    while len(q) > 3:
        n = len(q); drop = set()
        for i in range(n):
            if len(drop) >= n - 3:
                break
            if (i - 1) % n in drop or (i + 1) % n in drop:
                continue
            if segdist(q[i], q[i - 1], q[(i + 1) % n]) < tol:
                drop.add(i)
        if not drop:
            break
        q = [p for i, p in enumerate(q) if i not in drop]
    return q


def _chains(poly):
    out = []
    for oi in range(poly.OutlineCount()):
        for ch in [poly.Outline(oi)] + [poly.Hole(oi, h) for h in range(poly.HoleCount(oi))]:
            pts = [(T(ch.CPoint(k).x), T(ch.CPoint(k).y)) for k in range(ch.PointCount())]
            q = [p for i, p in enumerate(pts) if math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 1e-4]
            q = _simplify(q)
            if len(q) >= 3:
                out.append(q)
    return out


def _edge_dist(chs, x, y):
    best = 1e9
    for pts in chs:
        for i in range(len(pts)):
            (ax, ay), (bx, by) = pts[i - 1], pts[i]
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            u = 0 if L2 == 0 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
            best = min(best, math.hypot(x - ax - u * dx, y - ay - u * dy))
    return best


def collect(board):
    """(layer, netcode) -> list of (kind, name, poly, width_mm)."""
    items = collections.defaultdict(list)
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        for t in board.GetTracks():
            if not t.IsOnLayer(L):
                continue
            kind = 'via' if t.Type() == pcbnew.PCB_VIA_T else 'track'
            w = T(t.GetWidth(L)) if kind == 'via' else T(t.GetWidth())
            items[(L, t.GetNetCode())].append((kind, '%s %s' % (kind, t.GetNetname()), _poly(t, L), w))
        for fp in board.Footprints():
            for p in fp.Pads():
                if not p.IsOnLayer(L) or p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    continue
                kind = 'pad-smd' if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD else 'pad-tht'
                items[(L, p.GetNetCode())].append((kind, '%s.%s' % (fp.GetReference(), p.GetNumber()), _poly(p, L),
                                                   T(min(p.GetSize(L).x, p.GetSize(L).y))))
        for d in board.GetDrawings():
            if isinstance(d, pcbnew.PCB_SHAPE) and d.GetLayer() == L and d.GetNetCode() > 0:
                items[(L, d.GetNetCode())].append(('shape', 'shape %s' % d.GetNetname(), _poly(d, L), 0.0))
        for z in board.Zones():
            if z.GetIsRuleArea() or not z.IsOnLayer(L) or not z.HasFilledPolysForLayer(L):
                continue
            items[(L, z.GetNetCode())].append(('fill', 'fill %s' % z.GetNetname(),
                                               pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(L)), 0.0))
    return items


def _union_corners(u):
    """Sharp corners of a merged copper polygon set: list of dicts c, u1, u2, turn, convex, sharp, radius,
    run1, run2, chain, idx. Small steps (see STEP_MAX) are left out."""
    out = []
    for q in _chains(u):
        m = len(q)
        seg = [math.hypot(q[(i + 1) % m][0] - q[i][0], q[(i + 1) % m][1] - q[i][1]) for i in range(m)]
        turn = []
        for i in range(m):
            a, c, d = q[i - 1], q[i], q[(i + 1) % m]
            v1 = (c[0] - a[0], c[1] - a[1]); v2 = (d[0] - c[0], d[1] - c[1])
            turn.append(math.degrees(math.atan2(v1[0] * v2[1] - v1[1] * v2[0], v1[0] * v2[0] + v1[1] * v2[1])))
        used = set()
        for i in range(m):
            if i in used or abs(turn[i]) < 1.0:
                continue
            # cluster of same-sign turns within WINDOW of path starting at i. Arc steps (< ARC) merge with
            # each other and with at most one corner vertex (>= BIG); vertices in between (the 45 deg bends
            # at both ends of a chamfer) stand alone.
            tot, j, path, members = turn[i], i, 0.0, [i]
            nbig = 1 if abs(turn[i]) >= BIG else 0
            mid = ARC <= abs(turn[i]) < BIG
            while not mid:
                k = (j + 1) % m
                if k == i or path + seg[j] > WINDOW or abs(turn[k]) < 1.0 or (turn[k] > 0) != (turn[i] > 0):
                    break
                if ARC <= abs(turn[k]) < BIG:
                    break
                if abs(turn[k]) >= BIG:
                    if nbig: break
                    nbig = 1
                path += seg[j]; tot += turn[k]; j = k; members.append(k)
            if abs(tot) < TURN_MIN:
                continue
            if len(members) > 1 and not nbig:   # pure arc: estimate the radius from the path between the members
                radius = path * len(members) / (len(members) - 1) / math.radians(abs(tot))
                if radius >= R_MIN:
                    used.update(members); continue
            else:
                radius = 0.0
            used.update(members)
            ic = max(members, key=lambda n: abs(turn[n]))
            c = q[ic]
            a = q[(members[0] - 1) % m]; d = q[(members[-1] + 1) % m]
            first, last = q[members[0]], q[members[-1]]
            v1 = (first[0] - a[0], first[1] - a[1]); v2 = (d[0] - last[0], d[1] - last[1])
            l1, l2 = math.hypot(*v1), math.hypot(*v2)
            if l1 < 1e-6 or l2 < 1e-6:
                continue
            u1 = (-v1[0] / l1, -v1[1] / l1); u2 = (v2[0] / l2, v2[1] / l2)
            bx, by = u1[0] + u2[0], u1[1] + u2[1]; bl = math.hypot(bx, by) or 1.0
            convex = u.Contains(pcbnew.VECTOR2I(F(c[0] + 0.01 * bx / bl), F(c[1] + 0.01 * by / bl)))

            def run(start, step):   # straight run from a vertex until the next turn > 5 deg
                n, length = start, 0.0
                for _ in range(m):
                    nxt = (n + step) % m
                    length += seg[n] if step > 0 else seg[nxt]
                    if abs(turn[nxt]) > 5.0:
                        # does the outline then turn the other way by >= TIGHT_TURN within TIGHT_PATH (a small
                        # rounded corner, e.g. of a pad land)?
                        other = (turn[nxt] > 0) != (tot > 0)
                        acc, path2, k2 = 0.0, 0.0, nxt
                        for _ in range(m):
                            if (turn[k2] > 0) != (turn[nxt] > 0) or path2 > TIGHT_PATH:
                                break
                            acc += abs(turn[k2])
                            k_next = (k2 + step) % m
                            path2 += seg[k2] if step > 0 else seg[k_next]
                            k2 = k_next
                        # (length, continues on a curve, then turns the other way around a small radius)
                        return length, abs(turn[nxt]) < 20.0, other and acc >= TIGHT_TURN
                    n = nxt
                return length, False, False
            run1 = run(members[0], -1); run2 = run(members[-1], +1)
            # a concave corner whose edge on one side is shorter than STEP_MAX and then turns the other way around
            # a small radius (a track meeting a pad just before the pad's rounded corner) is a small step, not a
            # visible corner: it is neither counted nor chamfered. A straight edge meeting a gentle arc (a spoke
            # meeting a round or oval pad) is a corner.
            if (not convex) and any(r[0] < STEP_MAX and r[2] for r in (run1, run2)):
                continue
            out.append(dict(c=c, u1=u1, u2=u2, turn=abs(tot), convex=convex, sharp=len(members) == 1 or bool(nbig),
                            radius=radius, run1=run1, run2=run2, chain=q, idx=ic))
    return out


def detect(board):
    """List of corner dicts (see _union_corners) with layer, net, kinds, names, wmax (widest track/pad there)."""
    out = []
    cache = {}
    for (L, net), lst in collect(board).items():
        u = pcbnew.SHAPE_POLY_SET()
        for _, _, p, _ in lst:
            u.BooleanAdd(p)
        u.Simplify()
        for cn in _union_corners(u):
            c = cn['c']
            kinds, names, wmax = set(), [], 0.0
            for kind, name, p, w in lst:
                key = id(p)
                if key not in cache:
                    cache[key] = _chains(p)
                if _edge_dist(cache[key], c[0], c[1]) <= EPS:
                    kinds.add(kind); names.append(name); wmax = max(wmax, w)
            cn.update(layer=L, net=net, kinds=tuple(sorted(kinds)), names=sorted(set(names)), wmax=wmax)
            out.append(cn)
    return out


def _is_pad_shape(cn):
    return len(cn['kinds']) == 1 and cn['kinds'][0].startswith('pad') and len(cn['names']) == 1


def _other_net_copper(board, layer, net):
    s = pcbnew.SHAPE_POLY_SET()
    for (L, n), lst in collect(board).items():
        if L != layer or n == net:
            continue
        for kind, _, p, _ in lst:
            if kind != 'fill':
                s.BooleanAdd(p)
    return s


def _same_net_copper(board, layer, net):
    s = pcbnew.SHAPE_POLY_SET()
    for kind, _, p, _ in collect(board).get((layer, net), []):
        s.BooleanAdd(p)
    return s


def _dist_to(poly, x, y):
    return math.sqrt(poly.SquaredDistance(pcbnew.VECTOR2I(F(x), F(y)))) / 1e6


def _into_copper(poly, p, towards, fallback):
    """Unit normal at p (on the outline, along the segment from `towards` to p) that points into the copper.
    If probing does not find the copper side, use `fallback` (the side opposite the other leg)."""
    tx, ty = p[0] - towards[0], p[1] - towards[1]; tl = math.hypot(tx, ty) or 1.0
    for probe in (0.01, 0.02, 0.04):
        for nx, ny in ((-ty / tl, tx / tl), (ty / tl, -tx / tl)):
            if poly.Contains(pcbnew.VECTOR2I(F(p[0] + probe * nx), F(p[1] + probe * ny))):
                return (nx, ny)
    return fallback


def _away(u, v):
    """Unit vector perpendicular to u, on the side away from v (the copper side of the edge along u)."""
    d = u[0] * v[0] + u[1] * v[1]
    w = (-(v[0] - d * u[0]), -(v[1] - d * u[1])); wl = math.hypot(*w) or 1.0
    return (w[0] / wl, w[1] / wl)


def _walk(q, i, step, dist):
    """Walk `dist` along chain q from vertex i (step +1 forward, -1 backward).
    Returns (end point, list of the chain vertices passed on the way, in walking order)."""
    m = len(q); cur = q[i]; left = dist; passed = []
    for _ in range(m):
        nxt = q[(i + step) % m]
        d = math.hypot(nxt[0] - cur[0], nxt[1] - cur[1])
        if d >= left:
            return (cur[0] + (nxt[0] - cur[0]) * left / d, cur[1] + (nxt[1] - cur[1]) * left / d), passed
        left -= d; cur = nxt; i = (i + step) % m; passed.append(cur)
    return cur, passed


def _improves(copper, shape, c):
    """True if adding `shape` removes the corner at c and makes no new sharp corner within VERIFY_R of it
    (checked on the copper clipped to a box around c)."""
    box = pcbnew.SHAPE_POLY_SET(); box.NewOutline()
    for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        box.Append(F(c[0] + dx * 2 * VERIFY_R), F(c[1] + dy * 2 * VERIFY_R))
    local = pcbnew.SHAPE_POLY_SET(copper); local.BooleanIntersection(box)
    after_u = pcbnew.SHAPE_POLY_SET(local); after_u.BooleanAdd(shape)
    # convex rounded arcs (land shapes of pads, rounding of the fill) are left out: a chamfer cannot make one
    near = lambda k: math.hypot(k['c'][0] - c[0], k['c'][1] - c[1]) < VERIFY_R and (k['sharp'] or not k['convex'])
    before = [k['c'] for k in _union_corners(local) if near(k)]
    after = [k['c'] for k in _union_corners(after_u) if near(k)]
    if any(math.hypot(a[0] - c[0], a[1] - c[1]) < 0.02 for a in after):
        return False                     # the corner is still there
    # a corner already there before may move a little (its representative vertex on a rounded corner)
    return all(any(math.hypot(a[0] - b[0], a[1] - b[1]) < MATCH for b in before) for a in after)


def fill_concave(board, refill, log=print):
    ds = board.GetDesignSettings()
    clear = max(T(ds.m_NetSettings.GetDefaultNetclass().GetClearance()), T(ds.m_MinClearance), CLEAR_MIN)
    edge_clear = T(ds.m_CopperEdgeClearance)
    outline = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(outline)
    added_total = 0
    for npass in range(1, MAX_PASS + 1):
        corners = [cn for cn in detect(board) if not cn['convex'] and cn['sharp'] and not _is_pad_shape(cn)
                   and 'shape' not in cn['kinds']]      # never chamfer the ends of a chamfer
        if not corners:
            break
        others, same = {}, {}
        added = dropped = 0
        for cn in corners:
            L, net = cn['layer'], cn['net']
            if (L, net) not in others:
                others[(L, net)] = _other_net_copper(board, L, net)
                same[(L, net)] = _same_net_copper(board, L, net)
            leg = LEG_WIDE if cn['wmax'] >= 1.0 else LEG_MID if (cn['wmax'] >= 0.5 or 'pad-tht' in cn['kinds']) else LEG_THIN
            for (length, curved, _) in (cn['run1'], cn['run2']):
                if not curved:
                    leg = min(leg, 0.45 * length)
            c, u1, u2 = cn['c'], cn['u1'], cn['u2']
            bx, by = u1[0] + u2[0], u1[1] + u2[1]; bl = math.hypot(bx, by) or 1.0
            while leg >= LEG_MIN:
                p1, back = _walk(cn['chain'], cn['idx'], -1, leg)
                p2, fwd = _walk(cn['chain'], cn['idx'], +1, leg)
                # The chamfer shape: the chord p1 -> p2, then straight into the copper at p2 and at p1 and a point
                # DEEP mm inside the corner. It covers the whole region between the chord and the outline (also
                # where an edge is an arc, e.g. a relief ring) and crosses the outline only at p1 and p2, so it
                # leaves no hairline slivers; overlapping the copper makes it count as connected.
                n1 = _into_copper(same[(L, net)], p1, back[-1] if back else c, _away(u1, u2))
                n2 = _into_copper(same[(L, net)], p2, fwd[-1] if fwd else c, _away(u2, u1))
                if n1 == (0.0, 0.0) or n2 == (0.0, 0.0):
                    leg *= 0.7
                    continue
                deep = (c[0] - DEEP * bx / bl, c[1] - DEEP * by / bl)
                tri = pcbnew.SHAPE_POLY_SET(); tri.NewOutline()
                for x, y in (p1, p2, (p2[0] + DEEP * n2[0], p2[1] + DEEP * n2[1]), deep, (p1[0] + DEEP * n1[0], p1[1] + DEEP * n1[1])):
                    tri.Append(F(x), F(y))
                grown = pcbnew.SHAPE_POLY_SET(tri)
                grown.Inflate(F(clear - 0.001), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MAXERR)
                hit = pcbnew.SHAPE_POLY_SET(grown); hit.BooleanIntersection(others[(L, net)])
                inside = pcbnew.SHAPE_POLY_SET(tri); inside.Inflate(F(edge_clear - 0.001), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, MAXERR)
                outside = pcbnew.SHAPE_POLY_SET(inside); outside.BooleanSubtract(outline)
                # the chamfer must cut the empty corner: its middle must lie outside the copper
                mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
                on_edge = _dist_to(same[(L, net)], mid[0], mid[1]) > 0.0
                if hit.IsEmpty() and outside.IsEmpty() and on_edge and _improves(same[(L, net)], tri, c):
                    break
                leg *= 0.7
            if leg < LEG_MIN:
                dropped += 1
                continue
            sh = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
            sh.SetLayer(L); sh.SetFilled(True); sh.SetWidth(0)
            sh.SetPolyShape(tri)
            sh.SetNetCode(net)
            board.Add(sh)
            same[(L, net)].BooleanAdd(tri)      # later corners of this pass see this chamfer
            added += 1
        refill()
        added_total += added
        log('corner fill pass %d: %d concave corners, %d chamfers added, %d too tight' % (npass, len(corners), added, dropped))
        if added == 0:
            break
    return added_total


def report(board, show_all=False):
    found = detect(board)
    rest = [cn for cn in found if not _is_pad_shape(cn)]
    pads = [cn for cn in found if _is_pad_shape(cn)]
    byk = collections.Counter('+'.join(cn['kinds']) + ('+convex' if cn['convex'] else '+concave') for cn in rest)
    print('sharp corners (turn >= %.0f deg within %.2f mm), not counting land shapes of single pads: %d' % (TURN_MIN, WINDOW, len(rest)))
    for k, v in byk.most_common():
        print('  %-30s %d' % (k, v))
    if show_all:
        for cn in sorted(rest, key=lambda c: ('+'.join(c['kinds']), c['layer'], c['c'])):
            print('  %-5s (%.3f, %.3f) turn %5.1f %-8s %-22s %s' % (board.GetLayerName(cn['layer']), cn['c'][0], cn['c'][1], cn['turn'],
                  'convex' if cn['convex'] else 'concave', '+'.join(cn['kinds']), ', '.join(cn['names'])[:70]))
    print('land shapes of single pads (not counted): %d' % len(pads))
    return len(rest)


def _allowed(path):
    """Accepted corners: one per line, "<layer> <x> <y> <reason>" (# comments)."""
    out = []
    for line in open(path, encoding='utf-8'):
        line = line.split('#', 1)[0].strip()
        if line:
            L, x, y = line.split()[:3]
            out.append((L, float(x), float(y)))
    return out


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    b = pcbnew.LoadBoard(args[0])
    allow = []
    for a in sys.argv[1:]:
        if a.startswith('--allow='):
            allow = _allowed(a.split('=', 1)[1])
    rest = [cn for cn in detect(b) if not _is_pad_shape(cn)]
    report(b, '--all' in sys.argv)
    left = [cn for cn in rest if not any(L == b.GetLayerName(cn['layer']) and math.hypot(cn['c'][0] - x, cn['c'][1] - y) < 0.05
                                         for L, x, y in allow)]
    print('not in the accepted list: %d' % len(left))
    for cn in left:
        print('  %s (%.3f, %.3f) %s' % (b.GetLayerName(cn['layer']), cn['c'][0], cn['c'][1], '+'.join(cn['kinds'])))
    sys.exit(1 if left else 0)
