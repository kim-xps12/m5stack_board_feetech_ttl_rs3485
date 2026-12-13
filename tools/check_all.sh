#!/bin/bash
# Every check of the KiCad project; run from anywhere after each change. Reports go to production/checks/.
# Exit status 1 when a check fails; the last line is "== ALL OK" when all pass.
#
#   tools/check_all.sh
#
# KICAD_CLI and KICAD_PYTHON override the KiCad 9 paths (default: the macOS application bundle).
# The check scripts are in the author's harness (skills pcb-layout and pcb-circuit-design, scripts/), not in this
# repository; PCB_HARNESS overrides its folder. This repository keeps only its own tables (tools/checks/).
set -u
cd "$(dirname "$0")/.."
N=m5stack_board_feetech_ttl_rs3485
KC=${KICAD_CLI:-/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli}
PY=${KICAD_PYTHON:-/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3}
OUT=production/checks
PROD=production/v1.0
HARNESS=${PCB_HARNESS:-$HOME/Projects/fff-robot-design-harness}
L=$HARNESS/skills/pcb-layout/scripts
C=$HARNESS/skills/pcb-circuit-design/scripts
[ -f "$L/fillcheck.py" ] && [ -f "$C/pincheck.py" ] ||
    { echo "the check scripts are not found in $HARNESS (set PCB_HARNESS)"; exit 1; }
export KICAD_CLI=$KC   # also for pincheck.py
mkdir -p "$OUT"
fail=0
quiet() { grep -v "wxApp\|memory leak\|assert\|Debug\|Fontconfig"; }
check() {   # check <name> <script> [args...]: run a pcbnew check, keep its report, fail on a nonzero exit
    local name=$1; shift
    "$PY" "$@" > "$OUT/$name.txt" 2>&1
    local st=$?
    quiet < "$OUT/$name.txt" | tail -${TAILN:-3}
    [ $st = 0 ] || { echo "   -> NG ($OUT/$name.txt)"; fail=1; }
}

echo "== DRC (with schematic parity, all severities)"
$KC pcb drc --schematic-parity --severity-all --exit-code-violations -o "$OUT/drc.rpt" $N.kicad_pcb >/dev/null 2>&1 || fail=1
grep "^\*\* Found" "$OUT/drc.rpt"

echo "== ERC (errors and warnings: 0)"
$KC sch erc --severity-all --format json -o "$OUT/erc.json" $N.kicad_sch >/dev/null 2>&1
/usr/bin/python3 - "$OUT/erc.json" <<'EOF' || fail=1
import json, sys
v = [x for s in json.load(open(sys.argv[1]))['sheets'] for x in s['violations']]
print('errors %d, warnings %d' % (sum(x['severity'] == 'error' for x in v), sum(x['severity'] == 'warning' for x in v)))
sys.exit(1 if v else 0)
EOF
echo "== every pin of every part against the datasheet table (tools/checks/pin_spec.py), LCSC, connector labels"
TAILN=1 check pincheck "$C/pincheck.py" $N.kicad_pcb $N.kicad_sch --spec=tools/checks/pin_spec.py

echo "== zone fills saved = fresh refill"
check fillcheck "$L/fillcheck.py" $N.kicad_pcb
echo "== thin pour strips between a zone outline and other nets' items"
check slivercheck "$L/slivercheck.py" $N.kicad_pcb
echo "== vias bulging into other nets' pour clearance"
check viacheck "$L/viacheck.py" $N.kicad_pcb
echo "== sharp copper corners (105 deg or less), except tools/checks/accepted_corners.txt"
TAILN=1 check corners "$L/pcb_corners.py" $N.kicad_pcb --allow=tools/checks/accepted_corners.txt
echo "== track ends sticking out of the copper they join"
TAILN=1 check track_ends "$L/track_end_caps.py" $N.kicad_pcb
echo "== gaps between copper of different nets (0.2 mm or more)"
TAILN=1 check net_gap "$L/net_gap.py" $N.kicad_pcb 0.2
echo "== servo power and the logic supply apart (/BAT - +3.3V: 0.5 mm or more, never side by side)"
TAILN=2 check bat_v33 "$L/net_pair_gap.py" $N.kicad_pcb /BAT +3.3V --min=0.5 --max-run=0
echo "== servo power and the M5Stack +5V apart (/BAT - +5V: 0.5 mm or more, never side by side)"
TAILN=2 check bat_v5 "$L/net_pair_gap.py" $N.kicad_pcb /BAT +5V --min=0.5 --max-run=0

echo "== JLCPCB order files and CPL check ($PROD/)"
"$PY" tools/jlcpcb_export.py > "$OUT/export.txt" 2>&1 || { fail=1; echo "   -> NG ($OUT/export.txt)"; }
echo "CPL: $(grep -c ' OK$' $PROD/cpl_check.txt) parts OK, $(grep -vc ' OK$' $PROD/cpl_check.txt | awk '{print $1 - 1}') not OK"

echo "== nothing under the M3 washers (D 8 mm), no copper in the corner notches"
TAILN=8 check holes "$L/mounting_holes.py" $N.kicad_pcb --prefix=H --radius=4.0 \
    --cpl=$PROD/cpl_jlcpcb.csv --lands=tools/jlc_land_patterns.pretty --keepout=washer
echo "== part bodies 2.5 mm or more from the board edge (KiCad F.Fab and LCSC outline)"
check body_edge "$L/body_edge.py" $N.kicad_pcb --min=2.5 --skip=H \
    --cpl=$PROD/cpl_jlcpcb.csv --lands=tools/jlc_land_patterns.pretty

if [ $fail = 0 ]; then echo "== ALL OK"; else echo "== NG (reports in $OUT/)"; fi
exit $fail
