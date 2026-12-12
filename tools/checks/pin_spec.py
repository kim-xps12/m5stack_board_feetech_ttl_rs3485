"""Pin specification of the board v1.0 for pincheck.py.

Written from the datasheets and docs/design.md §1-2 (2026-12-04), not from the schematic. When a part, a pin
assignment or a net is changed on purpose, change this file from the datasheet first, then the schematic.

Sources:
- Servo connectors (docs/design.md §1): STS3215 5264-3P 1 GND / 2 Vcc / 3 Signal; HD-1910-C001 AMP2.0-3P
  1 Signal / 2 Vcc / 3 GND; HL-2915-C001 PH1.25-3P 1 GND / 2 Vcc / 3 Signal (Feetech datasheets, 6-7).
- J2: Megastar ZX-HY2.0-4PZZ numbered as the JLCPCB land pattern: 1 GND, 2 +5V, 3 M5_TX (the M5Stack sends,
  this board receives), 4 M5_RX (this board sends, the M5Stack receives); the pin order of board v2.0. The silk
  names the pins from this board's side, as the M5Stack Unit docs do (Unit GPS: yellow UART_RX, white UART_TX).
  The CoreS3 body prints PORT.C as R T V G from the left: its T (TX, G17) is next to 5V and meets pin 3 here.
  This board's silk, seen from the front, left to right: Tx Rx V G (pins 4 3 2 1). Board v2.0 printed them from
  the M5Stack side.
- U1 SP3485EN-L/TR (C8963), SOIC-8: 1 RO, 2 /RE, 3 DE, 4 DI, 5 GND, 6 A (non-inverting), 7 B (inverting), 8 VCC
  (MaxLinear SP3485 datasheet Rev. 2.0.2, p.4, Pin Functions). It replaced MAX3485EESA+T (C9943) on 2026-12-04, which has
  the same pins (Maxim MAX3483E-MAX3491E datasheet p.6); the schematic symbol is still Library:MAX3485.
- U2 XC6206P332MR-G (C5446), SOT-23: 1 VSS, 2 VOUT, 3 VIN (Torex XC6206 datasheet p.2/17, PIN ASSIGNMENT).
- Q1 S8550 (C105432, JCET/CJ, hFE rank L 120-200), SOT-23: 1 base, 2 emitter, 3 collector (CJ S8550 datasheet rev. D
  2014-10, p.1). It replaced 2SA1162 (C181059, JSCJ) on 2026-12-04, which has the same pins (JSCJ datasheet rev. C
  2014-10, p.1); the schematic symbol is still Library:2SA1162.
- C4 aluminium electrolytic: pad 1 is + (KiCad CP_Elec and the LCSC land pattern; docs/design.md §5).
"""
SKIP = ('H',)   # mounting holes H1-H4 are only on the board

GVS = {'1': ('GND', 'Pin_1'), '2': ('/BAT', 'Pin_2'), '3': ('/signal', 'Pin_3')}   # STS3215, HL-2915
SVG = {'1': ('/signal', 'Pin_1'), '2': ('/BAT', 'Pin_2'), '3': ('GND', 'Pin_3')}   # HD-1910 (the other way round)

# ref: (LCSC, {pin: (net, schematic pin function or '' when the symbol does not name it)})
SPEC = {
    # KENTO 0805 Green A.0 (2018-12-06), pp. 2-3, C2297: 1 anode, 2 cathode (green mark).
    # UNI-ROYAL 0603WAF4701T5E / 0603WAF2201T5E, non-polarised, 1%, 100 mW.
    'R6': ('C23162', {'1': ('/BAT', ''), '2': ('Net-(D1-A)', '')}),
    'R7': ('C4190', {'1': ('+5V', ''), '2': ('Net-(D2-A)', '')}),
    'D1': ('C2297', {'1': ('Net-(D1-A)', 'A'), '2': ('GND', 'K')}),
    'D2': ('C2297', {'1': ('Net-(D2-A)', 'A'), '2': ('GND', 'K')}),
    # connectors
    'J1': ('C158012', {'1': ('/BAT', 'Pin_1'), '2': ('GND', 'Pin_2')}),                    # JST XH 2P, servo power in
    'J2': ('C7429580', {'1': ('GND', 'Pin_1'), '2': ('+5V', 'Pin_2'),
                        '3': ('/M5_TX', 'Pin_3'), '4': ('/M5_RX', 'Pin_4')}),           # M5Stack (Grove)
    'J5': ('C45581067', GVS), 'J6': ('C45581067', GVS),                                   # STS3215: Mini-SPOX
    'J7': ('C590678', SVG), 'J8': ('C590678', SVG),                                       # HD-1910: AMP CT
    'J9': ('C122442', GVS), 'J10': ('C122442', GVS),                                      # HL-2915: PicoBlade
    # ICs
    'U1': ('C8963', {'1': ('/M5_RX', 'RO'), '2': ('Net-(Q1-C)', '~{RE}'), '3': ('Net-(Q1-C)', 'DE'),
                     '4': ('/M5_TX', 'DI'), '5': ('GND', 'GND'), '6': ('/signal', 'A'),
                     '7': ('Net-(U1-B)', 'B'), '8': ('+3.3V', 'VCC')}),
    'U2': ('C5446', {'1': ('GND', 'GND'), '2': ('+3.3V', 'VO'), '3': ('+5V', 'VI')}),
    # transmit enable: host TX low turns Q1 on, which drives DE and /RE high
    'Q1': ('C105432', {'1': ('Net-(Q1-B)', 'B'), '2': ('+3.3V', 'E'), '3': ('Net-(Q1-C)', 'C')}),
    # passives
    'R1': ('C23234', {'1': ('/M5_TX', ''), '2': ('Net-(Q1-B)', '')}),      # 7.5k, Q1 base
    'R2': ('C4184', {'1': ('GND', ''), '2': ('Net-(Q1-C)', '')}),           # 20k, DE and /RE pull-down
    'R3': ('C4190', {'1': ('Net-(U1-B)', ''), '2': ('+3.3V', '')}),         # 2.2k + 2.2k: B at 1.65 V
    'R4': ('C4190', {'1': ('GND', ''), '2': ('Net-(U1-B)', '')}),
    'R5': ('C25804', {'1': ('/signal', ''), '2': ('+3.3V', '')}),           # 10k, servo signal pull-up
    'C1': ('C14663', {'1': ('+3.3V', ''), '2': ('GND', '')}),               # 0.1u at U1
    'C2': ('C15849', {'1': ('+5V', ''), '2': ('GND', '')}),                 # 1u, U2 input
    'C3': ('C15849', {'1': ('+3.3V', ''), '2': ('GND', '')}),               # 1u, U2 output
    'C4': ('C2836437', {'1': ('/BAT', ''), '2': ('GND', '')}),              # 100u 35V, pad 1 = +
}
SWAPPABLE = {'R6', 'R7', 'R1', 'R2', 'R3', 'R4', 'R5', 'C1', 'C2', 'C3'}   # not C4 (polarised)

# front silkscreen: (text, ref, pin or one pin per word in reading order)
# Indicator text sits to the right, nearest the cathode of each LED.
LABELS = [('V+', 'D1', '2'), ('5V', 'D2', '2'),
          ('Tx', 'J2', '4'), ('Rx', 'J2', '3'), ('V', 'J2', '2'), ('G', 'J2', '1'),   # each under its pin
          ('V+', 'J1', '1'), ('GND', 'J1', '2'),   # servo power in
          # servo pins, one set per column under the lower connector (both connectors of a column face the same
          # way). Seen from the front every column is GND, V+, SIG from the left: J7/J8 are turned 180 deg, so
          # their pin 1 (SIG in the HD-1910 datasheet) is on the right.
          ('GND', 'J6', '1'), ('V+', 'J6', '2'), ('SIG', 'J6', '3'),
          ('GND', 'J8', '3'), ('V+', 'J8', '2'), ('SIG', 'J8', '1'),
          ('GND', 'J10', '1'), ('V+', 'J10', '2'), ('SIG', 'J10', '3'),
          ('STS3215', 'J5', '2'), ('HD-1910', 'J8', '2'), ('HL-2915', 'J9', '2')]   # model names in their column
LABEL_RANGE = 5.5   # the J8 body reaches 3.85 mm below its pins; its labels sit 5.1 mm from them

# The back silkscreen printed the pin numbers ("PIN 1/2/3 STS3215, HL-2915: GND/V+/SIG", "HD-1910: SIG/V+/GND")
# until 2026-12-04; the user had them removed when the front got the pin names (docs/design.md section 4).
