# E3 - Assembly drawing and parts list

Texts on the sheets are German (submission); designations are translated in `de.py`, the model keeps English.

`assembly_drawing.pdf`: sheet 1 assembly drawing (A3, 1:2, first-angle projection): full section A-A through the
drive axis, top view with the section line, view from the left, isometric view, balloons, main dimensions, fits;
sheet 2 parts list (ISO 7573) straight from `02_CAD_Body/out/bom.csv`.

Regenerate after a CAD change:

```sh
freecadcmd ../02_CAD_Body/build.py         # model, bom.csv, bom_map.json (part -> position)
freecadcmd drawing_export.py               # views as 2D line data (HLR projection, cut faces) -> out/views.json
freecadcmd centre_lines.py           # axes of round parts and open holes, visible per view -> out/axes.json
python drawing_sheet.py              # sheets -> assembly_drawing.pdf, previews in out/
```

Section per ISO 128-44: own parts and bearings are cut and hatched; shafts, screws, pins, keys, circlips and the
bought drive units (motor, gearbox, brake, encoder) stay uncut. Hidden edges are left out. Centre lines (ISO 128-2, thin long-dash dot) on every visible screw, pin, shaft, bearing,
gear and drive axis, centre crosses on axes and open holes facing the viewer.


`part_drawings.pdf`: one A3 part drawing per own part (housing, cover, hood, drive bracket, slides, jaw holder, robot
adapter, pinion shaft, cable window plate, T-jaw) and per reworked bought part (bevel wheel and pinion): front, top and left
view with hidden edges, iso view, overall dimensions, every hole lettered and listed in a hole table with coordinates
from the datum corner (CNC practice; the STEP is the master for everything else), material, heat treatment, fits,
gear data for the pinion shaft, diameters for turned parts. The pad plate is bought to drawing (rubber-metal).

```sh
freecadcmd part_export.py            # views, holes, turned diameters per part -> out/parts/<name>.json
python part_sheets.py                # sheets -> part_drawings.pdf, previews out/parts/<name>.png
```
