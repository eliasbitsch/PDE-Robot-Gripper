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
    vals += mark_rwe()
    json.dump(vals, open(OUT_JSON, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(OUT_PDF)
    print(OUT_JSON, len(vals), "values")


# Lecture slides RWE (Roboterwerkzeuge/Endeffektoren, M. Berger): the tables are images, so the values are framed by
# rectangles in PDF points (page 720 x 540).
RWE_SLIDES = os.environ.get("RWE_ROE2", "C:/git/FH/RWE/moodle/05_Wirkpaarkenngrößen/1_ROE_2_Wirkpaarkenngrößen_KF.pdf")
OUT_RWE = os.path.join(HERE, "vendor", "marked", "rwe_berger_marked.pdf")
# (id, pdf page, printed sheet, what, rectangles, value, used for)
RWE_ENTRIES = [
    ("rwe_grip_formula", 49, "ROE_2 Blatt 51", "Greifkraft ebene Backen", [(17, 207, 395, 290)],
     "F_G = F_R * S / mu * 1/2 (zwei ebene Backen, Kraftschluss)", "Greifkraftformel Handrechnung 1 / V2 § 1"),
    ("rwe_mu_pa", 49, "ROE_2 Blatt 51", "Haftreibungszahl", [(405, 410, 712, 428)],
     "Stahl auf Polyamid: trocken 0,3, geschmiert 0,15", "untere Grenze für mu: Bauteil PA 6 geölt"),
    ("rwe_mu_belag", 49, "ROE_2 Blatt 51", "Haftreibungszahl", [(405, 429, 712, 447)],
     "Stahl auf Reibbelag: trocken 0,6, geschmiert 0,3", "obere Grenze für mu: NBR-Belag geölt; Auslegungswert mu = 0,2 dazwischen"),
]


def mark_rwe():
    if not os.path.exists(RWE_SLIDES):
        print("RWE slides not found:", RWE_SLIDES)
        return []
    src = fitz.open(RWE_SLIDES)
    out = fitz.open()
    for pno in sorted({e[1] for e in RWE_ENTRIES}):
        sp = src[pno - 1]
        r = sp.rect
        page = out.new_page(width=r.width, height=r.height + STRIP)
        page.show_pdf_page(fitz.Rect(0, STRIP, r.width, r.height + STRIP), src, pno - 1, overlay=True)
        page.insert_text((24, 14), "RWE / ROE_2 (M. Berger) - verwendete Werte (rot umrahmt):", fontsize=8, color=RED)
        for i, (key, p, sheet, what, rects, value, why) in enumerate([e for e in RWE_ENTRIES if e[1] == pno]):
            for x0, y0, x1, y1 in rects:
                page.draw_rect(fitz.Rect(x0, y0 + STRIP, x1, y1 + STRIP), color=RED, width=1.6, overlay=True)
                page.draw_rect(fitz.Rect(x0, y0 + STRIP, x1, y1 + STRIP), color=None, fill=YELLOW, fill_opacity=0.25, overlay=True)
            page.insert_text((24, 26 + 9 * i), f"[{sheet}] {value} -> {why}"[:160], fontsize=6.8, color=RED)
    out.save(OUT_RWE, garbage=3, deflate=True)
    print(OUT_RWE)
    return [dict(id=k, source="RWE Foliensatz ROE_2 Wirkpaarkenngrößen (M. Berger)", table=s, page=p, value=v, used_for=w)
            for k, p, s, _, _, v, w in RWE_ENTRIES]


if __name__ == "__main__":
    main()
