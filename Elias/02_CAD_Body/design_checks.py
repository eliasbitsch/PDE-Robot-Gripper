"""Acceptance limits, rare overloads, service life and motor heating of the gripper in one place.

uv run python design_checks.py  ->  tables, out/design_checks.json (read by the hand calculation, the report and
                                    scripts/check_goals.py)

Safety against slipping, one table for all documents:
  nominal operation  S >= 2.0   lecture notes RWE (Berger): 2 ... 3 against dropping (ROE_3 sheet 87), exercises use S = 2
  tolerance corner   S >= 1.5   grip force -5 %, part mass +3 % at the same time (own requirement)
  emergency stop     S >= 1.0   rare event inside the closed fence: the part must not drop, no reserve required
Rare overloads: static capacity only. Bearing s0 >= 1 and rail S0 >= 1 mean no permanent dent above 0.0001 x ball
diameter (ISO 76, ISO 14728-2); operation keeps s0 >= 2 and S0 >= 5 (Rexroth R999001206 p. 9).
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drive_margin as DM  # noqa: E402
import grip_check as GC  # noqa: E402
import gripper_params as P  # noqa: E402

SIM = os.path.join(HERE, "..", "04_Simulation", "out")
S_NOMINAL, S_CORNER, S_ESTOP = 2.0, 1.5, 1.0
C0_608, C_608 = 1370.0, 3450.0              # N, SKF 608-2Z
CARRIAGE_C, CARRIAGE_MT, CARRIAGE_ML = 3240.0, 19300.0, 16800.0   # N, N*mm, dynamic for 100 km (R999001206 p. 19)
F_SHORT_STROKE = 0.5                        # stroke 8 mm < carriage: reduced load rating [assumed]
GP42_RADIAL, GP42_AXIAL, GP42_T_RATED, GP42_T_MAX = 305.0, 890.0, 7.3, 14.6   # N, N, N*m (Nanotec product page GP42-S1-7-SR)
A_ESTOP = 17.1                              # m/s2, ABB axis 1 stop at the full reach of 1.4 m


def load(name):
    return json.load(open(os.path.join(SIM, name), encoding="utf-8"))


def safety(force, a_vert, mass=P.B_MASSE):
    return P.N_BACKEN * P.MU_OILY * force / (mass * (P.G + a_vert))


def grip():
    w, h, dz = GC.pad(P.PAD_Z, P.PAD_W, P.PART_OFFSET[2])
    hull, m, f = GC.limit_hull(w, h), P.B_MASSE, P.F_GRIP_SET
    twist = lambda ay: f / GC.normal_force(hull, [m / 2 * ay, m / 2 * P.G, m / 2 * ay * dz], P.MU_OILY)
    est = max(v["N"] for k, v in load("e_stop.json")["scenarios"]["data sheet"].items() if k != "_rows")
    return [
        ("lift, 4.96 m/s2 upwards", safety(f, P.A_PATH_REAL), S_NOMINAL, "nominal"),
        ("transfer, 4.96 m/s2 along the pad, with twist", twist(P.A_PATH_REAL), S_NOMINAL, "nominal"),
        ("lift, force -5 %, mass +3 %", safety(0.95 * f, P.A_PATH_REAL, 1.03 * m), S_CORNER, "tolerance corner"),
        ("e-stop, worst instant of the cycle (e_stop.py)", f / est, S_ESTOP, "emergency stop"),
        ("e-stop 17.1 m/s2 along the pad, with twist", twist(A_ESTOP), S_ESTOP, "emergency stop"),
        ("e-stop 17.1 m/s2 straight down (bound, axis 1 cannot do it)", safety(f, A_ESTOP), S_ESTOP, "emergency stop"),
    ]


def shaft_loads(t_bevel, f_single=0.0):
    """Bearing A (lower) and B (upper) radial loads, axial load [N] for the bevel torque [N*m] and a rack force acting
    on one side only [N]. Racks pushing equally cancel at the pinion. Components are added, not combined by direction."""
    d, dl, be, al = P.BEVEL_M * P.BEVEL_Z, math.radians(45), math.radians(35), math.radians(20)
    dm = d - P.BEVEL_B * math.sin(dl)
    za, zb = P.BEARING_LOWER_Z + P.BEARING[2] / 2, P.BEARING_UPPER_Z + P.BEARING[2] / 2
    zk, zp = P.DRIVE_Z - dm / 2, P.PINION_Z0 + P.PINION_B / 2
    ft = 2000 * t_bevel / dm
    k, worst = ft / math.cos(be), None
    fp = f_single / math.cos(al)                                      # tooth force incl. separating part
    for sg in (1, -1):
        fa = abs(k * (math.tan(al) * math.sin(dl) + sg * math.sin(be) * math.cos(dl)))
        fr = abs(k * (math.tan(al) * math.cos(dl) - sg * math.sin(be) * math.sin(dl)))
        rad = math.hypot(ft, fr)
        f_b = (rad * (zk - za) + fa * dm / 2 + fp * (za - zp)) / (zb - za)
        f_a = (rad * (zk - zb) + fa * dm / 2 + fp * (zb - zp)) / (zb - za)
        p0 = max(f_b, 0.6 * f_b + 0.5 * fa, f_a)
        if worst is None or p0 > worst["p0"]:
            worst = dict(ft=ft, fa=fa, fr=fr, radial_gear=rad, f_a=f_a, f_b=f_b, p0=p0)
    return worst


def rail(force, a_vert=0.0, dynamic=False):
    dz = abs(P.PINION_Z0 + P.PINION_B / 2 - 0.5 * (P.PAD_Z[0] + P.PAD_Z[1]))
    fz = P.B_MASSE * (P.G + a_vert) / 2
    c, mt, ml = ((CARRIAGE_C, CARRIAGE_MT, CARRIAGE_ML) if dynamic else
                 (P.CARRIAGE_C0, P.CARRIAGE_MT0 * 1000, P.CARRIAGE_ML0 * 1000))
    comb = fz + c * fz * abs(P.RAIL_Y) / mt + c * force * (dz + P.PINION_D / 2) / ml
    return c / comb, comb


def overload():
    f_imp = DM.impact_peak()
    rows = []
    for name, f_jaw, single, s0_min, rail_min, rare in (
            ("setpoint", P.F_GRIP_SET, False, 2.0, 5.0, False),
            ("full current", P.F_JAW_MAX, False, 2.0, 5.0, False),
            ("part blocked, built closing profile, one jaw takes all", 2 * P.F_GRIP_SET, True, 1.0, 1.0, True),
            (f"direct close, wrong profile ({f_imp:.0f} N impact)", f_imp, False, 1.0, 1.0, True),
            ("LC5 power off, both jaws pushed until the brake slips", P.T_PINION_BRAKE / (P.PINION_D / 1000), False, 1.0, 1.0, True),
            ("LC5 power off, one jaw pushed until the brake slips", P.T_PINION_BRAKE / (P.PINION_D / 2000), True, 1.0, 1.0, True)):
        t = (f_jaw if single else 2 * f_jaw) * P.PINION_D / 2000
        t_bev = t if "brake" in name else t / (P.ETA_BEVEL * P.ETA_RP)
        b = shaft_loads(t_bev, f_jaw if single else 0.0)
        s_rail, _ = rail(f_jaw)
        rows.append(dict(case=name, f_jaw=f_jaw, t_bevel=t_bev, p0=b["p0"], s0=C0_608 / b["p0"], s0_min=s0_min,
                         radial_gearbox=b["radial_gear"], use_radial=b["radial_gear"] / GP42_RADIAL, axial_gearbox=b["fa"],
                         use_torque=t_bev / (GP42_T_MAX if rare else GP42_T_RATED), s0_rail=s_rail, s0_rail_min=rail_min, rare=rare,
                         ok=bool(C0_608 / b["p0"] >= s0_min and s_rail >= rail_min
                                 and t_bev <= (GP42_T_MAX if rare else GP42_T_RATED) and b["radial_gear"] <= GP42_RADIAL)))
    return rows


def life():
    n = DM.LIFE_GRIPS
    t = DM.torque_on_bevel(P.F_GRIP_SET)
    stroke = P.D_OPEN - P.D_GRIP
    b = shaft_loads(t)
    pd = max(b["f_b"], 0.56 * b["f_b"] + 1.8 * b["fa"])
    revs = n * 2 * stroke / (math.pi * P.PINION_D)
    l10 = (C_608 / pd) ** 3 * 1e6
    cf, comb = rail(P.F_GRIP_SET, P.A_PATH_REAL, dynamic=True)
    km = n * 2 * stroke * 1e-6
    l_rail = (F_SHORT_STROKE * cf) ** 3 * 100
    return dict(grips=n, bevel=dict(torque_KA=P.K_A_DRIVE * t, use_surface=P.K_A_DRIVE * t / P.BEVEL_T_ALLOW,
                                    use_bending=P.K_A_DRIVE * t / P.BEVEL_T_BEND, z_nt=1.0, y_nt=1.0),
                bearing=dict(p=pd, l10_rev=l10, need_rev=revs, reserve=l10 / revs),
                rail=dict(f_comb=comb, l10_km=l_rail, need_km=km, reserve=l_rail / km, stroke_mm=stroke))


def heat():
    """Motor winding while holding, setpoint current all the time (worst case, no current reduction while open)."""
    t_m = 2 * P.F_GRIP_SET * P.PINION_D / 2000 / (P.GEAR_I * P.GEAR_ETA * P.ETA_BEVEL * P.ETA_RP)
    i = 1.4 * t_m / P.MOTOR_T_HOLD
    dt_rated, t_amb, r_hot, h = 80.0, 40.0, 2.0 * 1.3, 8.0        # K at rated current [assumed, usual rating basis], deg C, ohm, W/m2K
    p_m = 2 * i ** 2 * r_hot
    p = p_m + P.BRAKE_P + 0.3                                     # brake energised to stay open, encoder
    lx, ly, lz = P.HOUSING_X / 1000, 2 * P.HOOD_Y / 1000, (P.HOOD_TOP - P.PLATE_T) / 1000
    area = lx * ly + 2 * (lx + ly) * lz + 2 * (lx + 0.0985) * 0.03     # hood and housing sides
    dt_hood, dt_w = p / (h * area), dt_rated * (i / 1.4) ** 2
    return dict(t_motor=t_m, current=i, p_motor=p_m, p_total=p, area=area, dt_hood=dt_hood, dt_winding=dt_w,
                t_winding=t_amb + dt_hood + dt_w, limit=130.0, t_hood=t_amb + dt_hood)


def main():
    g = [dict(case=c, S=s, S_min=m, kind=k, ok=bool(s >= m)) for c, s, m, k in grip()]
    res = dict(limits=dict(nominal=S_NOMINAL, corner=S_CORNER, estop=S_ESTOP), grip=g, overload=overload(), life=life(), heat=heat())
    print("safety against slipping at the setpoint")
    for r in g:
        print(f"  {r['case']:62s} S {r['S']:.2f} (>= {r['S_min']:.1f}) {'ok' if r['ok'] else 'FAIL'}")
    print("loads on bearing, gearbox shaft and rail")
    for r in res["overload"]:
        print(f"  {r['case']:58s} {r['f_jaw']:4.0f} N  bearing s0 {r['s0']:.2f} (>= {r['s0_min']:.0f})  gearbox radial "
              f"{r['radial_gearbox']:3.0f} N = {100 * r['use_radial']:3.0f} %, torque {100 * r['use_torque']:2.0f} %  "
              f"rail S0 {r['s0_rail']:.1f} (>= {r['s0_rail_min']:.0f})  {'ok' if r['ok'] else 'EXCEEDED'}")
    lf, ht = res["life"], res["heat"]
    print(f"life, {lf['grips']:.1e} grips: bevel flank {100 * lf['bevel']['use_surface']:.0f} %, bearing reserve x{lf['bearing']['reserve']:.0f}, "
          f"rail {lf['rail']['l10_km']:.0f} km of {lf['rail']['need_km']:.0f} km needed (x{lf['rail']['reserve']:.1f})")
    print(f"heat: {ht['current']:.2f} A, motor {ht['p_motor']:.1f} W, all {ht['p_total']:.1f} W, hood {ht['t_hood']:.0f} C, "
          f"winding {ht['t_winding']:.0f} C (<= {ht['limit']:.0f})")
    json.dump(res, open(os.path.join(HERE, "out", "design_checks.json"), "w", encoding="utf-8"), indent=1)
    return res


if __name__ == "__main__":
    main()
