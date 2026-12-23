"""E3, part drawings step 2: one A3 sheet per own part (and per reworked bought part), German texts.

python part_sheets.py  (after freecadcmd part_export.py)  ->  part_drawings.pdf, out/parts/<name>.png

Every sheet: front, top and left view (first-angle projection, hidden edges thin dashed) and an isometric view, overall
dimensions, every hole marked with a letter where its axis faces the viewer and listed in the hole table (coordinates
from the datum corner, the bounding-box corner with the smallest x, y, z of the part as built), a notes block with
material, heat treatment, fits and surfaces, and the title block. Holes are dimensioned by coordinates (hole table),
as usual for CNC parts; the model (STEP) is the master for everything else.
"""
import json
import math
import os
import sys

import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drawing_sheet as DS  # noqa: E402

PDIR = os.path.join(HERE, "out", "parts")
SCALES = [(5, "5:1"), (2, "2:1"), (1, "1:1"), (0.5, "1:2"), (0.4, "1:2,5")]
AREA = (24, 58, 262, 282)                        # x0, y0, x1, y1 for the three views (title block and table right)

AX = {"front": (np.array([1.0, 0, 0]), np.array([0, 0, 1.0])),
      "top": (np.array([1.0, 0, 0]), np.array([0, 1.0, 0])),
      "left": (np.array([0, -1.0, 0]), np.array([0, 0, 1.0])),
      "iso": DS._iso_axes()}

GENERAL = "Allgemeintoleranzen ISO 2768-mK; Oberflächen Ra 3,2 wenn nicht angegeben; Kanten ISO 13715 -0,3"
MILL = "Innenecken R3 (Fräser d6), Innenkanten R2; scharfe Kanten gebrochen"

# name: (title, drawing no., material, process, notes)
META = {
    "Housing": ("Getriebegehäuse", "010", "EN AW-6082 T6, eloxiert", "aus dem Vollen gefräst",
                ["Lagersitze Ø22 H7 (608-2Z), koaxial 0,02; Schulter Ø15", "Einstich DIN 472 für Sicherungsring 22 x 1",
                 "Schienenauflage eben 0,02 (Schiene gegen Lineal ausgerichtet)",
                 "Gewinde M3 Schiene, M5 Deckel, HELICOIL M5 x 1 d Antriebswinkel", MILL]),
    "Cover": ("Bodendeckel", "011", "EN AW-6082 T6, Blech 3 mm", "gelasert, Senkungen 90° gebohrt",
              ["Senkungen 90° für ISO 10642 M5", "Schlitzecken R3", "nicht gefräst (dünnes Blech)"]),
    "Hood": ("Antriebshaube", "012", "EN AW-6082 T6, eloxiert", "aus dem Vollen gefräst",
             ["Sitzring für Roboteradapter eben 0,05", "HELICOIL M5 x 1,5 d auf Lochkreis 62",
              "Schmieröffnung M8x1 für Verschlussschraube DIN 908 über dem Kegelradeingriff",
              "Gewinde M5 von unten (Haubenschrauben), M5 Kabelfensterplatte", MILL]),
    "Bracket": ("Antriebswinkel (Motorhalter)", "013", "EN AW-6082 T6", "gefräst",
                ["Anlagefläche Getriebeflansch eben 0,02, rechtwinklig 0,05 zur Fußfläche",
                 "Zentrierung Ø16 für Getriebewelle + Dichtring", "Rippen zwischen Wand und Füßen, Innenkanten R2", MILL]),
    "Slide_L": ("Schlitten links", "014", "EN AW-6082 T6", "gefräst",
                ["Wagenanschraubfläche eben 0,02", "Langlöcher Zahnstangenschrauben ±1 mm (Ausrichtung bei Montage)",
                 "Stiftbohrung Ø3 bei Montage gemeinsam mit der Zahnstange gerieben (3 H7)", MILL]),
    "Slide_R": ("Schlitten rechts", "015", "EN AW-6082 T6", "gefräst",
                ["Wagenanschraubfläche eben 0,02", "Langlöcher Zahnstangenschrauben ±1 mm (Ausrichtung bei Montage)",
                 "Stiftbohrung Ø3 bei Montage gemeinsam mit der Zahnstange gerieben (3 H7)", MILL]),
    "Holder_R": ("Backenhalter rechts (links spiegelbildlich)", "016", "EN AW-6082 T6", "gefräst",
                 ["Anlagefläche Backe eben 0,02, rechtwinklig 0,05 zur Schlittenfläche",
                  "Stiftbohrungen Ø4 H7 für ISO 8734 4 m6", "Durchgang Ø5,5 für Rändelschraube DIN 653 M5", MILL]),
    "Jaw_R": ("Greiferbacke rechts, T-Form (links spiegelbildlich)", "022", "EN AW-7075 T6, eloxiert", "gefräst",
              ["Anlagefläche am Halter eben 0,02; Rundloch + Langloch 4 F7 für Zylinderstifte ISO 8734 4 m6",
               "Gewinde M5 durch für Rändelschraube DIN 653", "Tasche 3 mm für Belagplatte, Ecken R3",
               "Belagplatte mit 2 x ISO 4762 M5x6 von außen, Köpfe 1,5 mm gesenkt", MILL]),
    "Adapter_ISO9409": ("Roboteradapter ISO 9409-1-40-4-M6", "017", "EN AW-6082 T6, eloxiert", "gedreht + gebohrt",
                        ["Zentrierbund Ø25 h7, Passstiftbohrung Ø6 H7 (ISO 9409-1-40)",
                         "Senkungen 90° für ISO 10642 M5 auf Lochkreis 62", "Senkungen Ø11 für M6 auf Lochkreis 40"]),
    "Pinion_Shaft": ("Ritzelwelle m = 1, z = 20", "018", "16MnCr5", "gedreht, wälzgefräst, einsatzgehärtet",
                     ["einsatzgehärtet 58 ... 62 HRC, Einsatzhärtungstiefe CHD 0,2 ... 0,3 (Roloff/Matek TB 20-1 Nr. 29)",
                      "Lagersitze Ø8 k5, Einstich DIN 471 für 8 x 0,8", "Passfedernut 2 N9 x 1,2 tief, 12 lang (DIN 6885 A 2x2)",
                      "Zahnenden gefast 0,3 x 45°"]),
    "Window_Plate": ("Kabelfensterplatte mit 45°-Stutzen", "019", "EN AW-6082 T6", "gefräst, gebohrt",
                     ["Stutzen Ø26 unter 45°, Gewinde M16x1,5 für Kabelverschraubung, 12 tief, Kernbohrung 14,5 durch", "Senkungen 90° für ISO 10642 M5"]),
    "Brake_Adapter": ("Bremsen-Adapterplatte", "023", "EN AW-6082 T6", "gefräst, gebohrt",
                      ["Bohrungen Ø3,4 mit Senkung 90° für ISO 10642 M3 (Bremse, Teilkreis 27)", "Durchgang für die B-Welle Ø9,6",
                       "beide Flächen eben und parallel 0,02"]),
    "Encoder_Support": ("Drehgeberhalter", "024", "EN AW-6082 T6", "gefräst, gebohrt",
                        ["trägt den Drehgeber NME2, Schraubfläche rechtwinklig 0,05 zur Fußfläche", MILL]),
    "Bevel_Wheel": ("Kegelrad (Nacharbeit Kaufteil KHK SMSG1.5-20L)", "020", "S45C, Zähne induktionsgehärtet 50 ... 60 HRC",
                    "Kaufteil, Nacharbeit gedreht",
                    ["Nabe auf Ø16 abdrehen, Stirnseite auf Einbaumaß 19 plandrehen",
                     "Bohrung Ø8 H7 (wie geliefert), Passfedernut 2 JS9 x 1,0 (DIN 6885)",
                     "Gewinde M4 für Gewindestift ISO 4029 (nur axial)", "Verzahnung unverändert"]),
    "Bevel_Pinion": ("Kegelritzel (Nacharbeit Kaufteil KHK SMSG1.5-20R)", "021", "S45C, Zähne induktionsgehärtet 50 ... 60 HRC",
                     "Kaufteil, Nacharbeit gedreht",
                     ["Nabe auf Ø16 x 5 abdrehen", "Bohrung Ø8 H7, Passfedernut 2 JS9 für die Feder der Getriebewelle",
                      "Gewinde M4 für Gewindestift ISO 4029 (nur axial)", "Verzahnung unverändert"]),
}

TURNED = {"Pinion_Shaft": {8.0: "k5 (Lagersitz)", 10.5: "(Bund)", 7.6: "(Einstich DIN 471)"}, "Adapter_ISO9409": {25.0: "h7 (Zentrierbund)", 76.0: ""},
          "Bevel_Wheel": {16.0: "(Nabe abgedreht)"}, "Bevel_Pinion": {16.0: "(Nabe abgedreht)"}}

GEAR = {"Pinion_Shaft": [("Modul m", "1 mm"), ("Zähnezahl z", "20"), ("Eingriffswinkel", "20°"),
                         ("Profilverschiebung x", "0"), ("Zahnbreite b", "10 mm"), ("Teilkreis d", "20 mm"),
                         ("Qualität", "8 (DIN 3961)"), ("Gegenrad", "Zahnstangen m = 1")]}


def fmt(v):
    """decimal comma, two decimals at most, no trailing zeros"""
    s = f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")
    return "0" if s == "-0" else s


NAMES = {2.5: "M3", 3.3: "M4", 4.2: "M5", 5.2: "HELICOIL M5", 7.0: "M8x1", 16.0: "M16x1,5",
         22.0: "Ø22 H7", 8.0: "Ø8 H7", 4.0: "Ø4 H7", 6.0: "Ø6 H7", 3.0: "Ø3 H7", 23.0: "Einstich Ø23", 52.0: "Ø52"}


def hole_text(steps, through, depth):
    """All steps, largest first: name (thread, fit or diameter) and length; the smallest goes through if the hole does."""
    d0 = min(st[0] for st in steps)
    parts = []
    for d, l in sorted(steps, key=lambda st: -st[0]):
        nm = NAMES.get(round(d, 1), f"Ø{fmt(d)}")
        parts.append(f"{nm} durch" if (through and d == d0) else f"{nm} x {fmt(l)}")
    return "; ".join(parts)


def fix(J, view):
    M = np.array(J["views"][view]["M"])
    pts = np.array([[0, 0, 0], [100, 0, 0], [0, 100, 0], [0, 0, 100], [50, 70, 30]], float)
    uv = np.c_[pts, np.ones(len(pts))] @ M
    h, v = AX[view]
    return np.linalg.lstsq(np.c_[uv, np.ones(len(uv))], np.c_[pts @ h, pts @ v], rcond=None)[0]


def extent(J, view):
    X = fix(J, view)
    pts = np.array([p for pl in J["views"][view]["visible"] for p in pl])
    q = np.c_[pts, np.ones(len(pts))] @ X
    return X, q.min(axis=0), q.max(axis=0)


def draw(sh, J, view, X, o, s, lw=DS.LW_THICK, hidden=True):
    for key, w, dash in (("visible", lw, None), ("hidden", DS.LW_THIN, (4, 2))):
        if key == "hidden" and not hidden:
            continue
        for pl in J["views"][view][key]:
            a = (np.c_[np.array(pl), np.ones(len(pl))] @ X) * s + o
            kw = dict(dashes=dash) if dash else {}
            sh.ax.plot(a[:, 0], a[:, 1], color="black", lw=DS.mm(w), solid_capstyle="round", **kw)


def spread(vals, gap):
    """Positions close to vals (ascending) that keep the minimum gap."""
    p = list(vals)
    for _ in range(400):
        moved = False
        for i in range(len(p) - 1):
            d = gap - (p[i + 1] - p[i])
            if d > 1e-6:
                p[i] -= d / 2
                p[i + 1] += d / 2
                moved = True
        if not moved:
            break
    return p


def ordinates(sh, J, ex, o, s):
    """Coordinate dimensions (ISO 129-1) from the datum corner for every face square to an axis: x under the front or
    top view, y right of the top view, z right of the left view. The line starts at the face it belongs to."""
    thin = dict(color="#444444", lw=DS.mm(0.13))
    jobs = {("front", 0): [], ("top", 0): [], ("top", 1): [], ("left", 1): []}
    for p in J["planes"]:
        (x, y, z), v = p["ext"], p["pos"]
        if abs(v) < 0.01:
            continue
        if p["axis"] == "x":
            jobs[("front", 0) if z[0] <= y[0] else ("top", 0)].append((v, z[0] if z[0] <= y[0] else y[0]))
        elif p["axis"] == "y":
            jobs[("top", 1)].append((v, x[1]))
        else:
            jobs[("left", 1)].append((v, -y[0]))
    for (view, along), items in jobs.items():
        if not items:
            continue
        items.sort()
        lo, hi = ex[view][1] * s + o[view], ex[view][2] * s + o[view]
        pos = [v * s + o[view][along] for v, _ in items]
        for (v, start), c, t in zip(items, pos, spread(pos, 3.2)):
            if along == 0:
                y0 = lo[1] - 3
                sh.ax.plot([c, c, t, t], [start * s + o[view][1], y0, y0 - 4, y0 - 5.5], **thin)
                sh.text(t, y0 - 6, fmt(v), 2.5, rotation=90, ha="center", va="top")
            else:
                x0 = hi[0] + 3
                sh.ax.plot([start * s + o[view][0], x0, x0 + 4, x0 + 5.5], [c, c, t, t], **thin)
                sh.text(x0 + 6, t, fmt(v), 2.5, ha="left", va="center")


def sheet(pdf, name):
    J = json.load(open(os.path.join(PDIR, f"{name}.json")))
    title, no, mat, proc, notes = META[name]
    ex = {v: extent(J, v) for v in ("front", "top", "left", "iso")}
    w = lambda v: ex[v][2][0] - ex[v][1][0]
    h = lambda v: ex[v][2][1] - ex[v][1][1]
    gap = 26
    s, slab = SCALES[-1]
    for sc, lab in SCALES:
        if (w("front") + w("left")) * sc + gap * 2 <= AREA[2] - AREA[0] and (h("front") + h("top")) * sc + gap * 2 <= AREA[3] - AREA[1]:
            s, slab = sc, lab
            break
    sh = DS.Sheet(title=title, number=f"PDE-G10-E3-{no}")
    # first-angle: front upper left, left view to its right, top view below it
    fx0 = AREA[0] + 14
    fy1 = AREA[3] - 10
    o = {}
    o["front"] = np.array([fx0, fy1 - h("front") * s]) - ex["front"][1] * s
    o["left"] = np.array([fx0 + w("front") * s + gap, 0]) - [ex["left"][1][0] * s, 0]
    o["left"][1] = o["front"][1] + (ex["front"][1][1] - ex["left"][1][1]) * s
    o["top"] = np.array([0, fy1 - h("front") * s - gap - h("top") * s]) - [0, ex["top"][1][1] * s]
    o["top"][0] = o["front"][0] + (ex["front"][1][0] - ex["top"][1][0]) * s
    for v in ("front", "left", "top"):
        draw(sh, J, v, ex[v][0], o[v], s)
    # iso: small, in the free corner right of the top view
    si = min(s, 70 / max(w("iso"), h("iso")))
    oi = np.array([AREA[2] - 6 - w("iso") * si, AREA[1] + 4]) - ex["iso"][1] * si
    if oi[0] + ex["iso"][1][0] * si < o["top"][0] + ex["top"][2][0] * s + 10:
        oi = None
    if oi is not None:
        draw(sh, J, "iso", ex["iso"][0], oi, si, lw=DS.LW_THIN, hidden=False)
    # overall dimensions
    lo, hi = ex["front"][1] * s + o["front"], ex["front"][2] * s + o["front"]
    DS.dim_h(sh, lo[0], hi[0], hi[1] + 8, hi[1], hi[1], fmt(J["bbox"][0]))
    DS.dim_v(sh, lo[1], hi[1], lo[0] - 8, lo[0], lo[0], fmt(J["bbox"][2]))
    lt, ht = ex["top"][1] * s + o["top"], ex["top"][2] * s + o["top"]
    DS.dim_v(sh, lt[1], ht[1], lt[0] - 8, lt[0], lt[0], fmt(J["bbox"][1]))
    ordinates(sh, J, ex, o, s)
    # datum corner (origin of the hole table) in front and top view
    for v, (hx, vy) in (("front", (0, 2)), ("top", (0, 1))):
        c = ex[v][1] * s + o[v]
        sh.ax.add_patch(Circle(c, 1.6, fill=False, lw=DS.mm(DS.LW_THIN)))
        sh.text(c[0] - 2.5, c[1] - 4.5, "0", 2.8, ha="right")
    # holes: letter in the view whose direction is the hole axis
    rows = []
    letters = [chr(ord("A") + i) for i in range(26)] + [f"A{i}" for i in range(1, 30)]
    k = 0
    for hle in sorted(J["holes"], key=lambda q: (-max(st[0] for st in q["steps"]), q["entry"][0], q["entry"][1])):
        a = np.array(hle["axis"])
        view = None
        for v in ("top", "front", "left"):
            d = np.array(J["views"][v]["dir"])
            if abs(abs(a @ d) - 1) < 1e-3:
                view = v
                break
        lab = letters[k]
        k += 1
        e = np.array(hle["entry"])
        if view:
            hv, vv = AX[view]
            c = np.array([e @ hv, e @ vv]) * s + o[view]
            r = max(st[0] for st in hle["steps"]) / 2 * s + 1.5
            for dx, dy in ((r, 0), (0, r)):
                sh.ax.plot([c[0] - dx, c[0] + dx], [c[1] - dy, c[1] + dy], color="black", lw=DS.mm(DS.LW_THIN), dashes=(12, 2, 1.5, 2))
            sh.text(c[0] + r * 0.7 + 0.6, c[1] + r * 0.7 + 0.4, lab, 2.8, color="#1f4e9c", weight="bold")
        side = "schräg"
        if view:                                             # side the hole is made from
            near, far = {"top": ("oben", "unten"), "front": ("vorne", "hinten"), "left": ("links", "rechts")}[view]
            side = near if a @ np.array(J["views"][view]["dir"]) > 0 else far
        rows.append((lab, fmt(e[0]), fmt(e[1]), fmt(e[2]), hole_text(hle["steps"], hle["through"], hle["depth"]), side))
    # hole table
    tx, ty = 268, 278
    if rows:
        sh.text(tx, ty, "Bohrungstabelle (Maße ab Bezugsecke 0)", 3.2, weight="bold")
        ty -= 5.5
        cols = [(0, "Bez."), (9, "X"), (21, "Y"), (33, "Z"), (45, "Bohrung"), (124, "Seite")]
        for cx, lab in cols:
            sh.text(tx + cx, ty, lab, 2.6, weight="bold")
        rh = min(4.2, (ty - 120) / max(1, len(rows)))
        for r in rows:
            ty -= rh
            for (cx, _), val in zip(cols, r):
                sh.text(tx + cx, ty, val[:44], 2.4)
    if name not in TURNED and J["bosses"]:
        ty -= 8
        sh.text(tx, ty, "Zapfen und Nocken (Achse ab Bezugsecke)", 3.2, weight="bold")
        for q in J["bosses"][:12]:
            ty -= 4.2
            p0, p1 = q["p0"], q["p1"]
            sh.text(tx, ty, f"Ø{fmt(q['d'])}", 2.6)
            sh.text(tx + 22, ty, "   ".join(f"{ax} = {fmt(u)}" + ("" if abs(u - w_) < 0.01 else f" ... {fmt(w_)}")
                                             for ax, u, w_ in zip("xyz", p0, p1)), 2.6)
    # diameters of turned parts
    if name in TURNED and J.get("outer"):
        ty -= 8
        sh.text(tx, ty, "Durchmesser (Drehteil, Lage ab Bezugsecke)", 3.2, weight="bold")
        for d, ax, t0, t1 in J["outer"][:14]:
            ty -= 4.2
            fit = TURNED[name].get(round(d, 1), "")
            sh.text(tx, ty, f"Ø{fmt(d)} {fit}".strip(), 2.6)
            sh.text(tx + 40, ty, f"{ax} = {fmt(t0)} ... {fmt(t1)}  (Länge {fmt(t1 - t0)})", 2.6)
    # gear table
    gy = ty - 8
    if name in GEAR:
        sh.text(tx, gy, "Verzahnungsdaten", 3.2, weight="bold")
        for lab, val in GEAR[name]:
            gy -= 4.2
            sh.text(tx, gy, lab, 2.6)
            sh.text(tx + 45, gy, val, 2.6)
        gy -= 6
    # notes
    ny = min(gy, 118)
    sh.text(tx, ny, "Hinweise", 3.4, weight="bold")
    import textwrap
    lines = []
    shape = ["Koordinatenbemaßung ab Bezugsecke 0 (Flächen), Bohrungen siehe Tabelle"]
    if J["radii"]:
        shape.append("Radien: " + ", ".join(f"R{fmt(r)} ({c}x)" for r, c in J["radii"]))
    if J["chamfers"]:
        shape.append("Fasen: " + ", ".join(f"{fmt(c)} x 45° ({k}x)" for c, k in J["chamfers"]))
    for t in [f"Werkstoff: {mat}", f"Fertigung: {proc}"] + notes + shape + [GENERAL]:
        w_ = textwrap.wrap(t, 70)
        lines += [w_[0]] + ["   " + x for x in w_[1:]]
    for i, t in enumerate(lines):
        sh.text(tx, ny - 4.2 * (i + 1), t, 2.6)
    sh.title_block(1, 1, scale=slab, doc_type="Einzelteilzeichnung")
    png = os.path.join(PDIR, f"{name}.png")
    sh.save(pdf, png)
    print(name, slab, len(rows), "holes")


def main():
    with PdfPages(os.path.join(HERE, "part_drawings.pdf")) as pdf:
        for name in META:
            if os.path.exists(os.path.join(PDIR, f"{name}.json")):
                sheet(pdf, name)


if __name__ == "__main__":
    main()
