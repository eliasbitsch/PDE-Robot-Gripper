# /// script
# requires-python = ">=3.10"
# dependencies = ["openpyxl"]
# ///
"""BOM as Excel with clickable links: out/bom.csv + out/bom_map.json -> out/bom.xlsx

uv run bom_xlsx.py          (after build.py; the CSV stays the source)

Bought parts link to an online shop where the exact part (or its catalogue series) can be ordered; where no shop page
was found, and for standard parts (any supplier), to a Google Shopping search for the designation. Own parts and the
pad plate are made to drawing and link to their STL in out/stl/ (relative link, opens in the default viewer).
"""
import csv
import json
import os
import re
import urllib.parse

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# (substring of "Standard / supplier" or "Designation", link, note); first match wins
def shop_search(q):
    return "https://www.google.com/search?tbm=shop&q=" + urllib.parse.quote_plus(q)


LINKS = [
    ("KHK SMSG1.5-20", "https://catalog.khkgears.us/viewitems/miter-gears/ground-spiral-miter-gears-smsg",
     "KHK USA online catalogue with prices (SMSG1.5-20R / -20L, bore 8)"),
    ("R0445 203 31", "https://eltra-trade.com/products/bosch-rexroth-r044520331", "Eltra Trade, R044520331"),
    ("R0444 213 01", shop_search("Rexroth R044421301"), "no shop page found: shopping search for R044421301"),
    ("SKINTOP", "https://de.rs-online.com/web/p/products/3658494",
     "RS, Lapp SKINTOP M16 clamping 4.5 ... 10 mm (fits the 8-9 mm hybrid cable); check the type ST-M on the page"),
    ("608-2Z", "https://uk.rs-online.com/web/p/ball-bearings/2600562", "RS, FAG 608-2Z-HLN"),
    ("NME2", "https://www.nanotec.com/eu/de/produkte/8466-high-resolution-magnetic-encoder",
     "Nanotec, sold only mounted on the motor (combination article)"),
    ("BRAKE-BKE", shop_search("Nanotec BRAKE-BKE-0,4-5,0"), "shopping search; order from Nanotec with the motor"),
    ("GP42-S1-7-SR", "https://www.nanotec.com/eu/de/produkte/2725-gp42-s1-7-sr", "Nanotec, only with a motor"),
    ("ST4118", "https://www.nanotec.com/eu/de/produkte/250-st4118-schrittmotor-nema-17", "Nanotec online shop"),
    ("HELICOIL plus M5 x 1.5 d", "https://www.hoffmann-group.com/AT/de/hoa/p/082812-M5", "Hoffmann Group, set 1.5 d M5"),
    ("HELICOIL plus M5 x 1 d", "https://www.hoffmann-group.com/AT/de/hoa/p/082810-M5", "Hoffmann Group, set 1 d M5"),
    ("DIN 653 M5x20", "https://www.ehorst.de/en/Raendelschraube-flach-DIN-653-M5-20-Stahl-brueniert-5-8-1210868.html",
     "ehorst (Ganter), steel blackened 5.8, pack of 25"),
    ("Mink", shop_search("Mink Leistenbürste"), "shopping search, Mink strip brush"),
    ("Maedler", "https://www.maedler.de/Article/22460800",
     "Maedler 22460800, C45K m = 1, 10 x 10 x 1000 (cut to length); Maedler lists no 10 x 12, check the height"),
    ("Pad plate", "https://de.rs-online.com/web/p/gummimatten/2035139",
     "NBR 70 Shore A sheet 3 mm, oil resistant (RS PRO); vulcanised onto the steel plate by a rubber-metal supplier"),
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
            url, note = stl_for(pos, bom_map), "made to drawing, no shop: 3D model (STL)"
        if url is None and sup.startswith("standard part"):
            q = re.sub(r"\s*\(.*?\)", "", des).split(",")[0]
            url, note = shop_search(q), "standard part, shopping search"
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
