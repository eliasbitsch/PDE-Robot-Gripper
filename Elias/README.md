# Elias - system & numerical proof

Working area of Bitsch Elias. See [PLAN.md](../PLAN.md), § 5.

| Folder | Package | Result |
|---|---|---|
| `01_Robot` | E1 | Robot selection, placement study (500 mm pedestal + 100 mm base offset), reachability proof |
| `02_CAD_Body` | E2 | Scripted FreeCAD model: housing, ball rail, racks and pinion, drive with brake, jaw quick change, robot flange; BOM with shop links, costs, strength and life checks |
| `03_Drawing` | E3 | Assembly drawing with parts list, part drawings of all own parts |
| `04_Simulation` | E4 | MuJoCo model of the full cell, path pick -> place, grip analysis, collision log, sequence video |
| `05_FEM` | E5 | Mesh, boundary conditions, mesh convergence, stress and deflection; compared against V4 |
| `06_Cell` | E7 | Cell assembly: gripper on the robot, pedestal, safety fence, buffer belt, workpiece carrier, part B; supply cable and safety concept |
| `07_Render` | - | Films: product film and explainer |
| `08_Handrechnung` | V2/V4 cross-check | Hand calculation (German) as notebook and PDF |

Plus E6: infrastructure (repo, parameter table) in `../shared/` and `../scripts/`.

**Interface to Viktoriia:** the mounting plane carrier <-> jaw.
Frozen from week 41, changes only together.
