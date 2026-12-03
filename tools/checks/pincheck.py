"""Pin assignment of every part against a specification written from the datasheets.

Run with KiCad 9's bundled Python (pcbnew).

    pincheck.py board.kicad_pcb schematic.kicad_sch --spec=tools/checks/pin_spec.py

Checks, in the schematic (netlist exported with kicad-cli) and on the board (pad nets):
- every pin of every part is on the expected net, with no missing or extra parts or pins; in the schematic, the named
  pins also have the expected pin function (a swapped symbol, footprint or pin numbering shows up);
- the LCSC part numbers;
- connector labels on the silkscreen: each word of a label sits in the column of its pin (the pad nearest to it along
  the connector's row of pads), within LABEL_RANGE of that pad;
- pin tables printed on the silkscreen ("HD-1910: SIG/BAT/GND") agree with SPEC.
Exit status 1 on any mismatch.

The specification is a Python file next to the board's checks. It defines
  SPEC = {ref: (LCSC, {pin: (net, pin function or '')})}   net None: the pin must stay unconnected
  SWAPPABLE = {ref, ...}   non-polarised two-pin parts: either way round                          (optional)
  SKIP = ('H',)            reference prefixes of footprints that are only on the board (mounting holes) (optional)
  LABELS = [(text, ref, pin or [pin per word, in reading order])]                               (optional)
  LABEL_RANGE = 4.5        mm from a word to its pad                                            (optional)
  PIN_TABLES = [(layer, text, [ref, ...])]   the names after the last ':' and separated by '/' are pins 1, 2, ...
  NET_NAMES = {printed name: net}            of each ref, mapped to nets by NET_NAMES            (optional)
The same label text may appear more than once (BAT at two connectors); each text on the board is matched to the nearest
listed pin. Words are found from the drawn glyphs, so the check sees where each word really is.
Write SPEC from the datasheets and the design notes, not from the schematic: a table copied from the current state
passes whatever is wrong in it.
"""
import math
import os
import re
import runpy
import subprocess
import sys
import tempfile

import pcbnew

KICAD_CLI = os.environ.get('KICAD_CLI', '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
T = pcbnew.ToMM
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = dict((a[2:].split('=', 1) + [''])[:2] for a in sys.argv[1:] if a.startswith('--'))
if len(args) != 2 or 'spec' not in opt:
    sys.exit(__doc__)
spec = runpy.run_path(opt['spec'])
SPEC = spec['SPEC']
SWAPPABLE = set(spec.get('SWAPPABLE', ()))
SKIP = tuple(spec.get('SKIP', ()))
LABELS = spec.get('LABELS', [])
LABEL_RANGE = spec.get('LABEL_RANGE', 4.5)
PIN_TABLES = spec.get('PIN_TABLES', [])
NET_NAMES = spec.get('NET_NAMES', {})
errors = []


def netlist(sch):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, 'n.net')
        subprocess.run([KICAD_CLI, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', out, sch],
                       check=True, capture_output=True)
        s = open(out).read()
    pins, lcsc = {}, {}
    comps = s[:s.find('(libparts')]
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\)', comps):
        k = comps.find('(comp (ref "', m.end())
        f = re.search(r'\(field \(name "LCSC"\) "([^"]*)"\)', comps[m.end():k if k > 0 else None])
        lcsc[m.group(1)] = f.group(1) if f else ''
        pins.setdefault(m.group(1), {})
    nets = s[s.find('(nets'):]
    for m in re.finditer(r'\(net\s+\(code "?\d+"?\)\s+\(name "([^"]*)"\)', nets):
        k = nets.find('(net ', m.end())
        for ref, pin, fn in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)(?: \(pinfunction "([^"]*)"\))?',
                                       nets[m.end():k if k > 0 else None]):
            name = None if m.group(1).startswith('unconnected-') else m.group(1)
            pins.setdefault(ref, {})[pin] = (name, fn)
    return pins, lcsc


def same(got, want, ref):
    if ref in SWAPPABLE:
        return sorted(str(n) for n, _ in got.values()) == sorted(str(n) for n, _ in want.values())
    return all(got.get(p, (None,))[0] == n for p, (n, _) in want.items())


def check(where, pins, lcsc, functions):
    refs = {r for r in pins if not r.startswith('#')}
    for ref in sorted(set(SPEC) ^ refs):
        errors.append(f'{where}: {ref} is {"missing" if ref in SPEC else "not in the specification"}')
    for ref in sorted(set(SPEC) & refs):
        want_lcsc, want = SPEC[ref]
        got = pins[ref]
        if lcsc.get(ref, '') != want_lcsc:
            errors.append(f'{where}: {ref} LCSC {lcsc.get(ref)!r}, expected {want_lcsc!r}')
        if set(got) != set(want):
            errors.append(f'{where}: {ref} pins {sorted(got)}, expected {sorted(want)}')
            continue
        if not same(got, want, ref):
            errors.append(f'{where}: {ref} ' + ', '.join(f'{p}={got[p][0]}' for p in sorted(got)) +
                          '; expected ' + ', '.join(f'{p}={want[p][0]}' for p in sorted(want)))
        if functions:
            for p, (_, fn) in want.items():
                if fn and got[p][1] != fn:
                    errors.append(f'{where}: {ref} pin {p} function {got[p][1]!r}, expected {fn!r}')


board = pcbnew.LoadBoard(args[0])
check('schematic', *netlist(args[1]), True)
pcb_pins, pcb_lcsc = {}, {}
for fp in board.Footprints():
    ref = fp.GetReference()
    if SKIP and ref.startswith(SKIP):
        continue
    pcb_lcsc[ref] = fp.GetFieldText('LCSC') if fp.HasFieldByName('LCSC') else ''
    pcb_pins.setdefault(ref, {})
    for pad in fp.Pads():
        if pad.GetNumber():   # unnumbered pads are mechanical
            net = pad.GetNetname()
            pcb_pins[ref][pad.GetNumber()] = (None if not net or net.startswith('unconnected-') else net, '')
check('board', pcb_pins, pcb_lcsc, False)


# --- connector labels
def pads(ref):
    fp = board.FindFootprintByReference(ref)
    return {p.GetNumber(): (T(p.GetPosition().x), T(p.GetPosition().y)) for p in fp.Pads() if p.GetNumber()}


def row_axis(ref):
    """0 when the pads of ref spread along x (columns are x), 1 when along y."""
    xy = list(pads(ref).values())
    return 0 if max(p[0] for p in xy) - min(p[0] for p in xy) >= max(p[1] for p in xy) - min(p[1] for p in xy) else 1


def words(text):
    """Centres of the drawn words of a text, in reading order (glyphs closer than 0.45 x height join one word)."""
    ps = pcbnew.SHAPE_POLY_SET()
    text.TransformTextToPolySet(ps, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
    ps.Simplify()
    a = math.radians(text.GetDrawRotation().AsDegrees())
    axis = 0 if abs(math.cos(a)) > 0.5 else 1
    sign = (math.cos(a) if axis == 0 else -math.sin(a)) * (-1 if text.IsMirrored() and axis == 0 else 1)
    boxes = []
    for i in range(ps.OutlineCount()):
        bb = ps.Outline(i).BBox()
        lo, hi = (bb.GetLeft(), bb.GetRight()) if axis == 0 else (bb.GetTop(), bb.GetBottom())
        boxes.append([T(lo), T(hi), T(bb.GetTop()) if axis == 0 else T(bb.GetLeft()),
                      T(bb.GetBottom()) if axis == 0 else T(bb.GetRight())])
    boxes.sort()
    gap = 0.45 * T(text.GetTextHeight())
    groups = []
    for b in boxes:
        if groups and b[0] - groups[-1][1] < gap:
            g = groups[-1]
            g[1], g[2], g[3] = max(g[1], b[1]), min(g[2], b[2]), max(g[3], b[3])
        else:
            groups.append(list(b))
    centres = [((g[0] + g[1]) / 2, (g[2] + g[3]) / 2) if axis == 0 else ((g[2] + g[3]) / 2, (g[0] + g[1]) / 2)
               for g in groups]
    return sorted(centres, key=lambda c: sign * c[axis])


def text_centre(text):
    bb = text.GetBoundingBox()
    return T(bb.GetCenter().x), T(bb.GetCenter().y)


silk = [d for d in board.GetDrawings() if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayerName().endswith('Silkscreen')]
for word in sorted({w for w, _, _ in LABELS}):
    want = [(r, p) for w, r, p in LABELS if w == word]
    found = [d for d in silk if d.GetText() == word]
    if len(found) != len(want):
        errors.append(f'silkscreen: {len(found)} label(s) "{word}", expected {len(want)}')
        continue
    for d in found:   # each text belongs to the nearest listed pin (or the middle of its listed pins)
        c = text_centre(d)

        def anchor(rp):
            ps = [pads(rp[0])[p] for p in ([rp[1]] if isinstance(rp[1], str) else rp[1])]
            return math.dist((sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps)), c)
        ref, pin = min(want, key=anchor)
        want.remove((ref, pin))
        targets = [pin] if isinstance(pin, str) else list(pin)
        at = [c] if isinstance(pin, str) else words(d)
        if len(at) != len(targets):
            errors.append(f'silkscreen: "{word}" has {len(at)} word(s) on the board, expected {len(targets)}')
            continue
        P, ax = pads(ref), row_axis(ref)
        for (x, y), p in zip(at, targets):
            got = min(P, key=lambda n: abs(P[n][ax] - (x, y)[ax]))
            dist = math.dist(P[p], (x, y))
            if got != p or dist > LABEL_RANGE:
                errors.append(f'silkscreen: "{word}" word at ({x:.2f}, {y:.2f}) is in the column of {ref} pin {got} '
                              f'and {dist:.2f} mm from pin {p}; expected pin {p} within {LABEL_RANGE} mm')

# --- pin tables printed on the silkscreen
for layer, text, refs in PIN_TABLES:
    if not any(d.GetText() == text and d.GetLayerName() == layer for d in silk):
        errors.append(f'silkscreen: no text "{text}" on {layer}')
        continue
    names = [n.strip() for n in text.rsplit(':', 1)[1].split('/')]
    for ref in refs:
        for i, name in enumerate(names):
            pin = str(i + 1)
            net = SPEC.get(ref, ('', {}))[1].get(pin, ('?',))[0]
            if NET_NAMES.get(name, name) != net:
                errors.append(f'silkscreen: "{text}" says {ref} pin {pin} is {name}; SPEC has {net}')

for e in errors:
    print('NG', e)
n = sum(len(p) for _, p in SPEC.values())
print(f'pincheck: NG ({len(errors)})' if errors else
      f'pincheck: OK ({len(SPEC)} parts, {n} pins in the schematic and on the board, LCSC, {len(LABELS)} labels, '
      f'{len(PIN_TABLES)} pin tables)')
sys.exit(1 if errors else 0)
