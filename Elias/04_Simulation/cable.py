"""Supply cable between gripper and robot: does it stay clear, unstretched and above its bend radius in every pose?

python cable.py  ->  out/cable.json, out/cable_shapes.npz, figures/cable.png, ../06_Cell/cell_path.json (path and cable
for the FreeCAD animation)

The robot cable (OELFLEX ROBOT 900 DP, OD 9.1 mm, parts/cabinet.py) leaves the gripper through the gland and ends at
the customer connector R2 on the upper arm (link 4); from there on it runs inside the arm. Its free length is fixed.
For every 20 ms of the E4 cycle, on both chains, the static shape of an elastic rod of that length is computed: clamped
at both ends in the direction of gland and connector, bending stiffness against its weight and the acceleration of
the wrist. Checked are
  tension     longest distance between the two ends against the free length (a slack cable cannot be torn off)
  bending     smallest radius against 15 x OD, the maker's value for moving use
  torsion     turn of axis 6 per metre of free cable against 180 deg/m
  collision   distance of the cable to robot, gripper, part, fence, belt, chains, carriers, line
Contact of the cable with itself or with the arm is not modelled: the shape has to stay clear on its own.
"""
import json
import os
import sys
from multiprocessing import Pool

import mujoco
import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clearance as C  # noqa: E402
import e4_cycle as E  # noqa: E402
import sim as S  # noqa: E402

GP, CP, MM = S.GP, S.CP, S.MM
OD = GP.CABLE_D * MM
R_MIN, TORSION_MAX = 15 * OD, 180.0          # m, deg/m (Lapp data sheet, moving use)
MASS = 0.114                                 # kg/m (data sheet)
EI = 0.03                                    # N*m2 [assumed], varied by a factor of 2 in both directions
CLEAR_MIN = 0.020                            # m, wanted distance to everything
LENGTH = GP.CABLE_FREE_L * MM                # free length gland - R2
N = 30                                       # rod segments
STEP = 2                                     # every 2nd sample of the timeline
R2 = np.array(GP.CABLE_R2) * MM              # R2 in the robot's home frame, exit direction there
R2_DIR = np.array(GP.CABLE_R2_DIR, float)
GLAND_DIR = np.array(GP.GLAND_DIR, float)    # gripper frame


def model():
    """Cell model plus one thin capsule per cable segment, moved by hand (mocap)."""
    m0, _ = S.load()
    xml = open(os.path.join(S.B.OUT, "cell.xml"), encoding="utf-8").read()
    h = LENGTH / N
    caps = "\n".join(f'<body name="cable_{i}" mocap="true"><geom name="cable_{i}" type="capsule" size="{OD / 2} {h / 2}" '
                     f'contype="0" conaffinity="0" rgba="0.76 0.25 0.05 1"/></body>' for i in range(N))
    i = xml.rindex("</worldbody>")
    m = mujoco.MjModel.from_xml_string(xml[:i] + caps + xml[i:])
    return m, mujoco.MjData(m)


def ends(m, d):
    """Gland exit and R2 in the world: point and unit direction away from the fitting."""
    gb, l4 = d.body("gripper_frame"), d.body("link4")
    rg, r4 = gb.xmat.reshape(3, 3), l4.xmat.reshape(3, 3)
    a = gb.xpos + rg @ (np.array(GP.GLAND_OUT) * MM)
    centre4 = np.array(CP.joint_chain()[3][1], float) * MM
    return a, rg @ (GLAND_DIR / np.linalg.norm(GLAND_DIR)), l4.xpos + r4 @ (R2 - centre4), r4 @ (R2_DIR / np.linalg.norm(R2_DIR))


def shape(a, da, b, db, acc, x0, ei=EI):
    """Rod nodes (N+1, 3): the first and last segment are clamped, the rest finds the smallest energy."""
    h = LENGTH / N
    fixed0, fixed1 = np.array([a, a + h * da]), np.array([b + h * db, b])
    load = np.array([0.0, 0.0, -GP.G]) - acc                              # weight and inertia per kg
    w = np.linalg.norm(load)
    u = -load / w                                                         # energy m w (u . p): written as a square
    ref, z0 = 0.5 * (a + b), 5.0
    kb, ks, kg = np.sqrt(ei / h), np.sqrt(2.0e4 * h), np.sqrt(MASS * h * w / z0)

    def res(x):
        p = np.vstack([fixed0, x.reshape(-1, 3), fixed1])
        t = np.diff(p, axis=0) / h
        return np.concatenate([(kb * np.diff(t, axis=0)).ravel(), ks * (np.linalg.norm(t, axis=1) - 1.0),
                               kg * ((p[2:N - 1] - ref) @ u + z0)])

    def jac(x):
        p = np.vstack([fixed0, x.reshape(-1, 3), fixed1])
        t = np.diff(p, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        j = np.zeros(((N - 1) * 3 + N + N - 3, 3 * (N + 1)))
        for c in range(3):
            k = np.arange(N - 1)
            for o, f in ((0, 1.0), (1, -2.0), (2, 1.0)):
                j[3 * k + c, 3 * (k + o) + c] = f * kb / h
            k = np.arange(N)
            j[3 * (N - 1) + k, 3 * (k + 1) + c] = ks * t[:, c] / h
            j[3 * (N - 1) + k, 3 * k + c] = -ks * t[:, c] / h
            k = np.arange(N - 3)
            j[3 * (N - 1) + N + k, 3 * (k + 2) + c] = kg * u[c]
        return j[:, 6:-6]                                       # the four clamped nodes do not move
    r = least_squares(res, x0.ravel(), jac=jac, method="lm", ftol=1e-10, xtol=1e-9, gtol=1e-10, max_nfev=2000)
    return np.vstack([fixed0, r.x.reshape(-1, 3), fixed1])


def first_guess(a, da, b, db):
    """Hermite curve, long enough to unfold in the right direction."""
    s = np.linspace(0, 1, N + 1)[:, None]
    k = 2.2 * LENGTH
    p = (2 * s ** 3 - 3 * s ** 2 + 1) * a + (s ** 3 - 2 * s ** 2 + s) * k * da + (-2 * s ** 3 + 3 * s ** 2) * b - (s ** 3 - s ** 2) * k * db
    return p[2:N - 1]


def bend_radius(p):
    """Smallest radius, over three neighbouring segments (the single corner of a polyline is noisy)."""
    t = np.diff(p, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    ang = np.arccos(np.clip((t[:-3] * t[3:]).sum(axis=1), -1, 1))
    return float(3 * LENGTH / N / max(ang.max(), 1e-6))


def put(m, d, p):
    for i in range(N):
        bid = m.body(f"cable_{i}").mocapid[0]
        z = p[i + 1] - p[i]
        z = z / np.linalg.norm(z)
        q = np.zeros(4)
        mujoco.mju_quatZ2Vec(q, z)
        d.mocap_pos[bid], d.mocap_quat[bid] = 0.5 * (p[i] + p[i + 1]), q
    mujoco.mj_kinematics(m, d)


def groups(m):
    """Geoms the cable is measured against, by name; the end links are only counted beyond the first 60 mm."""
    g = {o: [m.geom(o).id] for o in C.OBSTACLES if mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, o) >= 0}
    for b in ("link2", "link3", "link4", "link5", "link6"):
        g[b] = [k for k in range(m.ngeom) if m.geom_bodyid[k] == m.body(b).id and m.geom_type[k] == mujoco.mjtGeom.mjGEOM_MESH]
    keep = {m.body(b).id for b in ("gripper_frame", "slide_L", "slide_R")}
    g["gripper"] = [k for k in range(m.ngeom) if m.geom_bodyid[k] in keep and m.geom_type[k] == mujoco.mjtGeom.mjGEOM_MESH
                    and "Gland" not in (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_MESH, m.geom_dataid[k]) or "")]
    return {k: v for k, v in g.items() if v}


def run_chain(m, d, side, ei=EI, distances=True):
    t, q, jaw, seg, table, _ = E.timeline(m, d, side)
    idx = np.arange(0, len(t), STEP)
    pts = []
    for i in range(len(t)):                                     # wrist acceleration from the replayed path
        S.set_robot(m, d, q[i], jaw=jaw[i] * MM)
        pts.append(ends(m, d)[0])
    v = np.gradient(np.array(pts), t, axis=0)
    acc = np.gradient(v, t, axis=0)
    grp = groups(m)
    skip = int(np.ceil(0.06 / (LENGTH / N)))
    rows, shapes, p, ft = [], [], None, np.zeros(6)
    for i in idx:
        S.set_robot(m, d, q[i], jaw=jaw[i] * MM)
        a, da, b, db = ends(m, d)
        # warm start: the last shape carried along with the forearm
        r4, x4 = d.body("link4").xmat.reshape(3, 3).copy(), d.body("link4").xpos.copy()
        x0 = first_guess(a, da, b, db) if p is None else ((p @ r4.T) + x4)[2:N - 1]
        w = shape(a, da, b, db, np.clip(acc[i], -25, 25), x0, ei)
        p = (w - x4) @ r4                                       # in the forearm frame
        row = dict(t=float(t[i]), chord=float(np.linalg.norm(b - a)), r_min=bend_radius(w),
                   stretch=float(np.linalg.norm(np.diff(w, axis=0), axis=1).sum() / LENGTH - 1), a6=float(np.degrees(q[i][5])))
        if distances:
            put(m, d, w)
            row["dist"] = {}
            for name, geoms in grp.items():
                ks = range(skip, N) if name in ("gripper", "link6") else range(0, N - skip) if name == "link4" else range(N)
                row["dist"][name] = min(mujoco.mj_geomDistance(m, d, m.geom(f"cable_{k}").id, g, C.D_MAX, ft) for k in ks for g in geoms)
        rows.append(row)
        shapes.append(w)
    return rows, np.array(shapes), dict(t=t[idx], seg=seg[idx], q=q[idx], jaw=jaw[idx], t_end=float(t[-1] + E.DT), names=[s["segment"] for s in table])


def summary(rows):
    chord = max(r["chord"] for r in rows)
    a6 = np.array([r["a6"] for r in rows])
    out = dict(chord_max=chord, chord_min=min(r["chord"] for r in rows), length=LENGTH, reserve=LENGTH - chord,
               r_min=min(r["r_min"] for r in rows), r_allowed=R_MIN, stretch_max=max(abs(r["stretch"]) for r in rows),
               torsion=float((a6.max() - a6.min()) / LENGTH), torsion_allowed=TORSION_MAX)
    if "dist" in rows[0]:
        names = rows[0]["dist"].keys()
        out["dist"] = {n: min(r["dist"][n] for r in rows) for n in names}
        out["closest"] = min(out["dist"], key=out["dist"].get)
    return out


def job(a):
    return run_chain(*model(), a[0], EI * a[1])


def main(workers=6):
    res, shp, play = {}, {}, {}
    jobs = [(c[0], f) for c in E.CHAINS for f in (1.0, 0.5, 2.0)]
    with Pool(min(workers, len(jobs))) as pool:
        runs = dict(zip(jobs, pool.map(job, jobs, chunksize=1)))
    for side, chain, _, _ in E.CHAINS:
        rows, shapes, info = runs[side, 1.0]
        s = summary(rows)
        s["stiffness"] = {f"EI x {f}": summary(runs[side, f][0]) for f in (0.5, 2.0)}
        res[chain] = dict(s, rows=rows)
        shp[chain] = shapes
        play[chain] = playback(shapes, info)
        shp[f"{chain}_t"], shp[f"{chain}_seg"] = info["t"], info["seg"]
        print(f"{chain}: ends {1000 * s['chord_min']:.0f} ... {1000 * s['chord_max']:.0f} mm apart, free length {1000 * LENGTH:.0f} mm "
              f"(reserve {1000 * s['reserve']:.0f}), smallest radius {1000 * s['r_min']:.0f} mm (>= {1000 * R_MIN:.0f}), "
              f"torsion {s['torsion']:.0f} deg/m, closest {s['closest']} {1000 * s['dist'][s['closest']]:.0f} mm")
        for k, v in s["stiffness"].items():
            print(f"   {k}: radius {1000 * v['r_min']:.0f} mm, closest {v['closest']} {1000 * v['dist'][v['closest']]:.0f} mm")
        print("   " + ", ".join(f"{k} {1000 * v:.0f}" for k, v in s["dist"].items()))
    checks = [(r, *(r["stiffness"].values())) for r in res.values()]
    res["ok"] = bool(all(v["reserve"] > 0.05 and v["r_min"] >= R_MIN and v["torsion"] <= TORSION_MAX
                         and v["dist"][v["closest"]] >= CLEAR_MIN and v["stretch_max"] < 0.01 for c in checks for v in c))
    print("ok" if res["ok"] else "NOT ok")
    json.dump(res, open(os.path.join(S.B.OUT, "cable.json"), "w"), indent=1)
    np.savez_compressed(os.path.join(S.B.OUT, "cable_shapes.npz"), **shp)
    json.dump(dict(cable_od=GP.CABLE_D, chains=play), open(os.path.join(HERE, "..", "06_Cell", "cell_path.json"), "w"), separators=(",", ":"))
    plot(res)
    plot(res, de=True)
    return res


def playback(shapes, info, every=2):
    """Joint angles [deg], jaw opening [mm] and cable nodes [mm] every 40 ms, cell frame."""
    k = np.arange(0, len(shapes), every)
    return dict(duration=info["t_end"], names=info["names"], t=[round(float(v), 3) for v in info["t"][k]], seg=[int(v) for v in info["seg"][k]],
                q=np.round(np.degrees(info["q"][k]), 3).tolist(), jaw=np.round(info["jaw"][k], 2).tolist(),
                cable=np.round(1000 * shapes[k][:, ::2], 1).tolist())


def plot(res, de=False):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
    for (chain, col) in (("chain_2", "#C2410C"), ("chain_1", "#1F6F8B")):
        r = res[chain]["rows"]
        t = [x["t"] for x in r]
        ax[0].plot(t, [1000 * x["chord"] for x in r], color=col, label=chain.replace("chain_", "Kette " if de else "chain "))
        ax[1].plot(t, [1000 * x["r_min"] for x in r], color=col)
        ax[2].plot(t, [1000 * min(x["dist"].values()) for x in r], color=col)
    for a, lim, lab, yl in ((ax[0], 1000 * LENGTH, *(("freie Länge", "Abstand Verschraubung - R2 [mm]") if de else ("free length", "distance gland - R2 [mm]"))),
                            (ax[1], 1000 * R_MIN, *(("15 x Außendurchmesser", "kleinster Biegeradius [mm]") if de else ("15 x OD", "smallest bend radius [mm]"))),
                            (ax[2], 1000 * CLEAR_MIN, *(("gefordert", "kleinster Abstand der Leitung [mm]") if de else ("wanted", "smallest distance of the cable [mm]")))):
        a.axhline(lim, color="k", lw=1, ls="--", label=lab)
        a.set_xlabel("Zeit im Zyklus [s]" if de else "t in the cycle [s]")
        a.set_ylabel(yl)
        a.set_ylim(0, None)
        a.grid(alpha=0.3)
        a.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "figures", "cable_de.png" if de else "cable.png"), dpi=130)


if __name__ == "__main__":
    main()
