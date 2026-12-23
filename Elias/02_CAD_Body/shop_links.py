# /// script
# requires-python = ">=3.11"
# dependencies = ["requests"]
# ///
"""One product page per bought part of the gripper and cabinet BOM.

uv run shop_links.py        checks every link and that every bought position has one -> out/shop_links.json

Status "ok": page loads and names the article. "blocked": the shop answers scripts with 202/401/403/405 or an "access
denied" page (bot protection); the page has to be opened in a browser. Everything else counts as an error.
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
EH = "https://www.ehorst.de/"
KHK = "https://catalog.khkgears.us/item/"
SCREW = "Innensechskantschraube-DIN-912-8-8-"
CSK = "Senkschraube-ISK-ISO-10642-08-8-"

# (text in designation or supplier, url, text that must appear on the page, note); first match wins
LINKS = [
    # gripper: drive, guide, gears
    ("KHK SMSG1.5-20L", KHK + "miter-gears/ground-spiral-miter-gears-smsg/smsg1-5-20l", "SMSG1.5-20L", "KHK"),
    ("KHK SMSG1.5-20R", KHK + "miter-gears/ground-spiral-miter-gears-smsg/smsg1-5-20r", "SMSG1.5-20R", "KHK"),
    ("KHK SRF1-500", KHK + "racks/steel-racks-w-machined-ends-srf/srf1-500", "SRF1-500",
     "KHK, 500 mm bar, both racks are cut from it; tooth hardening is an extra step"),
    ("R0445 203 31", "https://eltra-trade.com/products/bosch-rexroth-r044520331", "R044520331", "Eltra Trade"),
    ("R0444 213 01", "https://www.sp-spareparts.com/en/p/r044421301-bosch-rexroth", "R044421301", "SP Spareparts"),
    ("SKINTOP", "https://buerklin.com/en/p/lapp/cable-glands/53111010/12H6804", "53111010", "Buerklin"),
    ("608-2Z", EH + "Rillenkugellager-608-2Z-abgedichtet-SKF-1063704.html", "608-2Z", "ehorst, SKF"),
    ("NME2", "https://www.nanotec.com/eu/de/produkte/8466-high-resolution-magnetic-encoder", "NME2",
     "Nanotec, sold mounted on the motor"),
    ("86 61103K00", "https://www.kendrion.com/en/productfinder/group/product/brakes/86-61103k00-0002", "61103K00",
     "Kendrion, manufacturer's product page (order by request); distributor: marex-distribution.com"),
    ("GP42-S1-7-SR", "https://www.nanotec.com/eu/de/produkte/2725-gp42-s1-7-sr", "GP42-S1-7-SR", "Nanotec, sold with a motor"),
    ("ST4118", "https://www.nanotec.com/eu/de/produkte/250-st4118-schrittmotor-nema-17", "ST4118S1404",
     "Nanotec, choose ST4118S1404-B on the page"),
    ("HELICOIL plus M5 x 1.5 d", "https://www.hoffmann-group.com/AT/de/hoa/p/082812-M5", "HELICOIL", "Hoffmann Group"),
    ("HELICOIL plus M5 x 1 d", "https://www.hoffmann-group.com/AT/de/hoa/p/082810-M5", "HELICOIL", "Hoffmann Group"),
    ("enobi EN0210", "https://www.enobi.de/buersten/gerade-streifenbuersten/en0210", "EN0210", "enobi, cut to length"),
    ("Pad plate", "https://de.rs-online.com/web/p/gummimatten/2035139", "NBR",
     "RS PRO, NBR 70 Shore A sheet 3 mm; bonded to the steel plate to drawing"),
    # standard parts, ehorst (sells ISO 4762 as DIN 912, ISO 8734 as DIN 6325, ISO 4029 as DIN 916)
    ("ISO 4762 M3x8", EH + SCREW + "M-3x8-mm-verzinkt-1052843.html", "3x8", "ehorst"),
    ("ISO 4762 M3x10", EH + SCREW + "M-3x10-mm-verzinkt-1052844.html", "3x10", "ehorst"),
    ("ISO 4762 M4x12", EH + SCREW + "M-4x12-mm-verzinkt-1052855.html", "4x12", "ehorst"),
    ("ISO 4762 M5x6", EH + SCREW + "M-5x6-mm-verzinkt-1052868.html", "5x6", "ehorst"),
    ("ISO 4762 M5x10", EH + SCREW + "M-5x10-mm-verzinkt-1052867.html", "5x10", "ehorst"),
    ("ISO 4762 M5x30", EH + SCREW + "M-5x30-mm-verzinkt-1052874.html", "5x30", "ehorst"),
    ("ISO 4762 M6x10", EH + SCREW + "M-6x10-mm-verzinkt-1052889.html", "6x10", "ehorst"),
    ("ISO 10642 M3x6", EH + CSK + "M-3x6-mm-roh-1131626.html", "3x6", "ehorst"),
    ("ISO 10642 M5x8", EH + CSK + "M-5x8-mm-verzinkt-DIN-7991-1053143.html", "5x8", "ehorst"),
    ("ISO 10642 M5x12", EH + CSK + "M-5x12-mm-verzinkt-DIN-7991-1053145.html", "5x12", "ehorst"),
    ("ISO 10642 M5x16", EH + CSK + "M-5x16-mm-verzinkt-DIN-7991-1053146.html", "5x16", "ehorst"),
    ("DIN 7984 M5x12", "https://ehorst.de/en/Hexagon-socket-screw-DIN-7984-08-8-M-5x12-mm-galvanised-1163326.html", "5x12", "ehorst"),
    ("ISO 4029 M4x4", EH + "Gewindestift-DIN-916-45H-M-4x4-mm-roh-Ringschneide-1226884.html", "4x4", "ehorst"),
    ("ISO 8734 3x14", EH + "Zylinderstifte-DIN-6325-3-0x14-mm-gehaertet-Passung-m6-1055695.html", "6325", "ehorst"),
    ("ISO 8734 4x12", EH + "Zylinderstifte-DIN-6325-4-0x12-mm-gehaertet-Passung-m6-1055702.html", "6325", "ehorst"),
    ("ISO 8734 6x14", EH + "Zylinderstifte-DIN-6325-6-0x14-mm-gehaertet-Passung-m6-1055711.html", "6325", "ehorst"),
    ("DIN 653 M5x20", EH + "en/Raendelschraube-flach-DIN-653-M5-20-Stahl-brueniert-5-8-1210868.html", "DIN 653",
     "ehorst (Ganter); locking patch DIN 267-28 is applied afterwards"),
    ("DIN 6885 A 2 x 2 x 12", EH + "en/Passfeder-DIN-6885-A-2x2x12-mm-1291937.html", "2x2x12", "ehorst"),
    ("DIN 471 8 x 0.8", EH + "Sicherungsring-DIN-471-A-8x0-8-Federstahl-1075088.html", "DIN 471", "ehorst"),
    ("DIN 472 22 x 1", EH + "Sicherungsring-DIN-472-I-22x1-0-Federstahl-1075184.html", "DIN 472", "ehorst"),
    ("DIN 908 M8x1", EH + "en/Verschlussschraube-Stahl-DIN-908-ST-M8X1-A-1224717.html", "DIN 908", "ehorst"),
    ("DIN 7603 A 8 x 12 x 1", EH + "Kupferdichtring-08x12x1-0-DIN-7603-A-1123857.html", "DIN 7603", "ehorst"),
    ("DIN 988 8 x 14", EH + "Passscheibe-DIN-988-blank-PS-8x14x0-5-mm-1075364.html", "8x14", "ehorst, 0.5 mm; 0.1 and 0.2 there as well"),
    # cabinet
    ("CL4-E-1-12", "https://nanotec.com/us/en/products/2695-cl4-e-1-12", "CL4-E-1-12", "Nanotec"),
    ("SDR-120-24", "https://www.digikey.de/en/products/detail/mean-well-usa-inc/SDR-120-24/7706556", "SDR-120-24", "DigiKey"),
    ("UF20.241", "https://www.digikey.ie/en/products/detail/puls-lp/UF20-241/6591523", "UF20.241", "DigiKey"),
    ("S201-C6", "https://www.zaehlerschrank24.de/abb-leitungsschutzschalter-s201-c6-1polig-6ka.html", "S201-C6", "zaehlerschrank24"),
    ("3046032", "https://www.buerklin.com/en/PHOENIX-CO-3046032/p/60P5686", "3046032", "Buerklin, fuse 5 x 20 T 4 A separate"),
    ("0028136", "https://www.buerklin.com/en/p/lapp/control-cables/0028136/33P5081", "0028136", "Buerklin, by the metre"),
    ("LiYCY 4 x 0.25", "https://www.buerklin.com/en/p/-/control-cables/liycy-04x0-25-grau/94F3234", "04X0,25", "Buerklin, by the metre"),
    ("3209510", "https://buerklin.com/en/p/phoenix-contact/series-terminals/3209510/09H8800", "3209510", "Buerklin"),
]


def find(designation, supplier):
    for key, url, text, note in LINKS:
        if key in designation or key in supplier:
            return url, text, note
    return None, "", ""


def is_own(supplier):
    return supplier.startswith("own part")


def positions():
    """(list, position, designation, supplier) of both BOMs."""
    for name, sup in (("bom", 3), ("bom_cabinet", 3)):
        rows = list(csv.reader(open(os.path.join(OUT, f"{name}.csv"), encoding="utf-8"), delimiter=";"))[1:]
        for r in rows:
            yield name, r[0], r[2], r[sup]


def main():
    import requests
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/140.0 Safari/537.36"
    res, bad = {}, 0
    for lst, pos, des, sup in positions():
        if is_own(sup):
            continue
        url, text, note = find(des, sup)
        if not url:
            status = "MISSING"
        elif url in res:
            continue
        else:
            try:
                r = s.get(url, timeout=40)
                norm = lambda v: re.sub(r"\s", "", v).lower()
                if r.status_code in (202, 401, 403, 405) or any(k in r.text.lower() for k in ("human verification", "<title>access denied")):
                    status = "blocked"
                elif r.status_code == 200 and norm(text) in norm(r.text):
                    status = "ok"
                else:
                    status = f"ERROR {r.status_code}, article text {'found' if norm(text) in norm(r.text) else 'not found'}"
            except requests.RequestException as e:
                status = f"ERROR {type(e).__name__}"
        bad += status not in ("ok", "blocked")
        res[url or f"{lst} {pos}"] = dict(list=lst, pos=pos, designation=des, status=status)
        print(f"{lst:11s} {pos:>3s} {status:10s} {des[:60]}")
    json.dump(res, open(os.path.join(OUT, "shop_links.json"), "w", encoding="utf-8"), indent=1)
    n = [v["status"] for v in res.values()]
    print(f"{n.count('ok')} ok, {n.count('blocked')} blocked for scripts, {bad} bad")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
