# 02 - CAD of the gripper

Scripted FreeCAD model: every dimension comes from `gripper_params.py`, one module per group in `parts/`, decisions
and their reasons in [CAD_PLAN.md](CAD_PLAN.md).

| File | What |
|---|---|
| `build.py` | builds the assembly, checks interference (closed, grip, open), walls around holes, assembly sequence; writes model, STEP, STL, parts list, mass properties to `out/` |
| `gripper_params.py` | all dimensions and catalogue values |
| `bom_xlsx.py`, `shop_links.py` | parts list as Excel with one shop page per bought part; `shop_links.py` opens every link and reports dead ones |
| `cost_estimate.py` | cost of one gripper (machining time, catalogue prices) |
| `grip_check.py` | safety against slipping with the twist of the part |
| `drive_margin.py` | drive chain with tolerances, bevel pair, key |
| `design_checks.py` | acceptance limits, rare overloads, service life, motor heating; read by hand calculation and report |
| `mark_literature.py` | marks the used values in the literature PDFs (local only, copyrighted) |
| `demo_play.FCMacro` | plays the assembly sequence in FreeCAD |
| `vendor/SOURCES.md` | where the vendor STEP files come from (not in the repository) and which parts are rebuilt from the data sheet |

```sh
FC_SCRIPT=$PWD/build.py freecadcmd ../../scripts/fcrun.py
uv run bom_xlsx.py && uv run cost_estimate.py && uv run shop_links.py && uv run design_checks.py
```

After a change here: `03_Drawing` (its README lists the order), then `04_Simulation/build_model.py`.
