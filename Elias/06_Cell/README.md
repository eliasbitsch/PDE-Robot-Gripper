# 06 - Cell in FreeCAD

ABB IRB 1300-7/1.4 (ABB STEP per link) on its 500 mm pedestal, the gripper from `02_CAD_Body/out/gripper.FCStd`
flanged on, buffer belt, two chains with workpiece carriers, fence and production line (assignment Fig. 1).
Kinematics and layout in `cell_params.py`, shared with MuJoCo (`04_Simulation`).

| File | What |
|---|---|
| `cell_view.FCMacro` | builds the cell at the pick pose (closed-form IK, tool down) -> `out/cell.FCStd` |
| `cell_play.FCMacro` | builds the cell and adds a dock with play/pause, a time slider and a switch between chain 2 and chain 1: plays the simulated E4 cycle with jaws, part B and supply cable |
| `cell_path.json` | the cycle for the macro: joint angles, jaw opening and cable shape every 40 ms, written by `04_Simulation/cable.py` |
| `CELL_SAFETY.md` | safety concept: hazards, guards and distances, stopping, performance levels |

![cell in FreeCAD](figures/cell_play.png)

![supply cable at the pick](figures/cell_cable.png)

![enclosure with clear solid panels and top cover, MuJoCo model](figures/cell_guards.png)

Interfaces shown in `cell_play.FCMacro`:
- hybrid cable (motor, brake, encoder, OD 9.1 mm) from the gripper's cable gland (Lapp SKINTOP ST-M 16x1.5) to the
  customer connector **R2 on the tubular** of the arm (position assumed), 660 mm free length; its shape in every frame is the
  one computed by `04_Simulation/cable.py`;
- inside the arm the integrated customer cabling (IRB 1300 product spec 1.10: R2.C1 12 wires 30 V 1.5 A, R2.C2 8 wires
  / Ethernet, R2.C3 4 wires 42 V 4 A) to **R1 at the base**;
- cable from R1 down the pedestal and over the floor to the control cabinet outside the fence (controller CL4-E,
  power supply, buffer module, `02_CAD_Body/out/bom_cabinet.csv`).

The gripper is electric: no hoses; the arm's four integrated air lines (6 mm, 6 bar) stay unused.
Suggested wiring onto the arm cabling: motor (4 wires) on R2.C3, brake (2) and the I/O handshake on R2.C1, encoder on
R2.C2 (shielded pairs). Mating connector types: ABB product manual IRB 1300 (3HAC070390-001), not in the repo.

Run: FreeCAD, Macro -> Macros... -> `cell_play.FCMacro` (or execute it from the editor).
