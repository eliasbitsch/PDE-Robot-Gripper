# 08 - Handrechnung

`handrechnung.py` (marimo, German): compact engineering hand calculation of the drive chain - grip force, motor and
brake, rack/pinion tooth root and flank (DIN 3990 simplified, Roloff/Matek ch. 21), bevel pair (KHK rating), 608
bearings (static, spiral bevel forces), ball rail S0, quick-change pins. Given - formula - values - result - check,
values from `gripper_params.py`, literature values cited with their Roloff/Matek table and marked in
`02_CAD_Body/vendor/marked/roloff_matek_marked.pdf` (`mark_literature.py`). Same results as V2 (Viktoriia), which
keeps the full derivations and variants.

`marimo edit handrechnung.py` for the live notebook. The PDF for the submission, `handrechnung.pdf`, is printed by
`scripts/notebook_pdf.py` after `02_CAD_Body/design_checks.py`.
