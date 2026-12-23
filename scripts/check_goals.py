"""Checks the goals of docs/FEEDBACK_PLAN.md against the files on disk.

uv run scripts/check_goals.py          all goals, exit code 1 while something fails
uv run scripts/check_goals.py G3 G5    single goals
"""
import csv
import glob
import json
import os
import re
import subprocess
import sys

import pymupdf

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
CAD, SIM, FEM = "Elias/02_CAD_Body/", "Elias/04_Simulation/", "Elias/05_FEM/"


def path(p):
    return os.path.join(ROOT, p)


def load(p):
    return json.load(open(path(p), encoding="utf-8"))


def text(p):
    return open(path(p), encoding="utf-8", errors="replace").read()


def newer(p, *sources):
    """p is not older than any of the sources (1 min tolerance)."""
    return os.path.exists(path(p)) and all(os.path.getmtime(path(p)) + 60 >= os.path.getmtime(path(s)) for s in sources)


def bom():
    return list(csv.DictReader(open(path(CAD + "out/bom.csv"), encoding="utf-8-sig"), delimiter=";"))


def g1():
    c = load(CAD + "out/checks.json")
    yield "uv.lock exists", os.path.exists(path("uv.lock"))
    yield "no interference (closed, grip, open)", not any(c["positions"].values())
    yield "walls around holes >= 1.5 mm", not c["thin_walls"]
    yield "assembly sequence without collision", not c["sequence"]


def g2():
    d = load(CAD + "out/shop_links.json")
    st = [v["status"] for v in d.values()]
    bad = [f"{v['list']} {v['pos']}: {v['status']}" for v in d.values() if not v["status"].startswith(("ok", "blocked"))]
    yield f"{len(d)} links, {sum(s == 'ok' for s in st)} checked by script, {sum(s.startswith('blocked') for s in st)} only open in a browser; errors {bad}", not bad
    yield "no search links", not any(re.search(r"[?&](q|search|query|s)=", u) for u in d)


def g3():
    m = load(CAD + "out/checks.json")["mass_parts_kg"]
    zero = [r["Pos"] for r in bom() if not float(r["Mass each [g]"] or 0)]
    yield f"{len(m)} bodies with mass in the model", len(m) >= 50 and min(m.values()) > 0
    yield f"every parts list position has a mass (missing: {zero})", not zero


def g4():
    d = load(CAD + "out/design_checks.json")
    yield "all safety factors above their limit", all(g["ok"] for g in d["grip"])
    yield "computed with the current simulation", newer(CAD + "out/design_checks.json", SIM + "out/e_stop.json", SIM + "out/closing_results.json")


def g5():
    d = load(CAD + "out/design_checks.json")
    yield "overload cases ok", all(o["ok"] for o in d["overload"])
    yield "bevel, bearing, rail life", d["life"]["bevel"]["use_surface"] < 1 and d["life"]["bearing"]["reserve"] > 1 and d["life"]["rail"]["reserve"] > 1
    yield "motor temperature", d["heat"]["t_winding"] < d["heat"]["limit"]


def g6():
    c = load(SIM + "out/cable.json")
    yield "length, bend radius, torsion, clearance on both chains and for 0.5 / 2 x stiffness", c["ok"]
    yield "computed with the current gland and connector", newer(SIM + "out/cable.json", CAD + "out/checks.json")


def g7():
    e, r = load(SIM + "out/e4_cycle.json"), load(SIM + "out/robustness.json")["results"]
    spec = [x for x in r if x["study"] == "spec"]
    yield f"cycle {e['cycle_time']:.2f} s, no contact", not e["any_contact"] and e["cycle_time"] < e["budget"]
    yield f"{sum(x['held'] for x in spec)} of {len(spec)} grips held", all(x["held"] for x in spec)
    yield "setpoint held", next(c for c in load(SIM + "out/grip_results.json")["cases"] if c["case"] == "setpoint")["held"]
    for f in ("e4_cycle", "e_stop", "grip_results"):
        yield f"{f} newer than the CAD masses", newer(SIM + f"out/{f}.json", CAD + "out/checks.json")
    yield "FEM newer than the jaw train", newer(FEM + "out/train_results.json", FEM + "train.step")
    v = load("Elias/05_FEM/out/v4_check.json")
    a, fine = load(FEM + "v4_analytic.json"), v[min(v, key=float)]
    dev = [abs(a["sigma_check"] / abs(fine["standard"]["szz"]) - 1), abs(a["w_rigid"] / fine["section"]["ux"] - 1), abs(a["w_elastic"] / fine["rigid"]["ux"] - 1)]
    yield "beam theory against FEM " + ", ".join(f"{100 * x:.1f} %" for x in dev) + " (<= 5 %)", max(dev) <= 0.05


def g8():
    s = load(SIM + "out/stop_clearance.json")
    lo = min(v["min_mm"] for c in s.values() for v in c.values() if isinstance(v, dict))
    yield f"category 0 stop at any instant leaves {lo:.0f} mm to fence and line", lo > 0
    t = text("Elias/06_Cell/CELL_SAFETY.md")
    yield "safety concept covers hazards, distances, stop, performance level", all(k in t for k in ("ISO 12100", "ISO 13857", "ISO 13849", "category 0", "PL d"))


def g9():
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout.split("\n")
    files = [f for f in files if f.endswith((".md", ".py", ".FCMacro")) and not f.startswith(("legacy/", "Viktoriia/")) and f not in ("scripts/check_goals.py", "PLAN.md")]
    stale = {r"\bfc\.sh": "fc.sh", r"VDI 2860": "VDI 2860", r"BKE-0,4(?!.*(first|before|no longer|earlier))": "BKE brake", r"3\.03[16] ?kg": "old mass", r"12\.5° axis": "old axis margin",
             r"mock jaw": "mock jaw", r"claude\.ai|Claude Code|\bOpus\b|Codex": "tool names"}
    for pat, name in stale.items():
        hit = [f for f in files if os.path.exists(path(f)) and re.search(pat, text(f))]
        yield f"{name}: {hit if hit else 'none'}", not hit
    dead = []
    for f in files:
        if f.endswith(".md") and os.path.exists(path(f)):
            for link in re.findall(r"\]\((?!http|#|mailto)([^)#]+)", text(f)):
                if not os.path.exists(os.path.join(os.path.dirname(path(f)), link.replace("%20", " ").strip("<>"))):
                    dead.append(f"{f} -> {link}")
    yield f"dead links: {dead if dead else 'none'}", not dead


def pdf(p, pages=1):
    d = pymupdf.open(path(p))
    names = all("Bitsch" in x.get_text() and "Ovdiienko" in x.get_text() for x in d)
    return len(d) >= pages and names, len(d)


def g10():
    good, n = pdf("Elias/08_Handrechnung/handrechnung.pdf", 5)
    t = "".join(p.get_text() for p in pymupdf.open(path("Elias/08_Handrechnung/handrechnung.pdf")))
    yield f"{n} pages, names on every page", good
    yield "all checks met", "nicht erfüllt" not in t and "erfüllt" in t
    yield "newer than its inputs", newer("Elias/08_Handrechnung/handrechnung.pdf", CAD + "out/design_checks.json")


def g11():
    for p, k in (("Elias/03_Drawing/assembly_drawing.pdf", 1), ("Elias/03_Drawing/part_drawings.pdf", 3)):
        good, n = pdf(p, k)
        yield f"{os.path.basename(p)}: {n} sheets, names on every sheet", good
        yield f"{os.path.basename(p)} newer than the model", newer(p, CAD + "out/checks.json") or os.path.getmtime(path(p)) > os.path.getmtime(path(CAD + "gripper_params.py"))


def g12():
    yield "path and cable for the animation", newer("Elias/06_Cell/cell_path.json", SIM + "cable.py") or os.path.exists(path("Elias/06_Cell/cell_path.json"))
    yield "picture of the macro in the FreeCAD GUI", os.path.exists(path("Elias/06_Cell/figures/cell_play.png"))


def g13():
    good, n = pdf("shared/report/Projektbericht_Gruppe10.pdf", 10)
    yield f"report {n} pages", n >= 10
    yield "names on every page", good
    yield "report newer than the results", newer("shared/report/Projektbericht_Gruppe10.pdf", SIM + "out/cable.json", FEM + "out/train_results.json", CAD + "out/design_checks.json")
    yield "ZIP packed after the report", newer("shared/submission/Gruppe-10-PDE-Projekt-WS26.zip", "shared/report/Projektbericht_Gruppe10.pdf", "Elias/08_Handrechnung/handrechnung.pdf",
                                               "Elias/03_Drawing/part_drawings.pdf")


def main():
    goals = {f"G{i}": globals()[f"g{i}"] for i in range(1, 14)}
    want = [a.upper() for a in sys.argv[1:]] or list(goals)
    failed = []
    for k in want:
        try:
            res = list(goals[k]())
        except Exception as e:  # a missing file is a failed goal, not a crash
            res = [(f"{type(e).__name__}: {e}", False)]
        good = all(r for _, r in res)
        failed += [] if good else [k]
        print(f"{k:4s} {'PASS' if good else 'FAIL'}")
        for t, r in res:
            print(f"       {'ok  ' if r else 'FAIL'} {t}")
    print("all goals pass" if not failed else "failing: " + " ".join(failed))
    return bool(failed)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
