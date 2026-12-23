"""Does the robot hit the fence when it is stopped (category 0) at any instant of the cycle?

python stop_clearance.py  ->  out/stop_clearance.json

After a category 0 stop the axes brake on their own and the arm leaves its path. For every 20 ms of the E4 cycle, on
both chains, the stop is replayed with the deceleration of the ABB product specification (3HAC070393 rev. M, p. 91,
see e_stop.py) and the smallest distance of robot and gripper to fence and production line is measured, plus the
height of the highest moving point (needed for the reach-over distance, 06_Cell/CELL_SAFETY.md).
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clearance as C  # noqa: E402
import e4_cycle as E  # noqa: E402
import e_stop as ES  # noqa: E402
import sim as S  # noqa: E402

STEP = 2          # every 2nd sample of the timeline (20 ms)
N_STOP = 8        # poses along one stop


def job(a):
    side, part, parts = a
    m, d = S.load()
    t, q, jaw, seg, table, _ = E.timeline(m, d, side)
    qd = np.gradient(q, t, axis=0)
    rows = []
    for i in range(0, len(t), STEP)[part::parts]:
        _, qs = ES.stop_samples(q[i], qd[i], ES.ALPHA)
        if len(qs) < 3:
            continue
        qs = qs[np.unique(np.linspace(0, len(qs) - 1, N_STOP).astype(int))]
        dist, top = measure(m, d, qs, jaw[i])
        rows.append((float(t[i]), table[seg[i]]["segment"], dist, [float(v) for v in np.degrees(qs[-1] - qs[0])], top))
    return rows


def measure(m, d, qs, jaw):
    import mujoco
    geoms = C.robot_geoms(m)
    ft, out = np.zeros(6), {}
    top = -9.9
    for q in qs:
        S.set_robot(m, d, q, jaw=jaw * S.MM)
        mujoco.mj_kinematics(m, d)
        for o in ("fence_left", "fence_right", "plant"):
            g = m.geom(o).id
            v = min(mujoco.mj_geomDistance(m, d, k, g, C.D_MAX, ft) for k in geoms)
            out[o] = min(out.get(o, 9.9), float(v))
        for k in geoms:
            mesh = m.geom_dataid[k]
            v = m.mesh_vert[m.mesh_vertadr[mesh]:m.mesh_vertadr[mesh] + m.mesh_vertnum[mesh]]
            top = max(top, float((v @ d.geom_xmat[k].reshape(3, 3)[2]).max() + d.geom_xpos[k][2]))
    return out, top


def main(workers=4):
    res = {}
    for side, chain, _, _ in E.CHAINS:
        with Pool(workers) as p:
            rows = sorted((r for part in p.map(job, [(side, k, workers) for k in range(workers)]) for r in part), key=lambda r: r[0])
        res[chain] = {}
        for o in rows[0][2]:
            w = min(rows, key=lambda r: r[2][o])
            res[chain][o] = dict(min_mm=1000 * w[2][o], t=w[0], segment=w[1], a1_stop_deg=w[3][0])
            print(f"{chain} {o}: {1000 * w[2][o]:.0f} mm (stop at t {w[0]:.2f} s, {w[1]}, axis 1 runs on {w[3][0]:.0f} deg)")
        res[chain]["top_mm"] = 1000 * max(r[4] for r in rows)
        print(f"{chain} highest moving point: {res[chain]['top_mm']:.0f} mm")
        res[chain]["a1_stop_max_deg"] = max(abs(r[3][0]) for r in rows)
    json.dump(res, open(os.path.join(S.B.OUT, "stop_clearance.json"), "w"), indent=1)
    return res


if __name__ == "__main__":
    main()
