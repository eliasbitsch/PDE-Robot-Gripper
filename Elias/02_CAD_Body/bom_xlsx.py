# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl"]
# ///
"""BOM as Excel with clickable links: out/bom.csv + out/bom_map.json -> out/bom.xlsx

uv run bom_xlsx.py          (after build.py; the CSV stays the source)

Bought parts link to the manufacturer page or data sheet, own parts and the pad plate to their STL in out/stl/
(relative link, opens in the default viewer), standard parts get no link (any supplier).
"""
import csv
import json
import os

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# (substring of "Standard / supplier" or "Designation", link, note); first match wins
LINKS = [
    ("KHK SMSG1.5-20", "https://catalog.khkgears.us/viewitems/miter-gears/ground-spiral-miter-gears-smsg",
     "KHK catalogue, series SMSG"),
    ("R0445 203 31", "https://cz.misumi-ec.com/vona2/detail/221303469606", "Rexroth R0445 rail (Misumi listing)"),
    ("R0444 213 01", "https://www.boschrexroth.com/ics/cat/content/assets/Online/do/LT_Mini_BRS_Tech_Data_EN_20160712_150424.pdf",
     "Rexroth miniature ball rail systems, technical data"),
    ("SKINTOP", "https://buerklin.com/en/p/lapp/cable-glands/53111510/32P3113",
     "Lapp 53111510 (STR-M 16x1.5, grey); check the clamping range against the cable OD"),
    ("608-2Z", "https://uk.rs-online.com/web/p/ball-bearings/2600562", "FAG 608-2Z-HLN (RS)"),
    ("NME2", "https://www.nanotec.com/eu/en/products/2279-magnetic-encoders", "Nanotec magnetic encoders"),
    ("BRAKE-BKE", "https://www.nanotec.com/fileadmin/files/Datenblaetter/Bremsen/BKE/BRAKE-BKE-0_4-5_0.pdf",
     "Nanotec data sheet"),
    ("GP42-S1-7-SR", "https://www.nanotec.com/eu/de/produkte/2725-gp42-s1-7-sr", "Nanotec product page"),
    ("ST4118", "https://www.nanotec.com/eu/de/produkte/250-st4118-schrittmotor-nema-17", "Nanotec product page"),
    ("HELICOIL", "https://www.boellhoff.com/en/helicoil", "Boellhoff HELICOIL overview"),
    ("Mink", "https://mink-buersten.com/en/products/", "Mink strip brushes"),
    ("Maedler", "https://www.maedler.de/", "Maedler shop, rack m = 1 10 x 12 still to pick"),
]


def stl_for(pos, bom_map):
    for name, p in bom_map.items():
        f = os.path.join(OUT, "stl", f"{name}.stl")
        if p == pos and os.path.exists(f):
            return f"stl/{name}.stl"
    return None


def main():
    rows = list(csv.reader(open(os.path.join(OUT, "bom.csv"), encoding="utf-8"), delimiter=";"))
    bom_map = json.load(open(os.path.join(OUT, "bom_map.json")))
    head, body = rows[0], rows[1:]
    wb = Workbook()
    ws = wb.active
    ws.title = "BOM"
    ws.append(head + ["Link", "Link note"])
    for c in ws[1]:
        c.font = Font(bold=True)
    link_font = Font(color="0563C1", underline="single")
    for r in body:
        pos, sup, des = int(r[0]), r[3], r[2]
        url, note = None, ""
        for key, u, n in LINKS:
            if key in sup or key in des:
                url, note = u, n
                break
        if url is None and (sup.startswith("own part") or sup.startswith("bought to drawing")):
            url, note = stl_for(pos, bom_map), "3D model (STL)"
        ws.append(r + ["", note if url else ""])
        if url:
            c = ws.cell(row=ws.max_row, column=len(head) + 1, value="open")
            c.hyperlink, c.font = url, link_font
    for i, w in enumerate([5, 5, 60, 34, 18, 10, 8, 50], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A2"
    path = os.path.join(OUT, "bom.xlsx")
    wb.save(path)
    print(f"{len(body)} positions -> {path}")


if __name__ == "__main__":
    main()
