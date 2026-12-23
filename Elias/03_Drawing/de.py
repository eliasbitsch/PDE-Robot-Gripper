"""German texts for the submitted drawings (the model and its BOM keep English designations)."""
import re

DESIGNATION = {
    "Bottom cover":
        "Bodendeckel",
    "Brake adapter plate":
        "Bremsen-Adapterplatte",
    "Cable window plate with 45 deg gland boss":
        "Kabelfensterplatte mit 45°-Stutzen",
    "Drive bracket":
        "Antriebswinkel",
    "Drive hood":
        "Antriebshaube",
    "Encoder support":
        "Drehgeberhalter",
    "Gear housing":
        "Getriebegehäuse",
    "Jaw":
        "Greiferbacke",
    "Jaw holder":
        "Backenhalter",
    "Pinion shaft m = 1, z = 20, tooth ends chamfered 0.3 x 45 deg":
        "Ritzelwelle m = 1, z = 20, Zahnenden 0,3 x 45°",
    "Robot adapter ISO 9409-1-40-4-M6":
        "Roboteradapter ISO 9409-1-40-4-M6",
    "Slide":
        "Schlitten",
    "Ball carriage SLS size 12, long, preload":
        "Kugelführungswagen SLS Gr. 12, lang, vorgespannt",
    "Cable gland SKINTOP ST-M 16x1.5, clamping range 4.5 ... 10 mm":
        "Kabelverschraubung SKINTOP ST-M 16x1,5 (Klemmbereich 4,5 ... 10)",
    "Deep groove ball bearing 608-2Z":
        "Rillenkugellager 608-2Z",
    "Magnetic encoder NME2 (on the brake), for the external closed-loop controller":
        "Magnetischer Drehgeber NME2 (hinter der Bremse)",
    "Miniature ball rail size 12, L = 125, T1 = 12.5":
        "Miniatur-Kugelschiene Gr. 12, L = 125, T1 = 12,5",
    "Pad plate, rubber-metal (steel 3 + NBR 70 Sh A 3)":
        "Belagplatte Gummi-Metall (Stahl 3 + NBR 70 Shore A 3)",
    "Permanent-magnet brake 86 61103K00, 24 V, 0.4 N*m, zero backlash, hub bore 5":
        "Permanentmagnetbremse 86 61103K00, 24 V, 0,4 N·m, spielfrei",
    "Planetary gearbox GP42-S1-7-SR":
        "Planetengetriebe GP42-S1-7-SR",
    "Rack m = 1, 10 x 12, 14 teeth, cut to 44.0, tooth ends chamfered":
        "Zahnstange m = 1, 10 x 12, 14 Zähne, L = 44,0",
    "Rack m = 1, 10 x 12, 35 teeth, cut to 110.0, tooth ends chamfered":
        "Zahnstange m = 1, 10 x 12, 35 Zähne, L = 110,0",
    "Spiral miter gear m = 1.5, z = 20, left hand, bore 8 H7 + key 2, hub turned to D16, faced to mounting dist. 19":
        "Spiral-Kegelrad m = 1,5, z = 20, links, Nabe Ø16, Einbaumaß 19",
    "Spiral miter gear m = 1.5, z = 20, right hand, bore 8 H7 + keyway 2 JS9 for the gearbox shaft key, M4 set screw, hub turned to D16 x 5":
        "Spiral-Kegelrad m = 1,5, z = 20, rechts, Nabe Ø16 x 5",
    "Stepper motor ST4118S1404-B, long B shaft through brake and encoder":
        "Schrittmotor ST4118S1404-B, durchgehende B-Welle",
    "Strip brush, aluminium holder, PA 6 bristles 10 mm, cut to 42, at the holder slots of the cover":
        "Bürstenleiste, Alu-Fassung, PA-6-Borsten 10 mm, L = 42",
    "Wire thread insert HELICOIL plus M5 x 1 d, top plate for the drive bracket screws":
        "Gewindeeinsatz HELICOIL plus M5 x 1 d (Antriebswinkel)",
    "Wire thread insert HELICOIL plus M5 x 1.5 d, hood seat for the adapter screws":
        "Gewindeeinsatz HELICOIL plus M5 x 1,5 d (Adapter)",
    "Knurled thumb screw DIN 653 M5x20 with polyamide locking patch DIN 267-28 (jaw retention, by hand)":
        "Rändelschraube DIN 653 M5x20, Klemmbeschichtung DIN 267-28",
    "Parallel key DIN 6885 A 2 x 2 x 12 (bevel wheel)":
        "Passfeder DIN 6885 A 2 x 2 x 12 (Kegelrad)",
    "Retaining ring DIN 471 8 x 0.8 (fixed bearing, shaft)":
        "Sicherungsring DIN 471 8 x 0,8 (Festlager, Welle)",
    "Retaining ring DIN 472 22 x 1 (fixed bearing, bore)":
        "Sicherungsring DIN 472 22 x 1 (Festlager, Bohrung)",
    "Screw plug DIN 908 M8x1, grease port over the bevel pair":
        "Verschlussschraube DIN 908 M8x1 (Schmieröffnung)",
    "Sealing ring DIN 7603 A 8 x 12 x 1 (grease port)":
        "Dichtring DIN 7603 A 8 x 12 x 1",
    "Shim ring DIN 988 8 x 14 x 0.1 / 0.2 / 0.5 (set the bevel mesh)":
        "Passscheibe DIN 988 8 x 14 x 0,1/0,2/0,5 (Zahneingriff)",
}
SUPPLIER = {"standard part": "Normteil", "own part, milled": "Eigenteil, gefräst", "own part, turned": "Eigenteil, gedreht",
            "own part, cut": "Eigenteil, geschnitten", "own part, cut + milled": "Eigenteil, geschnitten + gefräst",
            "own part, laser cut from 3 mm sheet, countersunk": "Eigenteil, aus 3-mm-Blech gelasert, gesenkt",
            "own part, turned + hobbed": "Eigenteil, gedreht + wälzgefräst", "bought to drawing": "Kaufteil nach Zeichnung",
            "KHK SRF1-500 (one bar for both racks)": "KHK SRF1-500 (eine Stange)", "Boellhoff": "Böllhoff"}
MATERIAL = {"steel": "Stahl", "steel 8.8": "Stahl 8.8", "steel 45H": "Stahl 45H", "spring steel": "Federstahl", "aluminium / PA 6": "Aluminium / PA 6",
            "16MnCr5 case hardened": "16MnCr5 einsatzgehärtet", "S45C, teeth induction hardened": "S45C, Zähne induktionsgehärtet",
            "PA / steel": "PA / Stahl",
            "16MnCr5 case hardened 58 ... 62 HRC": "16MnCr5 einsatzgehärtet 58 ... 62 HRC",
            "S45C, teeth induction hardened 50 ... 60 HRC": "S45C, Zähne induktionsgehärtet 50 ... 60 HRC",
            "S45C, teeth induction hardened after machining >= 50 HRC": "S45C, Zähne induktionsgeh. >= 50 HRC", "copper": "Kupfer",
            "aluminium / PA 6": "Aluminium / PA 6",
            "steel, hardened 550 ... 650 HV": "Stahl, gehärtet 550 ... 650 HV", "steel 5.8": "Stahl 5.8"}


def designation(s):
    if s in DESIGNATION:
        return DESIGNATION[s]
    m = re.match(r"(ISO|DIN) (4762|10642|4029|8734|7984) (.*)", s)
    if m:
        kind = {"4762": "Zylinderschraube", "10642": "Senkschraube", "4029": "Gewindestift", "8734": "Zylinderstift",
                "7984": "Zylinderschraube niedriger Kopf"}[m.group(2)]
        return f"{kind} {m.group(1)} {m.group(2)} - {m.group(3).replace('.', ',')}"
    return s


def supplier(s):
    return SUPPLIER.get(s, s)


def material(s):
    return MATERIAL.get(s, s)
