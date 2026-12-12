# Handover

**12 Dec 2026, branch `master`, status: interim-presentation feedback (Probst) worked in; model, drawings, BOM and
hand calculation are consistent and pushed. Final submission (22 Jan 2027) still needs the report and the items below.**

## Done (12 Dec)

- Probst feedback, answers in `Elias/02_CAD_Body/CAD_PLAN.md` ("Review interim presentation"): fillets R3/R2 on all
  milled parts (`core.fillet_concave`), ribs on the motor bracket, tooth chamfer 0.3 (racks in the model, pinion as a
  drawing note), grease port DIN 908 M8x1 in the hood, thumb screw with polyamide locking patch, laser-cut cover,
  housing stays milled (reason in CAD_PLAN).
- Screws M5 wherever the joint allows it; exceptions with reasons in CAD_PLAN ("Screws at least M5").
- T-jaw (`core.jaw`) instead of the V3 jaw, pad plates 2 x M5x6. Mass 3.031 kg, moving 359 / 412 g.
- Hardness and literature: `Elias/02_CAD_Body/mark_literature.py` marks Roloff/Matek TB 20-1 and the RWE slide
  ROE_2 sheet 51 (Berger) -> `vendor/marked/*_marked.pdf` (git-ignored, copyrighted), `literature_values.json`.
- Drawings: centre lines (`03_Drawing/centre_lines.py`), part drawings for 13 parts (`part_export.py`,
  `part_sheets.py` -> `part_drawings.pdf`), assembly drawing notes.
- BOM as Excel with shop links: `Elias/02_CAD_Body/bom_xlsx.py` -> `out/bom.xlsx`.
- Hand calculation (German, technical): `Elias/08_Handrechnung/handrechnung.py` incl. bearing life (DIN ISO 281,
  oscillating) and pad life / service interval; same numbers as V2.
- Cell animation in FreeCAD with cable gland -> R2 -> R1 -> cabinet: `Elias/06_Cell/cell_play.FCMacro` (tested
  headless only, see Traps).
- PLAN.md points 10-21 done, 22 first version.

## Open (ordered)

- [ ] Run `Elias/06_Cell/cell_play.FCMacro` in the FreeCAD GUI once and check the dock (only tested headless).
- [ ] Rerun the MuJoCo results with the new moving masses (+4 g per jaw): `Elias/04_Simulation` (validate_grip,
      e4_cycle, robustness on the Razer Blade).
- [ ] Report PDF and `shared/submission/` (documentation = 10 points) - still missing.
- [ ] Older review items from 27 Nov still open: `drive_margin.py` F_NEED lift case, one acceptance table for the
      safety factors (S = 2 source; vertical e-stop S 1.10), stale numbers in READMEs/PLAN/`cad/params.py`, FEM
      wording (holder 6082 T6, calibrated spreading), validation notebook 0.3 vs 0.4 s, reproducibility
      (`pyproject.toml` deps, results in git-ignored `out/`), cell safety (ISO 12100/13849/13857), service life of
      the bevel pair and the rail carriages, brake claims.
- [ ] Raise with Viktoriia (do not edit her files): V2 rates the racks as C45 normalised (now induction hardened in
      the BOM, V2 stays conservative); V2/V4 refer to the V3 jaw, the model now uses the T-jaw.
- [ ] 3D-print version (only if wanted): M5 holes to heat-set insert size (about d 6.4) or through bolts + nuts.

## Traps and assumptions

- `fc.sh` does not exist on the Alienware. Headless FreeCAD:
  `FC_SCRIPT=<abs path to script> freecadcmd scripts/fcrun.py` (sets `sys.argv[0]`, which `build.py` and the E3
  scripts use for their paths). FreeCAD 1.1: `%LOCALAPPDATA%\Programs\FreeCAD 1.1\bin\freecadcmd.exe`.
- The FreeCAD MCP server stopped answering (addon 0.1.27 vs freecad-mcp 0.1.33); GUI work by running macros by hand.
- Order after any CAD change: `build.py` -> `03_Drawing/drawing_export.py`, `centre_lines.py`, `part_export.py`
  (all freecadcmd) -> `drawing_sheet.py`, `part_sheets.py`, `02_CAD_Body/bom_xlsx.py`, `cost_estimate.py`.
- `cost_estimate.py` maps prices by BOM position number: check it after parts are added or renamed.
- Viktoriia's notebooks, slides and folder are never edited by us; repo texts name the jaw neutrally ("T-jaw").
- Virtual design only: no supplier queries; datasheet gaps are assumptions. Pad service interval 12 months is an
  assumption to confirm in V5.
- Deck: no PowerPoint changes unless Elias asks (slide 8 still says "plunger" for the jaw retention).

## Continue

```sh
cd Elias/02_CAD_Body && FC_SCRIPT=$PWD/build.py freecadcmd ../../scripts/fcrun.py   # rebuild model + BOM
uv run bom_xlsx.py                                                                   # Excel BOM with links
cd ../08_Handrechnung && marimo edit handrechnung.py                                 # hand calculation
```
