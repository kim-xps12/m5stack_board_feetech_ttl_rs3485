#!/usr/bin/env python3
"""Write the JLCPCB PCBA order files of the board v1.0 (Gerber zip, BOM, CPL) and check the CPL.

Run with the Python bundled with KiCad 9 (it provides pcbnew), from the repository root:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 \
        tools/jlcpcb_export.py

The files go to production/v1.0/ (not in git); the folder is written anew each time.
Parts are matched by the "LCSC" field of each footprint.

CPL: JLCPCB places each part with its own land pattern (the EasyEDA footprint of the LCSC part). For some
parts its 0 deg and its origin differ from the KiCad footprint. CORRECTION holds, per LCSC part, the rotation
to add and the JLCPCB origin in KiCad footprint coordinates. After writing the CPL, the land pattern of every
part (tools/jlc_land_patterns.pretty/<LCSC>.kicad_mod) is placed as the CPL says and compared with the board:
  - pad centres, matched by pad number: a wrong rotation or origin moves them by a pin pitch or more;
  - courtyard centres: a one-row connector turned by 180 deg still has its pads on the board pads, but its
    housing is not centred on the pin row, so the courtyard centre moves (about 1 mm or more for these parts).
Both must be within 0.4 mm. The SMD land patterns differ from the KiCad pads by up to 0.30 mm (SOT-23: the
JLCPCB pads sit further out); the part centre is the same. The script exits with status 1 when a part fails,
a land pattern is missing or a part has no LCSC number; the CPL check is written to cpl_check.txt.

Land patterns were fetched with easyeda2kicad (https://github.com/uPesy/easyeda2kicad.py), e.g.
    easyeda2kicad --footprint --lcsc_id=C8963 --output <dir>/ez
renamed to the LCSC number, without the 3D model line. Fetch them again when a part changes, find the
correction again and run this script; then check the placement preview when ordering.
"""
import csv
import math
import os
import re
import shutil
import subprocess
import sys
import zipfile

import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(ROOT, 'm5stack_board_feetech_ttl_rs3485.kicad_pcb')
VERSION = 'v1.0'
OUT = os.path.join(ROOT, 'production', VERSION)
LAND = os.path.join(ROOT, 'tools', 'jlc_land_patterns.pretty')
KICAD_CLI = os.environ.get('KICAD_CLI', '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')

# LCSC part -> (rotation to add [deg, CCW], JLCPCB origin in KiCad footprint coordinates [mm]).
# Found by placing each land pattern on the KiCad footprint: SMD parts by pad number, connectors by pad number
# and housing outline. Parts not listed need no correction (0603 R/C; C7429580, whose footprint
# HY2.0-4P_1x04_P2.00mm_Vertical follows the land pattern: pin 1 = GND at the right end, origin at the centre
# of the pin row).
CORRECTION = {
    'C8963': (270, (0, 0)),        # SP3485EN-L/TR, SOIC-8: land pattern "...-BL", pin 1 at the lower left
    'C5446': (180, (0, 0)),        # XC6206P332MR, SOT-23: land pattern "...-BR"
    'C105432': (180, (0, 0)),      # S8550, SOT-23: same land pattern as the 2SA1162 (C181059) it replaced
    'C158012': (180, (1.25, 0)),   # JST B2B-XH-A: pin 1 on the other side, origin at the centre of the pin row
    'C45581067': (180, (2.5, 0)),  # Molex 22035035 Mini-SPOX: same
    'C590678': (180, (2.0, 0)),    # TE 292133-3 AMP CT: same
    'C122442': (180, (1.25, 0)),   # Molex 53047-0310 PicoBlade: same
    'C2836437': (0, (0, 0)),       # 100u 35V electrolytic D6.3: pad 1 (+) on the left in both, same origin
}
LIMIT = 0.4   # mm, for the pad and courtyard centres
GERBER_LAYERS = ['F.Cu', 'B.Cu', 'F.Paste', 'B.Paste', 'F.Silkscreen', 'B.Silkscreen', 'F.Mask', 'B.Mask',
                 'Edge.Cuts']
T = pcbnew.ToMM


def lcsc(fp):
    return fp.GetFieldText('LCSC') if fp.HasFieldByName('LCSC') else ''


def natural(ref):
    return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', ref)]


def cpl_row(fp):
    rot, (dx, dy) = CORRECTION.get(lcsc(fp), (0, (0, 0)))
    a = math.radians(fp.GetOrientationDegrees())
    x = T(fp.GetPosition().x) + dx * math.cos(a) + dy * math.sin(a)
    y = T(fp.GetPosition().y) - dx * math.sin(a) + dy * math.cos(a)
    side = 'Bottom' if fp.IsFlipped() else 'Top'
    angle = (fp.GetOrientationDegrees() + rot) % 360
    # Gerber coordinates: KiCad page coordinates with Y up
    return [fp.GetReference(), x, -y, side, angle]


def courtyard_centre(fp):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            bb = g.GetBoundingBox()
            xs += [T(bb.GetLeft()), T(bb.GetRight())]
            ys += [T(bb.GetTop()), T(bb.GetBottom())]
    return ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2) if xs else None


def check(fp, row):
    """Place the land pattern as the CPL row says; return (pad error, courtyard error, note)."""
    code = lcsc(fp)
    if not os.path.exists(os.path.join(LAND, code + '.kicad_mod')):
        return None, None, 'no land pattern ' + code
    land = pcbnew.FootprintLoad(LAND, code)
    land.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(row[1]), pcbnew.FromMM(-row[2])))
    land.SetOrientationDegrees(row[4])
    board_pads = {p.GetNumber(): p.GetPosition() for p in fp.Pads() if p.GetNumber()}
    land_pads = {p.GetNumber(): p.GetPosition() for p in land.Pads() if p.GetNumber()}
    if set(board_pads) != set(land_pads):
        return None, None, 'pad numbers differ: board %s, land pattern %s' % (sorted(board_pads), sorted(land_pads))
    pad_err = max(math.hypot(T(board_pads[n].x - land_pads[n].x), T(board_pads[n].y - land_pads[n].y))
                  for n in board_pads)
    cb, cl = courtyard_centre(fp), courtyard_centre(land)
    if cb is None or cl is None:
        return pad_err, None, 'no courtyard'
    return pad_err, math.hypot(cb[0] - cl[0], cb[1] - cl[1]), ''


def run(args):
    r = subprocess.run([KICAD_CLI] + args, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit('kicad-cli failed: %s\n%s' % (' '.join(args), r.stdout + r.stderr))


def main():
    board = pcbnew.LoadBoard(BOARD)
    fps = sorted(board.GetFootprints(), key=lambda f: natural(f.GetReference()))
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    gerber = os.path.join(OUT, 'gerber')
    os.makedirs(gerber)

    # Gerber and drill
    run(['pcb', 'export', 'gerbers', '--layers', ','.join(GERBER_LAYERS), '--subtract-soldermask',
         '--no-protel-ext', '-o', gerber + '/', BOARD])
    run(['pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th', '--generate-map',
         '--map-format', 'gerberx2', '-o', gerber + '/', BOARD])
    with zipfile.ZipFile(os.path.join(OUT, 'gerber_%s.zip' % VERSION), 'w', zipfile.ZIP_DEFLATED) as z:
        for name in sorted(os.listdir(gerber)):
            z.write(os.path.join(gerber, name), name)

    # BOM and CPL
    bom, cpl, problems = {}, [], []
    for fp in fps:
        attr = fp.GetAttributes()
        if attr & pcbnew.FP_BOARD_ONLY:
            continue
        ref = fp.GetReference()
        if not lcsc(fp):
            problems.append('%s: no LCSC number' % ref)
            continue
        if not attr & pcbnew.FP_EXCLUDE_FROM_BOM:
            key = (fp.GetValue(), fp.GetFPID().GetLibItemName().wx_str(), lcsc(fp))
            bom.setdefault(key, []).append(ref)
        if not attr & pcbnew.FP_EXCLUDE_FROM_POS_FILES:
            cpl.append((fp, cpl_row(fp)))
    with open(os.path.join(OUT, 'bom_jlcpcb.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Comment', 'Designator', 'Footprint', 'LCSC Part #'])
        for (value, footprint, code), refs in sorted(bom.items(), key=lambda kv: natural(kv[1][0])):
            w.writerow([value, ','.join(refs), footprint, code])
    with open(os.path.join(OUT, 'cpl_jlcpcb.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['Designator', 'Mid X', 'Mid Y', 'Layer', 'Rotation'])
        for fp, (ref, x, y, side, angle) in cpl:
            w.writerow([ref, '%.4fmm' % x, '%.4fmm' % y, side, '%g' % angle])

    # CPL check
    lines = ['%-4s %-10s %8s  %-28s  %s' % ('ref', 'LCSC', 'rotation', 'pad / courtyard centre error', 'result')]
    for fp, row in cpl:
        pad_err, crt_err, note = check(fp, row)
        ok = pad_err is not None and crt_err is not None and pad_err <= LIMIT and crt_err <= LIMIT
        if not ok:
            problems.append('%s: CPL check failed (%s)' % (
                row[0], note or 'pad %.3f / courtyard %.3f mm, limit %.1f mm' % (pad_err, crt_err, LIMIT)))
        lines.append('%-4s %-10s %8g  %-28s  %s' % (
            row[0], lcsc(fp), row[4],
            '%.3f / %.3f mm' % (pad_err, crt_err) if crt_err is not None else note,
            'OK' if ok else 'NG'))
    report = '\n'.join(lines) + '\n'
    with open(os.path.join(OUT, 'cpl_check.txt'), 'w') as f:
        f.write(report)
    print(report)
    print('written to', os.path.relpath(OUT, ROOT))
    if problems:
        print('\n'.join(problems))
        sys.exit(1)


if __name__ == '__main__':
    main()
