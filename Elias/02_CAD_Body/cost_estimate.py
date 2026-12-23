"""Cost estimate of one gripper (prototype, lot size 1): python cost_estimate.py -> out/cost_estimate.json, .csv

Bought parts: distributor prices excl. VAT found online on 26 Nov 2026 ("catalogue"), the price of a comparable
part where the exact one is not listed ("benchmark"), or our estimate where the maker gives prices only on request
("estimate"). Own parts: raw material from the CAD stock size plus machining time x hourly rate; the time model
is below and deliberately simple: setups (CAM, clamping, first part) + material removal + finishing per setup.
No VAT, no assembly labour, no surface treatment (anodising) - listed as open in the notes.
"""
import csv
import json
import os

import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
BOM = {r["Pos"]: r for r in csv.DictReader(open(os.path.join(HERE, "out", "bom.csv"), encoding="utf-8"), delimiter=";")}
CAB = list(csv.DictReader(open(os.path.join(HERE, "out", "bom_cabinet.csv"), encoding="utf-8"), delimiter=";"))
BOM_MAP = json.load(open(os.path.join(HERE, "out", "bom_map.json")))

RATE = 85.0                     # EUR/h, 3-axis milling, middle of 70 - 120 EUR/h (job-shop guide values, DE 2026)
MRR = 10.0                      # cm3/min effective removal in aluminium incl. finishing passes (small parts, 3-axis)
T_SETUP = 0.5                   # h per clamping: CAM, fixture, zero point, first-part check
MATERIAL = {                    # EUR/kg cut-to-size small quantities, density g/cm3
    "EN AW-6082 T6": (9.0, 2.70), "EN AW-7075 T6": (22.0, 2.81), "16MnCr5 case hardened 58 ... 62 HRC": (6.0, 7.85),
}
OWN = {  # part name in the model -> (clampings, extra EUR for outside work, note)
    "Cover": (2, 0, "plate: contour, pockets, countersinks from both sides"),
    "Window_Plate": (1, 0, "small plate"),
    "Brake_Adapter": (1, 0, "small plate"),
    "Encoder_Support": (1, 0, "small block"),
    "Bracket": (3, 0, "bracket: three sides with holes"),
    "Hood": (4, 0, "hood: 86 % of the block is removed, four sides"),
    "Housing": (5, 0, "housing: bearing seats, rail face, pockets, five sides"),
    "Jaw_L": (3, 0, "T-jaw from plate"),
    "Holder_L": (3, 0, "holder"),
    "Pinion_Shaft": (2, 70, "turned + teeth hobbed (outside, 40 EUR) + case hardened (outside, 30 EUR)"),
    "Adapter_ISO9409": (2, 0, "turned flange, ISO 9409 bolt circle"),
    "Slide_L": (2, 0, "slide: two sides"),
}
OWN_POS = {str(BOM_MAP[n]): v for n, v in OWN.items()}
SRC = {
    "rs_carriage": "RS Components, Rexroth R044229401 size 12 carriage, EUR 105.73 (long version assumed +20 %)",
    "rs_rail": "RS Components, Rexroth R0445 size 12 rail 200 mm, GBP 74.89 (cut to 125 mm)",
    "farnell_motor": "Farnell, Nanotec ST4118X1404-A (same frame, other winding) EUR 47.98",
    "khk": "KHK catalogue (traceparts mirror), SMSG1.5-20R CAD 82.01 = about EUR 55",
    "rack": "C45 module 1 rack 10 x 12 x 500 mm from about EUR 20 (eBay) - 30 EUR (250 mm, trade); one bar for both racks",
    "digikey_psu": "DigiKey, Mean Well SDR-120-24 EUR 48.45",
    "digikey_buffer": "DigiKey, PULS UF20.241 EUR 288.78",
    "nanotec": "Nanotec lists prices on request only (and the encoder only with a motor): our estimate",
}
BOUGHT = {  # text in the designation -> (EUR each, kind, source)
    "Ball carriage": (127.0, "benchmark", SRC["rs_carriage"]), "Miniature ball rail": (80.0, "benchmark", SRC["rs_rail"]),
    "608-2Z": (5.0, "estimate", "608-2Z brand bearing"), "NME2": (70.0, "estimate", SRC["nanotec"]),
    "86 61103K00": (110.0, "estimate", "Kendrion, price on request: our estimate"),
    "GP42-S1-7-SR": (120.0, "estimate", SRC["nanotec"]), "ST4118": (50.0, "benchmark", SRC["farnell_motor"]),
    "Rack m = 1": (32.5, "estimate", SRC["rack"] + " + 15 EUR tooth hardening each"),
    "left hand": (75.0, "catalogue", SRC["khk"] + " + 20 EUR hub turning"),
    "right hand": (75.0, "catalogue", SRC["khk"] + " + 20 EUR hub turning and keyway"),
    "SKINTOP": (4.0, "estimate", "Lapp SKINTOP ST-M16"), "Pad plate": (40.0, "estimate", "rubber-metal pad, vulcanised to drawing, prototype"),
    "HELICOIL": (1.2, "estimate", "HELICOIL plus M5"), "Strip brush": (7.0, "catalogue", "enobi, about EUR 14 per metre, one bar for both"),
}
DRIVE = ("NME2", "86 61103K00", "GP42-S1-7-SR", "ST4118")
STD = {"ISO 10642 M3": 0.15, "ISO 10642 M5": 0.25, "DIN 7984": 0.3, "ISO 4762 M5": 0.2, "Screw plug": 1.5, "Sealing ring": 0.2, "ISO 4029": 0.25, "ISO 4762 M3": 0.12, "ISO 4762 M4": 0.18,
       "ISO 4762 M6": 0.3, "ISO 8734": 0.35, "Knurled thumb screw": 2.5, "Parallel key": 0.6, "Retaining ring DIN 471": 0.2,
       "Retaining ring DIN 472": 0.3, "Shim ring": 6.0}          # EUR each, catalogue level (shim ring: a set)
CABINET = {  # cabinet pos -> (EUR, kind, source)
    "1": (250.0, "estimate", SRC["nanotec"]), "2": (48.45, "catalogue", SRC["digikey_psu"]),
    "3": (288.78, "catalogue", SRC["digikey_buffer"]), "4": (15.0, "estimate", "1-pole C6 breaker"),
    "5": (8.0, "estimate", "fuse terminal"), "6": (80.2, "catalogue", "Buerklin, OELFLEX ROBOT 900 DP 5 x 2 x 0.34, EUR 16.04/m x 5 m"),
    "7": (10.0, "estimate", "control cable 3 m"), "8": (1.5, "estimate", "terminal block"),
}


def main():
    rows = []
    for pos, r in BOM.items():
        qty = int(r["Qty"])
        bought = next((k for k in BOUGHT if k in r["Designation"]), None)
        if pos in OWN_POS:
            clamps, extra, note = OWN_POS[pos]
            name = next(n for n, v in BOM_MAP.items() if str(v) == pos)
            m = trimesh.load(os.path.join(HERE, "out", "stl", name + ".stl"), force="mesh")
            stock = [x + (6 if x > 15 else 3) for x in m.extents]           # mm allowance per side pair
            v_stock, v_part = stock[0] * stock[1] * stock[2] / 1000, abs(m.volume) / 1000
            eur_kg, rho = MATERIAL[r["Material"]]
            mat = v_stock * rho / 1000 * eur_kg
            hours = clamps * T_SETUP + (v_stock - v_part) / MRR / 60
            rows.append(dict(pos=pos, qty=qty, part=r["Designation"], group="own part", kind="estimate",
                             material_eur=round(mat, 2), hours=round(hours, 2), extra_eur=extra,
                             each_eur=None, source=f"stock {' x '.join(f'{x:.0f}' for x in stock)} mm, "
                                                   f"{clamps} clampings, {note}"))
        elif bought:
            eur, kind, src = BOUGHT[bought]
            grp = "drive and electrics" if bought in DRIVE else "bought mechanical"
            rows.append(dict(pos=pos, qty=qty, part=r["Designation"], group=grp, kind=kind, each_eur=eur, source=src))
        else:
            assert r["Standard / supplier"] == "standard part", r["Designation"]
            eur = STD[next(k for k in STD if r["Designation"].startswith(k))]
            rows.append(dict(pos=pos, qty=qty, part=r["Designation"], group="standard part", kind="catalogue",
                             each_eur=eur, source="standard part, catalogue level"))
    for r in CAB:
        eur, kind, src = CABINET[r["Pos"]]
        rows.append(dict(pos="C" + r["Pos"], qty=int(r["Qty"]), part=r["Designation"], group="cabinet", kind=kind,
                         each_eur=eur, source=src))
    json.dump(dict(rate_eur_h=RATE, mrr_cm3_min=MRR, setup_h=T_SETUP, rows=rows,
                   notes=["prices excl. VAT, lot size 1, no assembly labour",
                          "no surface treatment: anodising of the aluminium parts would add about 10 - 20 EUR per part",
                          "Nanotec parts: prices on request only - estimates; ask Nanotec for a quote of the set"]),
              open(os.path.join(HERE, "out", "cost_estimate.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    with open(os.path.join(HERE, "out", "cost_estimate.csv"), "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["Pos", "Qty", "Part", "Group", "Kind", "Each EUR", "Material EUR", "Hours", "Extra EUR", "Total EUR", "Source"])
        tot = 0.0
        for r in rows:
            if r["group"] == "own part":
                t = r["qty"] * (r["material_eur"] + r["hours"] * RATE + r["extra_eur"])
            else:
                t = r["qty"] * r["each_eur"]
            tot += t
            w.writerow([r["pos"], r["qty"], r["part"], r["group"], r["kind"], r.get("each_eur") or "", r.get("material_eur", ""),
                        r.get("hours", ""), r.get("extra_eur", ""), f"{t:.2f}", r["source"]])
    print(f"total {tot:.0f} EUR at {RATE:.0f} EUR/h")


if __name__ == "__main__":
    main()
