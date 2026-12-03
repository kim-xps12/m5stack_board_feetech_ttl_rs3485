# tools/checks

Checks run by `tools/check_all.sh` (KiCad 9's bundled Python, pcbnew).

The scripts are copies of the ones in the author's design harness (`fff-robot-design-harness`: skill `pcb-layout`,
`skills/pcb-layout/scripts/`; `pincheck.py` from skill `pcb-circuit-design`, `skills/pcb-circuit-design/scripts/`).
The harness is the original: change them there and copy them here, so that this public repository can run its checks
on its own. `accepted_corners.txt` and `pin_spec.py` belong to this board.

| Script | What it checks |
| --- | --- |
| `fillcheck.py` | the saved zone fills equal a fresh refill (the Gerbers use the saved fills) |
| `slivercheck.py` | thin pour strips between a zone outline and other nets' items |
| `viacheck.py` | vias whose copper reaches into another net's pour clearance (a bulge in the pour edge) |
| `pcb_corners.py` | sharp copper corners (105 deg or less), except `accepted_corners.txt`; it also adds the 45 deg chamfers when the board is built |
| `track_end_caps.py` | track ends whose round cap sticks out of the copper they join |
| `net_gap.py` | the smallest gap between copper of different nets (0.2 mm or more) |
| `net_pair_gap.py` | the gap between two nets that must stay apart, and how long they run side by side (`/BAT` and `+3.3V`) |
| `mounting_holes.py` | nothing under the M3 washer (D 8 mm) of the mounting holes, and no copper in the corner notches |
| `body_edge.py` | every part body 2.5 mm or more from the board edge (KiCad F.Fab and the LCSC land pattern outline) |
| `pincheck.py` | every pin of every part on its net (schematic and board), the pin functions, the LCSC numbers, the connector labels word by word, and the pin tables on the back silkscreen, against `pin_spec.py` |
| `pin_spec.py` | the specification read by `pincheck.py`, written from the datasheets (sources in its docstring); change it from the datasheet before changing a part, a pinout or a net |
