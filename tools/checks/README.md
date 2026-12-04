# tools/checks

Tables of this board, read by the checks that `tools/check_all.sh` runs. The check scripts are not in this repository:
they are in the author's design harness (`fff-robot-design-harness`: skill `pcb-layout`, `skills/pcb-layout/scripts/`;
`pincheck.py` in skill `pcb-circuit-design`, `skills/pcb-circuit-design/scripts/`), and `check_all.sh` calls them there
(`$HOME/Projects/fff-robot-design-harness`; `PCB_HARNESS` overrides it). The board is only worked on on the author's Mac.

| File | Read by | What it holds |
| --- | --- | --- |
| `pin_spec.py` | `pincheck.py` | the specification written from the datasheets (sources in its docstring); change it from the datasheet before changing a part, a pinout or a net |
| `accepted_corners.txt` | `pcb_corners.py` | sharp copper corners that stay, each with its reason |

| Check (in the harness) | What it checks |
| --- | --- |
| `fillcheck.py` | the saved zone fills equal a fresh refill (the Gerbers use the saved fills) |
| `slivercheck.py` | thin pour strips between a zone outline and other nets' items |
| `viacheck.py` | vias whose copper reaches into another net's pour clearance (a bulge in the pour edge) |
| `pcb_corners.py` | sharp copper corners (105 deg or less), except `accepted_corners.txt` |
| `track_end_caps.py` | track ends whose round cap sticks out of the copper they join |
| `net_gap.py` | the smallest gap between copper of different nets (0.2 mm or more) |
| `net_pair_gap.py` | the gap between two nets that must stay apart, and how long they run side by side |
| `mounting_holes.py` | nothing under the M3 washer (D 8 mm) of the mounting holes, and no copper in the corner notches |
| `body_edge.py` | every part body 2.5 mm or more from the board edge (KiCad F.Fab and the LCSC land pattern outline) |
| `pincheck.py` | every pin of every part on its net (schematic and board), the pin functions, the LCSC numbers, the connector labels word by word, and the pin tables on the back silkscreen, against `pin_spec.py` |
