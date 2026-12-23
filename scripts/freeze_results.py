"""Copy the small result files of all git-ignored out/ folders into results/, so the numbers stay readable without a rebuild.

uv run scripts/freeze_results.py
"""
import glob
import json
import os
import shutil

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
FILES = {
    "cad": ["Elias/02_CAD_Body/out/" + f for f in ("bom.csv", "bom.xlsx", "bom_cabinet.csv", "checks.json", "cost_estimate.csv", "design_checks.json",
                                                    "drive_margin.json", "shop_links.json")],
    "simulation": ["Elias/04_Simulation/out/" + f for f in ("e4_cycle.json", "e_stop.json", "closing_results.json", "grip_results.json", "power_fail.json",
                                                             "brake_play.json", "robustness_corners.json", "robustness_saturated.json", "width_tolerance.json",
                                                             "clearance.json", "cable.json", "stop_clearance.json")],
    "fem": ["Elias/05_FEM/out/" + f for f in ("train_results.json", "convergence_train.json", "v4_check.json", "tilt_check.json")],
}


def main():
    for d, files in FILES.items():
        os.makedirs(os.path.join(ROOT, "results", d), exist_ok=True)
        for f in files:
            shutil.copy2(os.path.join(ROOT, f), os.path.join(ROOT, "results", d))
    # the full Monte Carlo file is large: keep the summary
    r = json.load(open(os.path.join(ROOT, "Elias/04_Simulation/out/robustness.json"), encoding="utf-8"))
    s = {}
    for study in ("spec", "stress"):
        x = [v for v in r["results"] if v["study"] == study]
        s[study] = dict(n=len(x), held=sum(v["held"] for v in x), util_max=max(v["util_max"] for v in x if v["held"]), ranges=r["ranges"][study])
    json.dump(s, open(os.path.join(ROOT, "results", "simulation", "robustness_summary.json"), "w"), indent=1)
    print(sum(os.path.getsize(f) for f in glob.glob(os.path.join(ROOT, "results", "*", "*"))) // 1024, "kB in results/")


if __name__ == "__main__":
    main()
