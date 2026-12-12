# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf"]
# ///
"""Mark every value we take from Roloff/Matek (and other literature) in the source, like mark_datasheets.py does for
vendor data sheets.

uv run mark_literature.py [path to Roloff_Matek_Tabellenbuch.pdf]
  -> vendor/marked/roloff_matek_marked.pdf   only the pages we use, values highlighted in their table row, a strip
                                             above each page says what each value is used for (book stays out of
                                             the public repo)
  -> literature_values.json                  committed: value, table, printed page and what we use it for

Default source: the Tabellenbuch in Elias' Google Drive (21st edition set); set RM_TB or pass the path.
"""
import json
import os
import sys

import pymupdf as fitz

HERE = os.path.dirname(os.path.abspath(__file__))
RM_TB = (sys.argv[1] if len(sys.argv) > 1 else
         os.environ.get("RM_TB", "G:/Meine Ablage/HTL/2BHME/Mechanik/Roloff_Matek_Tabellenbuch_neu.pdf"))
OUT_PDF = os.path.join(HERE, "vendor", "marked", "roloff_matek_marked.pdf")
OUT_JSON = os.path.join(HERE, "literature_values.json")
YELLOW, RED = (1.0, 0.9, 0.1), (0.85, 0.1, 0.1)
STRIP = 70.0                                       # pt added above each page for the notes

# (id, pdf page (1-based), printed page, table, (first row, last row), needles, value, used for)
ENTRIES = [
    ("hard_16MnCr5", 215, 207, "TB 20-1 Nr. 29", (29, 31), ["16MnCr5", "58 . . . 62 HRC"],
     "16MnCr5 einsatzgehärtet: Flankenhärte 58 ... 62 HRC",
     "Ritzelwelle (Pos. 8): Werkstoff und Härteangabe 58 ... 62 HRC"),
    ("sigma_16MnCr5", 215, 207, "TB 20-1 Nr. 29", (29, 31), ["310 . . . 525", "1300 . . . 1650"],
     "16MnCr5 einsatzgehärtet: sigma_F,lim 310 ... 525, sigma_H,lim 1300 ... 1650 N/mm²",
     "Ritzelwelle: Zahnfuß- und Flankenfestigkeit (untere Werte ML)"),
    ("hard_C45_ind", 215, 207, "TB 20-1 Nr. 19", (19, 22), ["C45E", "Umlaufha", "50 HRC", "56 HRC"],
     "C45E flamm- oder induktionsgehärtet: 50 ... 56 HRC",
     "Zahnstangen (Pos. 19/20) und Kegelräder S45C (Pos. 21/22): Härte >= 50 HRC (LV-Leiter: ca. 51 HRC)"),
    ("sigma_C45_ind", 215, 207, "TB 20-1 Nr. 19", (19, 22), ["230 . . . 380", "980 . . . 1275"],
     "C45E induktionsgehärtet, Fuß mitgehärtet: sigma_F,lim 230 ... 380, sigma_H,lim 980 ... 1275 N/mm²",
     "Zahnstangen: Zahnfuß- und Flankenfestigkeit (untere Werte ML)"),
    ("hard_C45N", 215, 207, "TB 20-1 Nr. 13", (13, 13), ["C45E N", "190 HB", "470 . . . 590"],
     "C45E normalgeglüht: 190 HB, sigma_H,lim 470 ... 590 N/mm²",
     "Vergleich: ungehärtetes C45 hätte nur die halbe Flankenfestigkeit, deshalb gehärtet"),
]


def row_band(page, first, last):
    """y range of table rows first..last, found from the row numbers in the left 'Nr.' column."""
    w = page.rect.width

    def y_of(nr):
        hits = [r for r in page.search_for(str(nr)) if r.x0 < 0.15 * w and r.width < 14]
        return min(hits, key=lambda r: r.x0).y0 if hits else None
    y0 = y_of(first)
    y1 = y_of(last + 1)
    if y0 is None:
        return None
    return y0 - 2, (y1 - 1 if y1 else y0 + 60)


def main():
    if not os.path.exists(RM_TB):
        sys.exit(f"Roloff/Matek not found: {RM_TB} (pass the path or set RM_TB)")
    src = fitz.open(RM_TB)
    used_pages = sorted({e[1] for e in ENTRIES})
    notes = {p: [] for p in used_pages}
    marks = {p: [] for p in used_pages}             # highlight rects; drawn onto the copy (annotations do not carry over)
    for key, pno, printed, table, (ra, rb), needles, value, why in ENTRIES:
        page = src[pno - 1]
        band = row_band(page, ra, rb)
        for nd in needles:
            hits = [r for r in page.search_for(nd) if band is None or band[0] <= 0.5 * (r.y0 + r.y1) <= band[1]]
            if not hits:
                print(f"  {key}: '{nd}' not found in rows {ra}-{rb} on page {pno}")
            marks[pno] += hits
        notes[pno].append(f"[{table}]  {why}")
    out = fitz.open()
    for pno in used_pages:
        sp = src[pno - 1]
        r = sp.rect
        page = out.new_page(width=r.width, height=r.height + STRIP)
        page.show_pdf_page(fitz.Rect(0, STRIP, r.width, r.height + STRIP), src, pno - 1, keep_proportion=True,
                           overlay=True)
        for m in marks[pno]:
            page.draw_rect(fitz.Rect(m.x0 - 1, m.y0 + STRIP, m.x1 + 1, m.y1 + STRIP), color=None, fill=YELLOW,
                           fill_opacity=0.45, overlay=True)
        page.insert_text((24, 14), "Roloff/Matek Tabellenbuch - verwendete Werte (gelb markiert):", fontsize=8, color=RED)
        for i, n in enumerate(notes[pno]):
            page.insert_text((24, 26 + 9 * i), n[:160], fontsize=6.8, color=RED)
    os.makedirs(os.path.dirname(OUT_PDF), exist_ok=True)
    out.save(OUT_PDF, garbage=3, deflate=True)
    vals = [dict(id=k, source="Roloff/Matek Tabellenbuch (21. Aufl.)", table=t, page=pp, value=v, used_for=w)
            for k, _, pp, t, _, _, v, w in ENTRIES]
    json.dump(vals, open(OUT_JSON, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(OUT_PDF)
    print(OUT_JSON, len(vals), "values")


if __name__ == "__main__":
    main()
