# Safety concept of the cell

Concept for the virtual cell, not a completed risk assessment: that one has to be done with the operator before the cell
is built (ISO 12100). Values from ISO 13857 and ISO 13855 are read from the
[Pilz booklet on safety distances](https://www.pilz.com/mam/pilz/content/editors_subsidiaries/tg-de/presentations/booklet_safety_distance.pdf).

## Hazards and measures (ISO 12100)

| Hazard | Where | Measure |
|---|---|---|
| Impact, crushing by robot and gripper | whole enclosure | fixed guards on all sides, door with guard locking, release only at standstill |
| Reaching through the guard | side panels, about 100 mm from the moving robot | solid panels, no mesh: no opening, so no distance needed |
| Reaching in along the buffer belt | belt opening, x = 1050 mm | tunnel around the belt, opening at most 120 mm high |
| Reaching over the guard | top edge, 2100 mm | closed top cover (see below) |
| Robot leaves its programmed path | whole enclosure | safely monitored axis and space limits of the robot controller |
| Crushing between the jaws | gripper, 44.5 N per jaw | not reachable in automatic mode; set-up mode with reduced speed and enabling device |
| Part thrown or dropped | enclosure | brake and 24 V buffer keep the jaws closed; solid panels and cover contain the part |
| Hot hood, about 63 °C | motor hood | warning sign for hot surfaces, work on the gripper after cooling down |
| Unexpected start-up during maintenance | cell | lockable main switch, stored energy of the buffer module discharged or indicated |

## Guards and distances (ISO 13857)

- **Side panels:** 2100 mm high, 40 mm thick. The robot passes them at about 100 mm. A mesh with openings would need far
  more than that distance, therefore solid panels (sheet metal or polycarbonate).
- **Belt tunnel:** openings with 40 < e <= 120 mm need at least 850 mm to the hazard. The belt leaves the cell through a hood
  850 mm long with a 110 mm slot; the belt runs 1100 mm beyond the enclosure (x = 1050 ... 2150 mm), so it fits. Part B is
  80 mm high.
- **Top edge:** the highest moving point is 1861 mm (path and stops). For a 2000 mm structure and a hazard at 1800 ... 2200 mm the
  standard asks for 600 mm of horizontal distance; the robot comes to about 100 mm. The height of 2100 mm is given by the
  assignment, so the top is closed with solid panels. Without that limit, panels of 2500 mm or more would do as well.
- **Door:** interlocking with guard locking (ISO 14119). It opens only after the robot has stopped, so the approach
  distance of ISO 13855 does not apply to it. A light curtain in place of the tunnel would need S = 1600 T + 850 mm: with
  the 0.40 s stopping time of axis 1 alone that is 1490 mm, more than the 1100 mm of belt outside the enclosure.
- **In the model:** hood, closed end faces and the door are drawn (`04_Simulation/cell_parts.py`). The side panels still look
  like wire mesh (library asset) and the top cover is left out so that the robot stays visible.

## Stopping (category 0)

Worst case of a stop is power off: every axis brakes on its own and the arm leaves its path. `04_Simulation/stop_clearance.py`
replays this category 0 stop at every 20 ms of the cycle on both chains, with the decelerations of the ABB product
specification (3HAC070393 rev. M, p. 91).

| Smallest distance during any stop | chain 2 | chain 1 |
|---|---|---|
| left panel | 62 mm | 54 mm |
| right panel | 54 mm | 68 mm |
| production line | 147 mm | 147 mm |

Axis 1 runs on by at most 29°. Neither the panels nor the line are touched.

This covers the programmed cycle only. A fault at full speed can take the arm further; the safely monitored space limits have
to be set so that the stopping distance ends before the panels, and the panels have to withstand an impact. An emergency
stop from the operator is category 1: the drives brake along the path, then the brakes engage.

## Safety functions (ISO 13849-1)

Risk graph for the robot hazard: severe injury (S2), rare exposure (F1), avoidance hardly possible (P2) gives PL d.
ISO 10218-1 asks for PL d with category 3 for the safety-related parts of robot controllers as well.

| Safety function | Required |
|---|---|
| Door interlock and guard locking | PL d, category 3 |
| Emergency stop | PL d, category 3 |
| Safe axis and space limits | PL d, category 3 |
| Enabling device and reduced speed in set-up mode | PL d, category 3 |

The gripper has no safety function: its brake keeps the part from falling, but nobody is protected by it. The enclosure
takes this risk. Components are not selected; the proof of the performance level needs their data.
