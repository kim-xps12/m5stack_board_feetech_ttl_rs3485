"""Per-part corrections and output names of the board v1.0 for tools/jlcpcb_export.py (the JLCPCB order files and
the CPL check).

LCSC part -> (rotation to add [deg, CCW], JLCPCB origin in KiCad footprint coordinates [mm]). Found by placing each
land pattern (tools/jlc_land_patterns.pretty) on the KiCad footprint: SMD parts by pad number, connectors by pad number
and housing outline (the harness script pcb-layout/scripts/jlc_fit.py). Parts not listed need no correction (0603 R/C;
C7429580, whose footprint HY2.0-4P_1x04_P2.00mm_Vertical follows the land pattern: pin 1 = GND at the right end,
origin at the centre of the pin row).
"""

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

# the order files of the board v1.0, and the land patterns for the CPL check (in git)
OUT = 'production/v1.0'
ZIP = 'gerber_v1.0.zip'
LANDS = 'tools/jlc_land_patterns.pretty'
