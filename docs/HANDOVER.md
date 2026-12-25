# Handover

**24 Dec 2026, branch `master`, done except for the manual steps below. All feedback (interim presentation, project review of 27 Nov, assignment text) is worked
into part B; goals and checks in [`FEEDBACK_PLAN.md`](FEEDBACK_PLAN.md), checked by `uv run scripts/check_goals.py`.
Final submission and review: 22 Jan 2027.**

## State

- **CAD:** `Elias/02_CAD_Body` builds the gripper, the parts list and the checks (mass, interference, walls, assembly
  sequence). Changed since 12 Dec: Kendrion permanent-magnet brake, KHK racks, robot-grade hybrid cable, encoder support,
  cable gland on a 45° boss.
- **Bought parts:** shop link per position in `out/bom.xlsx`, checked by `shop_links.py`; parts without a manufacturer
  STEP are modelled after the datasheet (`parts/`).
- **Verification:** grip and overload safety, service life and motor temperature in `design_checks.py`; cycle, stop,
  cable and grip in `Elias/04_Simulation`; jaw train and V4 comparison in `Elias/05_FEM`.
- **Cell model (24 Dec):** solid clear panels, door and top cover as in `Elias/06_Cell/CELL_SAFETY.md`, both cycle videos
  rendered again; clearances and stopping unchanged. The report uses German versions of the diagrams (`*_de.png`), written by
  the same scripts as the English ones.
- **Documents (German):** drawings `Elias/03_Drawing/*.pdf`, hand calculation `Elias/08_Handrechnung/handrechnung.pdf`,
  report `shared/report/Projektbericht_Gruppe10.pdf`, ZIP by `scripts/pack_submission.py`.

## Open

- [ ] Both authors read the report; the parts on concept, sizing and jaws summarise Viktoriia's notebooks.
- [ ] Pass the report and the review notes on to Viktoriia.
- [ ] Open the five shop links that block scripts in a browser: parts list pos. 13, 18, 26, cabinet pos. 2, 3.
- [ ] Upload the ZIP to Moodle (not done by any script).
- [ ] Optional: the older explainer film (`cell_clean.mp4`, `Elias/07_Render`) still shows the wire mesh fence.
- [ ] V5: printed jaw and friction test, if it is carried out.
- [ ] Commissioning, outside this virtual project: confirm the path in RobotStudio, measure the position of the R2
      connector and the bending stiffness of the cable, confirm the pad service interval.

## Order after a CAD change

`FreeCAD`: scripts run headless with `FC_SCRIPT=<absolute path> freecadcmd scripts/fcrun.py` (FreeCAD 26.3; `fcrun.py` sets
`sys.argv[0]`, which the scripts use for their paths).

1. `Elias/02_CAD_Body/build.py` (FreeCAD)
2. `Elias/03_Drawing/drawing_export.py`, `centre_lines.py`, `part_export.py` (FreeCAD), then `drawing_sheet.py`,
   `part_sheets.py`
3. `Elias/02_CAD_Body/bom_xlsx.py`, `cost_estimate.py`, `shop_links.py`
4. `Elias/04_Simulation/build_model.py`, then `e4_cycle.py`, `clearance.py`, `e_stop.py`, `stop_clearance.py`,
   `validate_grip.py`, `cable.py`
5. `Elias/05_FEM/export_train.py` (FreeCAD), then `fem_train.py 2.0`, `v4_check.py`, `convergence.py`, `tilt_check.py`
6. `Elias/02_CAD_Body/design_checks.py`, `drive_margin.py`
7. `scripts/notebook_pdf.py` for the hand calculation, `shared/report/build_report.py`, `scripts/freeze_results.py`,
   `scripts/pack_submission.py`, `scripts/check_goals.py`

## Traps

- `v4_check.py` depends on the clamp height of the holder: after a change of `HOLDER_Z_LOW` the FEM has to be rerun,
  otherwise V4 is compared with the old clamp.
- `cost_estimate.py` maps prices by parts list position: check it after parts are added or renamed.
- Some shops refuse scripted requests; those links are marked `blocked` and have to be opened in a browser.
- MuJoCo lets transparent panes cast full shadows: the cell videos therefore run without shadows.
- After a change of `Elias/06_Cell/simready/cell_parts.py`: run it, then `build_model.py`, then `cell_video.py` with and
  without `--de`.
- Virtual design only: no supplier queries, datasheet gaps are marked assumptions.
- `Viktoriia/` and the slides are only changed by their author.

## Next step

Read `shared/report/Projektbericht_Gruppe10.pdf`. After any correction in `shared/report/report.tex`: `uv run shared/report/build_report.py`,
`uv run scripts/pack_submission.py`, `uv run scripts/check_goals.py`, then upload the ZIP.
