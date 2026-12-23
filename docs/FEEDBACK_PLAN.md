# Feedback plan (23 Dec 2026)

Sources: interim presentation (Probst), project review of 27 Nov, the text of the Moodle submission page, request of
23 Dec (shop links, missing CAD models). Every goal is tested by a script:

```sh
uv run scripts/check_goals.py          # PASS / FAIL per goal, exit code 1 while something fails
uv run scripts/check_goals.py G3 G5    # single goals
```

| Goal | What | Passes when |
|---|---|---|
| G1 | Baseline: environment and CAD rebuild from the repo | `uv.lock` exists, build without interference, walls >= 1.5 mm |
| G2 | Shop links | every bought position (gripper and cabinet) links to a product page, no search links, each link checked |
| G3 | CAD models | every BOM position with a body has geometry in the model; parts without vendor STEP are rebuilt from the data sheet |
| G4 | Safety factors | one acceptance table, used by `drive_margin.py`, hand calculation and report; lift load case included |
| G5 | Overload, service life, heat | bearing, gearbox shaft, rail, bevel pair, motor each have a computed line with a limit |
| G6 | Cable | length reserve, bend radius and clearance over the whole cycle on both chains (Moodle requirement) |
| G7 | Simulation | all E4 results newer than the current masses, nothing dropped, no contact |
| G8 | Cell safety | hazard list, safety distance, stopping distance, performance level |
| G9 | Texts and numbers | no stale numbers, labels or dead references in our files |
| G10 | Hand calculation | runs without error, formulas render, summary shows results |
| G11 | Drawings | assembly drawing + at least 3 part drawings, rebuilt from the current model, names and group on every sheet |
| G12 | Cell animation | `cell_play.FCMacro` runs in the FreeCAD GUI, cable shown |
| G13 | Report and submission | report PDF, ZIP in the prescribed structure, names and group in every document |

Not touched: `Viktoriia/`, the slides. Findings for her part go to her as a list.
