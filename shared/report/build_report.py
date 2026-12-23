"""Project report (German, submission document) as PDF: LaTeX with every number read from the result files.

uv run shared/report/build_report.py  ->  shared/report/Projektbericht_Gruppe10.pdf

The text is in report.tex, numbers are written as <<name>> and filled in from V below. A name without a value or a
missing result file stops the build. Needs pdflatex (MiKTeX or TeX Live).
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "out")
sys.path.insert(0, os.path.join(ROOT, "Elias", "02_CAD_Body"))
import gripper_params as P  # noqa: E402


def load(*p):
    return json.load(open(os.path.join(ROOT, *p), encoding="utf-8"))


def n(x, d=1):
    """Number with decimal comma, thin space from 10 000 on."""
    s = f"{x:,.{d}f}" if abs(x) >= 1e4 else f"{x:.{d}f}"
    return s.replace(",", r"\,").replace(".", "{,}")


SIM, FEM, CAD = ("Elias", "04_Simulation", "out"), ("Elias", "05_FEM", "out"), ("Elias", "02_CAD_Body", "out")


def rows(items):
    return "\n".join(" & ".join(r) + r" \\" for r in items)


def tex(s):
    for a, b in (("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"), ("°", r"$^\circ$"), ("µ", r"$\mu$"), ("Ø", r"\O{}"), ("±", r"$\pm$"),
                 ("×", r"$\times$"), ("≥", r"$\ge$"), ("·", r"$\cdot$")):
        s = s.replace(a, b)
    return s


def values():
    sel, wr = load("Elias", "01_Robot", "robot_selection.json"), load("Elias", "01_Robot", "wrist_torque.json")
    ck, dc = load(*CAD, "checks.json"), load(*CAD, "design_checks.json")
    e4, es, cl = load(*SIM, "e4_cycle.json"), load(*SIM, "e_stop.json"), load(*SIM, "closing_results.json")
    gr, pf, br = load(*SIM, "grip_results.json"), load(*SIM, "power_fail.json"), load(*SIM, "brake_play.json")
    rob, cor = load(*SIM, "robustness.json"), load(*SIM, "robustness_corners.json")
    cab, stop = load(*SIM, "cable.json"), load(*SIM, "stop_clearance.json")
    tr, conv, tilt = load(*FEM, "train_results.json"), load(*FEM, "convergence_train.json"), load(*FEM, "tilt_check.json")
    v4, v4ref = load(*FEM, "v4_check.json"), load("Elias", "05_FEM", "v4_analytic.json")
    cost = load(*CAD, "cost_estimate.json")
    chk = {c["check"].split(",")[0].split(" [")[0]: c for c in sel["checks"]}
    pl, low = sel["placement"]["current"], sel["placement"]["best"]
    spec = [r for r in rob["results"] if r["study"] == "spec"]
    cr = cor["results"] if isinstance(cor, dict) else cor
    case = {c["case"]: c for c in gr["cases"]}
    built = [c for c in cl["cases"] if c["profile"] == "tolerant" and c["f_peak"] and abs(c["t_grip"] - 0.373) < 0.02]
    direct = max((c for c in cl["cases"] if c["profile"] == "direct"), key=lambda c: c["f_peak"])
    chains = ("chain_1", "chain_2")
    lc = {c["case"][:3]: c for c in tr["cases"]}
    keys = sorted(conv, key=lambda k: -float(k))
    step = lambda q: abs(conv[keys[-1]][q] / conv[keys[-2]][q] - 1) * 100
    fine = v4[min(v4, key=float)]
    v4rows = [("Biegespannung im Steg, $z=-53{,}5$", "MPa", v4ref["sigma_check"], abs(fine["standard"]["szz"])),
              ("Durchbiegung, Balken (Schnitt eingespannt)", r"\textmu m", v4ref["w_rigid"], fine["section"]["ux"]),
              ("Durchbiegung, Balken + Einspannung nach Weber", r"\textmu m", v4ref["w_elastic"], fine["rigid"]["ux"])]
    kind = {"nominal": "Betrieb", "tolerance corner": "Toleranzecke", "emergency stop": "Not-Halt"}
    name = {"lift, 4.96 m/s2 upwards": r"Anheben, \SI{4.96}{m/s^2} nach oben",
            "transfer, 4.96 m/s2 along the pad, with twist": r"Transfer, \SI{4.96}{m/s^2} längs des Belags, mit Verdrehung",
            "lift, force -5 %, mass +3 %": r"Anheben, Kraft $-5\,\%$, Masse $+3\,\%$",
            "e-stop, worst instant of the cycle (e_stop.py)": "Not-Halt im ungünstigsten Zeitpunkt des Zyklus",
            "e-stop 17.1 m/s2 along the pad, with twist": r"Not-Halt \SI{17.1}{m/s^2} längs des Belags, mit Verdrehung",
            "e-stop 17.1 m/s2 straight down (bound, axis 1 cannot do it)": r"Not-Halt \SI{17.1}{m/s^2} senkrecht (Schranke)"}
    over = {"setpoint": "Sollkraft", "full current": "voller Motorstrom", "part blocked": "Teil blockiert, eine Backe trägt alles",
            "direct close": "Schließen mit falschem Profil (Stoß)", "LC5 power off, both": "stromlos, beide Backen bis zum Rutschen der Bremse",
            "LC5 power off, one": "stromlos, eine Backe bis zum Rutschen der Bremse"}
    oname = lambda c: next(v for k, v in over.items() if c.startswith(k))
    segname = {"close on the belt": "Greifen am Band", "lift": "Anheben", "transfer (loaded)": "Transfer über die Zwischenposition (beladen)",
               "lower onto the carrier": "Absenken auf den Werkstückträger", "open": "Öffnen", "lift (empty)": "Anheben (leer)",
               "transfer back (empty)": "Rückfahrt (leer)", "lower around the next part": "Absenken über das nächste Teil"}
    price = lambda r: r["qty"] * (r["each_eur"] if r["each_eur"] is not None else r["material_eur"] + r["hours"] * cost["rate_eur_h"] + r["extra_eur"])
    own = sum(price(r) for r in cost["rows"] if r["group"] == "own part")
    cabinet = sum(price(r) for r in cost["rows"] if r["group"] == "cabinet")
    total = sum(price(r) for r in cost["rows"])
    worst = lambda q, f=min: f(cab[c][q] for c in chains)
    sts = [v for c in chains for v in cab[c]["stiffness"].values()]
    dist = lambda o: min(cab[c]["dist"][o] for c in chains)
    sys.path.insert(0, os.path.join(ROOT, "Elias", "03_Drawing"))
    import de
    parts = [r for r in csv.DictReader(open(os.path.join(ROOT, *CAD, "bom.csv"), encoding="utf-8-sig"), delimiter=";")]
    return dict(
        masse_b=n(P.B_MASSE, 3), mu=n(P.MU_OILY), F_hand=n(P.F_GRIP_OILY), F_soll=n(P.F_GRIP_SET), F_verf=n(P.F_JAW_AVAIL), F_max=n(P.F_JAW_MAX),
        a_hand=n(P.A_BAHN, 2), a_real=n(P.A_PATH_REAL, 2), S=n(P.S_SICHERHEIT), i=n(P.GEAR_I, 2), d_ritzel=n(P.PINION_D, 0),
        brems=n(P.BRAKE_T * P.GEAR_I / (P.PINION_D / 2000) / 2, 0), hub=n(P.D_OPEN, 0), m_greifer=n(ck["mass_kg"], 2),
        cog=" / ".join(n(v, 1) for v in ck["cog_from_flange_mm"]), nutzlast=n(sel["payload"]["mass"], 2), Zcog=n(1000 * sel["payload"]["Z"], 0),
        n_pos=len(parts),
        robots=rows([(tex(c["name"]), str(c["reach"]), n(c["payload"]), str(c["a1"]), n(c["v_tcp"], 2)) for c in sel["candidates"]]),
        checks_robot=rows([(de_, n(chk[k]["value"] * f, d), n(chk[k]["limit"] * f, d), n(100 * chk[k]["use"], 0) + r"\,\%") for k, de_, f, d in (
            ("payload mass", "Nutzlast [kg]", 1, 2), ("load diagram", "", 1, 1), ("inertia about axis 5 Ja5", r"Trägheit um Achse 5 [\si{kg.m^2}]", 1, 3),
            ("inertia about axis 6 Ja6", r"Trägheit um Achse 6 [\si{kg.m^2}]", 1, 3), ("wrist torque axis 4/5", "Handgelenkmoment Achse 4/5, Schranke [N\\,m]", 1, 1),
            ("wrist torque axis 6", "Handgelenkmoment Achse 6 [N\\,m]", 1, 2)) if de_]),
        diag_use=n(100 * sel["checks"][0]["use"], 0), t5=n(max(wr[c]["t5_max"] for c in chains)), t5p=n(100 * max(wr[c]["t5_max"] for c in chains) / 13, 0),
        pl_x=n(abs(pl["x"]), 0), pl_h=n(pl["h"], 0), pl_m=n(pl["margin"]), pl_s=n(100 * pl["stretch"], 0), low_h=n(low["h"], 0), low_m=n(low["margin"]),
        low_s=n(100 * low["stretch"], 0), reach=n(sel["req_reach_mm"], 0),
        grip_rows=rows([(name[g["case"]], kind[g["kind"]], n(g["S"], 2), n(g["S_min"])) for g in dc["grip"]]),
        over_rows=rows([(oname(o["case"]), n(o["f_jaw"], 1), n(o["s0"], 1) + r" ($\ge$ " + n(o["s0_min"], 0) + ")", n(100 * o["use_radial"], 0) + r"\,\%",
                         n(o["s0_rail"], 1) + r" ($\ge$ " + n(o["s0_rail_min"], 0) + ")") for o in dc["overload"]]),
        grips=n(dc["life"]["grips"] / 1e6, 1), bevel_use=n(100 * dc["life"]["bevel"]["use_surface"], 0), rail_need=n(dc["life"]["rail"]["need_km"], 0),
        rail_l10=n(dc["life"]["rail"]["l10_km"], 0), t_wick=n(dc["heat"]["t_winding"], 0), t_haube=n(dc["heat"]["t_hood"], 0),
        v4_rows=rows([(a, u, n(x, 2), n(y, 2), ("+" if x > y else "$-$") + n(abs(x / y - 1) * 100) + r"\,\%") for a, u, x, y in v4rows]),
        v4_max=n(max(abs(x / y - 1) * 100 for _, _, x, y in v4rows)), v4_el=n(fine["rigid"]["elements"] / 1000, 0),
        fem_rows=rows([(k.replace("LC", "LF"), t, n((c["F"][0] ** 2 + c["F"][1] ** 2 + c["F"][2] ** 2) ** 0.5), n(1000 * c["u_pad"]), n(c["tilt_deg"], 3),
                        *[n(c["parts"][p]["vm_peak"]) + " / " + n(c["parts"][p]["safety"], 0) for p in ("slide", "holder", "jaw")])
                       for k, t in (("LC1", "Sollkraft"), ("LC2", "voller Strom"), ("LC3", "Transport"), ("LC4", "Not-Halt"), ("LC5", "Grenze Bremse")) for c in [lc[k]]]),
        fem_S=n(min(p["safety"] for c in tr["cases"] for p in c["parts"].values()), 1), fem_el=n(tr["elements"] / 1000, 0),
        conv_e=n(step("energy"), 2), conv_t=n(step("tilt_deg"), 2), conv_u=n(step("u_pad"), 2), conv_el=n(conv[keys[-1]]["elements"] / 1000, 0),
        tilt_soll=n(tilt["cases"]["LC1 setpoint grip"]["total"], 3), tilt_stop=n(tilt["cases"]["LC4 emergency stop"]["total"], 3),
        seg_rows=rows([(segname[s["segment"]], n(s["duration"], 2)) for s in e4["chain_2"]["segments"]]), zyklus=n(e4["cycle_time"], 2),
        dist_rows=rows([(t, *[n(min(r["min_mm"] for r in e4[c]["collision_log"] if r["obstacle"] == o and (o not in ("belt",) or r["segment"].startswith("transfer"))), 0)
                              if any(r["obstacle"] == o for r in e4[c]["collision_log"]) else "-" for c in ("chain_2", "chain_1")])
                        for o, t in (("fence_left", "Schutzzaun links"), ("fence_right", "Schutzzaun rechts"), ("plant", "Produktionsanlage"),
                                     ("belt", "Pufferband (während des Transfers)"), ("pedestal", "Sockel"))]),
        achs=n(min(v for c in chains for v in e4[c]["axis_margin_min"])), tempo=n(100 * max(v for c in chains for v in e4[c]["axis_speed_use_max"]), 0),
        S_eff=n(case["setpoint"]["safety_eff"], 2),
        mc_n=n(len(spec), 0), mc_h=n(sum(r["held"] for r in spec), 0), mc_S=n(1 / max(r["util_max"] for r in spec), 2),
        ck_n=len(cr), ck_h=sum(r["held"] for r in cr), t_greif=n(1000 * max(c["t_grip"] for c in built), 0), f_peak=n(max(c["f_peak"] for c in built if c["f_peak"] < 60)),
        f_dir=n(direct["f_peak"], 0), es_a=n(max(v["a_abs"] for k, v in es["scenarios"]["data sheet"].items() if k != "_rows")),
        es_N=n(max(v["N"] for k, v in es["scenarios"]["data sheet"].items() if k != "_rows")),
        stop_min=n(min(stop[c][o]["min_mm"] for c in chains for o in ("fence_left", "fence_right")), 0), stop_deg=n(max(stop[c]["a1_stop_max_deg"] for c in chains), 0),
        stop_plant=n(min(stop[c]["plant"]["min_mm"] for c in chains), 0), top=n(max(stop[c]["top_mm"] for c in chains), 0),
        kab_l=n(1000 * cab["chain_1"]["length"], 0), kab_max=n(1000 * worst("chord_max", max), 0), kab_res=n(1000 * worst("reserve"), 0),
        kab_r=n(1000 * worst("r_min"), 0), kab_rs=n(1000 * min(v["r_min"] for v in sts), 0), kab_rz=n(1000 * cab["chain_1"]["r_allowed"], 1),
        kab_tor=n(worst("torsion", max), 0), kab_robot=n(1000 * min(dist(o) for o in cab["chain_1"]["dist"] if o.startswith("link")), 0),
        kab_zaun=n(1000 * min(dist("fence_left"), dist("fence_right")), 0), kab_min=n(1000 * min(min(v["dist"].values()) for v in [*(cab[c] for c in chains), *sts]), 0),
        eigen=n(own, 0), schrank=n(cabinet, 0), kosten=n(total, 0),
        bom_rows=rows([(r["Pos"], r["Qty"], tex(de.DESIGNATION.get(r["Designation"], r["Designation"])), tex(de.MATERIAL.get(r["Material"], r["Material"])), r["Mass each [g]"].replace(".", "{,}")) for r in parts]),
    )


def main():
    v = values()
    t = open(os.path.join(HERE, "report.tex"), encoding="utf-8").read()
    missing = sorted(set(re.findall(r"<<(\w+)>>", t)) - set(v))
    if missing:
        sys.exit("no value for: " + ", ".join(missing))
    unused = sorted(set(v) - set(re.findall(r"<<(\w+)>>", t)))
    if unused:
        print("not used in the text:", ", ".join(unused))
    t = re.sub(r"<<(\w+)>>", lambda m: str(v[m.group(1)]), t)
    for f in re.findall(r"\\bild(?:\[[^]]*\])?\{([^}]+)\}", t):
        if not os.path.exists(os.path.join(ROOT, f)):
            sys.exit("missing figure " + f)
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "report.tex"), "w", encoding="utf-8").write(t.replace("@ROOT@", ROOT.replace("\\", "/")))
    for _ in range(3):
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "report.tex"], cwd=OUT, capture_output=True, text=True, errors="replace")
        if r.returncode:
            sys.exit(r.stdout[-3000:])
    log = open(os.path.join(OUT, "report.log"), encoding="utf-8", errors="replace").read()
    print("undefined references:", len(re.findall(r"undefined", log)), " overfull boxes:", len(re.findall(r"Overfull \\hbox \((?:[2-9]\d|\d{3,})", log)))
    shutil.copy(os.path.join(OUT, "report.pdf"), os.path.join(HERE, "Projektbericht_Gruppe10.pdf"))
    print("Projektbericht_Gruppe10.pdf")


if __name__ == "__main__":
    main()
