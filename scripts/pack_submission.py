"""Pack the submission ZIP in the folder structure prescribed by the assignment (Fig. 2).

uv run scripts/pack_submission.py  ->  shared/submission/Gruppe-10-PDE-Projekt-WS26.zip (git-ignored)

Stops when a file is missing or a PDF does not name both authors and the group. Nothing is uploaded.
"""
import os
import sys
import zipfile

import pymupdf

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ZIP = os.path.join(ROOT, "shared", "submission", "Gruppe-10-PDE-Projekt-WS26.zip")
CAD, SIM = "Elias/02_CAD_Body/out/", "Elias/04_Simulation/figures/"
FILES = {
    "1. Dokumentation und Berechnung": {
        "Projektbericht_Gruppe10.pdf": "shared/report/Projektbericht_Gruppe10.pdf",
        "Handrechnung_Gruppe10.pdf": "Elias/08_Handrechnung/handrechnung.pdf",
        "Stueckliste_Gruppe10.xlsx": CAD + "bom.xlsx"},
    "2. Konstruktionsdaten (3D-CAD-Daten)": {
        "Greifer_Gruppe10.step": CAD + "gripper.step",
        "Greifer_Gruppe10.FCStd": CAD + "gripper.FCStd",
        "Zelle_Gruppe10.FCStd": "Elias/06_Cell/out/cell.FCStd"},
    "3. Baugruppenzeichnung (Greifer)": {
        "Baugruppenzeichnung_Gruppe10.pdf": "Elias/03_Drawing/assembly_drawing.pdf",
        "Einzelteilzeichnungen_Gruppe10.pdf": "Elias/03_Drawing/part_drawings.pdf"},
    "4. Kollisionskontrolle und Bewegungsanalyse": {
        "Arbeitsablauf_Zelle_Gruppe10.mp4": SIM + "cell_takt.mp4",
        "Schliessen_Zeitlupe_Gruppe10.mp4": SIM + "closing_tolerant_50ms_off5mm_slow20.mp4",
        "Kollisionsprotokoll_Kette2.csv": "Elias/04_Simulation/out/e4_collision_log.csv",
        "Kollisionsprotokoll_Kette1.csv": "Elias/04_Simulation/out/e4_collision_log_chain1.csv"},
}


def check(path, name):
    if not os.path.exists(path):
        return "missing"
    if name.endswith(".pdf"):
        for i, p in enumerate(pymupdf.open(path)):
            t = p.get_text()
            if not ("Bitsch" in t and "Ovdiienko" in t and "10" in t):
                return f"names or group missing on page {i + 1}"
    return ""


def main():
    bad = [f"{d}/{n}: {e}" for d, files in FILES.items() for n, f in files.items() if (e := check(os.path.join(ROOT, f), n))]
    if bad:
        sys.exit("\n".join(bad))
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for d, files in FILES.items():
            for n, f in files.items():
                z.write(os.path.join(ROOT, f), f"{d}/{n}")
    print(f"{ZIP}: {os.path.getsize(ZIP) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
