# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl"]
# ///
"""BOM as Excel with clickable links: out/bom.csv, out/bom_cabinet.csv + shop_links.py -> out/bom.xlsx

uv run bom_xlsx.py          (after build.py; the CSV files stay the source)

Every bought part links to its product page (shop_links.py, checked there). Own parts link to their STL in out/stl/.
"""
import csv
import json
import os
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

import shop_links

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
LINK = Font(color="0563C1", underline="single")


def stl_for(pos, bom_map):
    for name, p in bom_map.items():
        if p == pos and os.path.exists(os.path.join(OUT, "stl", f"{name}.stl")):
            return f"stl/{name}.stl"
    return None


def sheet(ws, name, widths, bom_map=None):
    rows = list(csv.reader(open(os.path.join(OUT, f"{name}.csv"), encoding="utf-8"), delimiter=";"))
    ws.append(rows[0] + ["Shop link", "Shop / note"])
    for c in ws[1]:
        c.font = Font(bold=True)
    missing = []
    for r in rows[1:]:
        url, _, note = shop_links.find(r[2], r[3])
        if shop_links.is_own(r[3]):
            url, note = stl_for(int(r[0]), bom_map), "own part, 3D model (STL)"
        elif not url:
            missing.append(r[2])
        ws.append([int(v) if re.fullmatch(r"\d+", v) else v for v in r] + [url or "", note])
        if url:
            c = ws.cell(row=ws.max_row, column=len(r) + 1)
            c.hyperlink, c.font = url, LINK
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=True)
    ws.freeze_panes = "A2"
    return len(rows) - 1, missing


def main():
    wb = Workbook()
    n1, m1 = sheet(wb.active, "bom", [5, 5, 60, 34, 26, 10, 70, 45], json.load(open(os.path.join(OUT, "bom_map.json"))))
    wb.active.title = "Gripper"
    n2, m2 = sheet(wb.create_sheet("Cabinet"), "bom_cabinet", [5, 5, 60, 34, 50, 70, 45])
    path = os.path.join(OUT, "bom.xlsx")
    wb.save(path)
    print(f"{n1} + {n2} positions -> {path}; without link: {m1 + m2 or 'none'}")


if __name__ == "__main__":
    main()
