import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium", css_file="../../shared/marimo_paper.css", app_title="Handrechnung Greifer Bauteil B")


@app.cell
def _():
    import math
    import os
    import sys
    import json

    import marimo as mo

    sys.path.insert(0, str(mo.notebook_dir() / ".." / "02_CAD_Body"))
    import gripper_params as P

    LIT = {v["id"]: v for v in json.load(open(mo.notebook_dir() / ".." / "02_CAD_Body" / "literature_values.json", encoding="utf-8"))}

    def n(x, d=2):
        """number with decimal comma"""
        return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")

    def ok(cond):
        return "erfüllt ✓" if cond else "**nicht erfüllt ✗**"
    return LIT, P, math, mo, n, ok


@app.cell
def _(mo):
    mo.md(r"""
    # Handrechnung Robotergreifer Bauteil B (Gruppe 10, PDE WS26)

    Statische und Ermüdungsnachweise der Antriebskette, Werte aus `gripper_params.py` / `cad/params.py` (eine Quelle
    für CAD, Simulation und Rechnung). Literaturwerte mit Tabellenangabe; die verwendeten Werte sind in
    `Elias/02_CAD_Body/vendor/marked/roloff_matek_marked.pdf` markiert (`mark_literature.py`).
    Ausführliche Herleitungen und Varianten: Auslegung V2 (`Viktoriia/02_Sizing/v2_sizing.py`).

    Einheiten: N, mm, N·mm, MPa, sofern nicht angegeben.
    """)
    return


@app.cell
def _(P, mo, n):
    mo.md(rf"""
    ## 0 Eingangsgrößen

    | Größe | Zeichen | Wert | Quelle |
    |---|---|---|---|
    | Masse Bauteil B (PA 6) | $m$ | {n(P.B_MASSE, 3)} kg | CAD-Volumen × Dichte |
    | Erdbeschleunigung | $g$ | {n(P.G)} m/s² | |
    | Bahnbeschleunigung Handrechnung | $a$ | {n(P.A_BAHN)} m/s² | Taktzeitbudget |
    | Bahnbeschleunigung Roboterprogramm | $a_\mathrm{{real}}$ | {n(P.A_PATH_REAL)} m/s² | WorldAccLim (E4) |
    | Reibzahl NBR / PA 6 geölt | $\mu$ | {n(P.MU_OILY)} | zwischen Stahl/Polyamid geschmiert 0,15 und Stahl/Reibbelag geschmiert 0,3 (RWE ROE_2 Blatt 51, Berger/Schunk) |
    | Sicherheit gegen Rutschen | $S$ | {n(P.S_SICHERHEIT, 1)} | VDI 2860 |
    | Reibflächen | $n$ | {P.N_BACKEN} | Parallelgreifer |
    | Ritzel | $m_n,\ z,\ d$ | {n(P.MODUL, 1)} mm, {P.Z_RITZEL}, {n(P.PINION_D, 1)} mm | |
    | Getriebe GP42-S1-7-SR | $i,\ \eta_G$ | {n(P.GEAR_I)}, {n(P.GEAR_ETA)} | Nanotec |
    | Wirkungsgrade Kegelrad, Zahnstange | $\eta_K,\ \eta_Z$ | {n(P.ETA_BEVEL)}, {n(P.ETA_RP)} | V2 § 10 |
    | Haltemoment Motor ST4118S1404-B | $M_H$ | {n(P.MOTOR_T_HOLD)} N·m | Nanotec |
    | Bremsmoment BRAKE-BKE-0,4-5,0 | $M_B$ | {n(P.BRAKE_T)} N·m | Nanotec |
    """)
    return


@app.cell
def _(P, mo, n):
    F_G = P.S_SICHERHEIT * P.B_MASSE * (P.G + P.A_BAHN) / (P.N_BACKEN * P.MU_OILY)
    F_soll = P.S_SICHERHEIT * P.B_MASSE * (P.G + P.A_PATH_REAL) / (P.N_BACKEN * P.MU_OILY)
    F_max = P.F_JAW_MAX
    mo.md(rf"""
    ## 1 Erforderliche Greifkraft je Backe (Kraftschluss)

    $$F_G = \frac{{S\,m\,(g+a)}}{{n\,\mu}}
    = \frac{{{n(P.S_SICHERHEIT,1)} \cdot {n(P.B_MASSE,3)}\,\mathrm{{kg}} \cdot ({n(P.G)} + {n(P.A_BAHN)})\,\mathrm{{m/s^2}}}}{{{P.N_BACKEN} \cdot {n(P.MU_OILY)}}}
    = \mathbf{{{n(F_G,1)}\ N}}$$

    Sollwert mit der programmierten Bahnbeschleunigung $a_\mathrm{{real}}$ = {n(P.A_PATH_REAL)} m/s²:

    $$F_\mathrm{{soll}} = \frac{{{n(P.S_SICHERHEIT,1)} \cdot {n(P.B_MASSE,3)} \cdot ({n(P.G)} + {n(P.A_PATH_REAL)})}}{{{P.N_BACKEN} \cdot {n(P.MU_OILY)}}}
    = \mathbf{{{n(F_soll,1)}\ N}}$$

    Festigkeitsfall (Motor voller Strom, $\eta_G$ = {n(P.GEAR_ETA)}): $F_\max$ = **{n(F_max,1)} N** je Backe.
    """)
    return F_G, F_max, F_soll


@app.cell
def _(F_soll, P, mo, n, ok):
    T_R = 2 * F_soll * P.PINION_D / 2                      # N mm, both racks on the pinion
    eta = P.GEAR_ETA * P.ETA_BEVEL * P.ETA_RP
    T_M = T_R / (P.GEAR_I * eta) / 1000                    # N m at the motor
    S_M = P.MOTOR_T_HOLD / T_M
    T_BR = P.BRAKE_T * P.GEAR_I * 1000                     # N mm at the pinion, gearbox losses neglected (conservative)
    S_B = T_BR / T_R
    mo.md(rf"""
    ## 2 Antrieb: Moment am Ritzel, Motor, Bremse

    Beide Zahnstangen greifen am Ritzel an:

    $$T_R = 2\,F_\mathrm{{soll}}\,\frac{{d}}{{2}} = 2 \cdot {n(F_soll,1)} \cdot \frac{{{n(P.PINION_D,1)}}}{{2}} = {n(T_R,0)}\ \mathrm{{N\,mm}}$$

    Erforderliches Motormoment, $\eta_\mathrm{{ges}} = \eta_G\,\eta_K\,\eta_Z$ = {n(eta,3)}:

    $$T_{{M,\mathrm{{erf}}}} = \frac{{T_R}}{{i\,\eta_\mathrm{{ges}}}} = \frac{{{n(T_R,0)}}}{{{n(P.GEAR_I)} \cdot {n(eta,3)}}} = {n(T_M*1000,0)}\ \mathrm{{N\,mm}} = {n(T_M,3)}\ \mathrm{{N\,m}}$$

    $$S_M = \frac{{M_H}}{{T_{{M,\mathrm{{erf}}}}}} = \frac{{{n(P.MOTOR_T_HOLD)}}}{{{n(T_M,3)}}} = \mathbf{{{n(S_M)}}}\quad (\ge 1{{,}}2:\ {ok(S_M >= 1.2)})$$

    Bremse auf der Motorwelle, wirkt über das Getriebe (Getriebeverluste vernachlässigt, sicher):

    $$S_B = \frac{{M_B\,i}}{{T_R}} = \frac{{{n(P.BRAKE_T)} \cdot 10^3 \cdot {n(P.GEAR_I)}}}{{{n(T_R,0)}}} = \mathbf{{{n(S_B)}}}\quad (\ge 2:\ {ok(S_B >= 2)})$$
    """)
    return (T_R,)


@app.cell
def _(LIT, mo):
    mo.md(rf"""
    ## 3 Zahnstange / Ritzel: Zahnfuß und Flanke (DIN 3990, vereinfacht nach Roloff/Matek Kap. 21)

    Werkstoffe und Festigkeiten (untere Werte ML, sicher erreichbar):

    | Bauteil | Werkstoff | $\sigma_{{F\lim}}$ | $\sigma_{{H\lim}}$ | Quelle |
    |---|---|---|---|---|
    | Ritzelwelle | 16MnCr5 einsatzgehärtet 58 ... 62 HRC | 310 MPa | 1300 MPa | {LIT['sigma_16MnCr5']['table']}, S. {LIT['sigma_16MnCr5']['page']} |
    | Zahnstangen | C45 Zähne induktionsgehärtet ≥ 50 HRC | 230 MPa | 980 MPa | {LIT['sigma_C45_ind']['table']}, S. {LIT['sigma_C45_ind']['page']} |

    Faktoren: $K_A$ = 1,25; $K_V$ = 1,0 ($v$ < 0,1 m/s); $K_{{F\beta}} = K_{{H\beta}}$ = 1,5; $Y_{{ST}}$ = 2,0;
    $S_{{F\min}}$ = 1,5; $S_{{H\min}}$ = 1,0; $Z_E$ = 189,8 √MPa (Stahl/Stahl); $Z_H$ = 2,495 (α = 20°, x = 0);
    $Y_{{Fa}}Y_{{Sa}}$ Ritzel z = 20: 2,80 · 1,55, Zahnstange: 2,06 · 2,03 (DIN 3990-3, x = 0).
    Lastspiele > 10⁷ (gleiche Zähne bei jedem Griff) → Dauerfestigkeit, $Z_{{NT}} = Y_{{NT}}$ = 1.
    """)
    return


@app.cell
def _(F_max, F_soll, P, math, mo, n, ok):
    _al = math.radians(20.0)
    _r = P.MODUL * P.Z_RITZEL / 2
    _ra, _rb = _r + P.MODUL, _r * math.cos(_al)
    eps = (math.sqrt(_ra**2 - _rb**2) - _r * math.sin(_al) + P.MODUL / math.sin(_al)) / (math.pi * P.MODUL * math.cos(_al))
    Y_eps = 0.25 + 0.75 / eps
    Z_eps = math.sqrt((4 - eps) / 3)
    b = min(P.PINION_B, P.RACK_W)
    KA, KV, KFb, KHb, YST, SFmin = 1.25, 1.0, 1.5, 1.5, 2.0, 1.5
    YFS = {"Ritzel": 2.80 * 1.55, "Zahnstange": 2.06 * 2.03}
    SFLIM = {"Ritzel": 310.0, "Zahnstange": 230.0}
    _rows = ""
    for _lbl, _F in (("Sollwert", F_soll), ("voller Strom", F_max)):
        _s0 = _F / (b * P.MODUL) * Y_eps * KA * KV * KFb
        for _k in ("Ritzel", "Zahnstange"):
            _sF = _s0 * YFS[_k]
            _SF = SFLIM[_k] * YST / _sF
            _rows += f"| {_lbl} | {n(_F,1)} | Zahnfuß {_k} | {n(_sF,1)} | {n(_SF,2)} | ≥ 1,5: {ok(_SF >= SFmin)} |\n"
        _sH = 189.8 * 2.495 * Z_eps * math.sqrt(_F / (b * P.PINION_D)) * math.sqrt(KA * KV * KHb)
        _SH = 980.0 / _sH
        _rows += f"| {_lbl} | {n(_F,1)} | Flanke (Zahnstange) | {n(_sH,0)} | {n(_SH,2)} | ≥ 1,0: {ok(_SH >= 1.0)} |\n"
    mo.md(rf"""
    Profilüberdeckung Ritzel/Zahnstange:
    $\varepsilon_\alpha = \dfrac{{\sqrt{{r_a^2 - r_b^2}} - r\sin\alpha + m/\sin\alpha}}{{\pi\,m\cos\alpha}}$ = {n(eps,3)}
    → $Y_\varepsilon = 0{{,}}25 + 0{{,}}75/\varepsilon_\alpha$ = {n(Y_eps,3)}, $Z_\varepsilon = \sqrt{{(4-\varepsilon_\alpha)/3}}$ = {n(Z_eps,3)};
    tragende Breite $b$ = {n(b,0)} mm; $F_t$ = Greifkraft je Backe.

    $$\sigma_F = \frac{{F_t}}{{b\,m}}\,Y_{{Fa}}Y_{{Sa}}\,Y_\varepsilon\,K_A K_V K_{{F\beta}},\qquad
      S_F = \frac{{\sigma_{{F\lim}}\,Y_{{ST}}}}{{\sigma_F}}$$
    $$\sigma_H = Z_E Z_H Z_\varepsilon \sqrt{{\frac{{F_t}}{{b\,d}}}}\sqrt{{K_A K_V K_{{H\beta}}}}\ \ (u \to \infty),\qquad
      S_H = \frac{{\sigma_{{H\lim}}}}{{\sigma_H}}$$

    | Lastfall | $F_t$ [N] | Nachweis | Spannung [MPa] | Sicherheit | |
    |---|---|---|---|---|---|
    {_rows}
    """)
    return


@app.cell
def _(P, T_R, mo, n, ok):
    T_K = T_R / (P.ETA_RP * P.ETA_BEVEL) / 1000            # N m, driving side of the bevel pair (as V2)
    u = P.K_A_DRIVE * T_K / P.BEVEL_T_ALLOW
    u_F = P.K_A_DRIVE * T_K / P.BEVEL_T_BEND
    mo.md(rf"""
    ## 4 Kegelradstufe KHK SMSG1.5-20 R/L (Katalognachweis)

    $$T_K = \frac{{T_R}}{{\eta_Z\,\eta_K}} = \frac{{{n(T_R,0)}}}{{{n(P.ETA_RP)} \cdot {n(P.ETA_BEVEL)}}} = {n(T_K*1000,0)}\ \mathrm{{N\,mm}} = {n(T_K,3)}\ \mathrm{{N\,m}}$$

    Zulässige Momente laut KHK-Katalog (600 min⁻¹): Flanke {n(P.BEVEL_T_ALLOW)} N·m, Zahnfuß {n(P.BEVEL_T_BEND)} N·m;
    Anwendungsfaktor $K_A$ = {n(P.K_A_DRIVE)}.

    $$\frac{{K_A\,T_K}}{{T_\mathrm{{zul,H}}}} = \frac{{{n(P.K_A_DRIVE)} \cdot {n(T_K,3)}}}{{{n(P.BEVEL_T_ALLOW)}}} = \mathbf{{{n(u*100,0)}\ \%}}\ (\le 100\ \%:\ {ok(u <= 1)}),\qquad
      \frac{{K_A\,T_K}}{{T_\mathrm{{zul,F}}}} = {n(u_F*100,0)}\ \%$$

    Härte: S45C, Zähne induktionsgehärtet 45 ... 55 HRC (KHK); entspricht C45 induktionsgehärtet
    (Roloff/Matek TB 20-1 Nr. 19: 50 ... 56 HRC).
    """)
    return (T_K,)


@app.cell
def _(F_max, F_soll, P, math, mo, n, ok):
    _d_k = P.BEVEL_M * P.BEVEL_Z
    _delta, _beta, _alpha = math.radians(45), math.radians(35), math.radians(20)
    _d_m = _d_k - P.BEVEL_B * math.sin(_delta)
    _z_A = P.BEARING_LOWER_Z + P.BEARING[2] / 2
    _z_B = P.BEARING_UPPER_Z + P.BEARING[2] / 2
    _z_K = P.DRIVE_Z - _d_m / 2
    _C0 = 1370.0

    def _lager(F):
        _T = 2 * F * P.PINION_D / 2 / (P.ETA_RP * P.ETA_BEVEL)   # driving side, as V2
        _Ft = 2 * _T / _d_m
        _k = _Ft / math.cos(_beta)
        _worst = None
        for _sg in (1, -1):
            _Fa = abs(_k * (math.tan(_alpha) * math.sin(_delta) + _sg * math.sin(_beta) * math.cos(_delta)))
            _Fr = abs(_k * (math.tan(_alpha) * math.cos(_delta) - _sg * math.sin(_beta) * math.sin(_delta)))
            _Frad = math.hypot(_Ft, _Fr)
            _FB = (_Frad * (_z_K - _z_A) + _Fa * _d_m / 2) / (_z_B - _z_A)
            _P0 = max(_FB, 0.6 * _FB + 0.5 * _Fa)
            if _worst is None or _P0 > _worst[-1]:
                _worst = (_Ft, _Fa, _Fr, _FB, _P0)
        return _worst
    _rows = ""
    for _lbl, _F in (("Sollwert", F_soll), ("voller Strom", F_max)):
        _Ft, _Fa, _Fr, _FB, _P0 = _lager(_F)
        _rows += f"| {_lbl} | {n(_Ft,0)} | {n(_Fa,0)} | {n(_Fr,0)} | {n(_FB,0)} | {n(_P0,0)} | **{n(_C0/_P0,1)}** | ≥ 2: {ok(_C0/_P0 >= 2)} |\n"
    mo.md(rf"""
    ## 5 Lager 608-2Z der Ritzelwelle (statisch, DIN ISO 76)

    Die Zahnstangenkräfte am Ritzel heben sich auf (gegenüberliegende Zahnstangen); die Lager tragen die
    Kegelradkräfte. Mittlerer Durchmesser $_d_m = d - b\sin\_delta$ = {n(_d_k,1)} − {n(P.BEVEL_B,1)}·sin 45° = {n(_d_m,2)} mm;
    Spiralwinkel $\beta_m$ = 35°, $\alpha_n$ = 20°, $\_delta$ = 45° (KHK):

    $$F_t = \frac{{2\,T_K}}{{_d_m}},\quad
      F_a = \frac{{F_t}}{{\cos\beta_m}}(\tan\alpha_n\sin\_delta \pm \sin\beta_m\cos\_delta),\quad
      F_r = \frac{{F_t}}{{\cos\beta_m}}(\tan\alpha_n\cos\_delta \mp \sin\beta_m\sin\_delta)$$

    Ungünstigere Drehrichtung gerechnet. Lagerabstände aus dem CAD: $_z_A$ = {n(_z_A,1)}, $_z_B$ = {n(_z_B,1)},
    Kraftangriff $_z_K$ = {n(_z_K,1)} mm (über Lager B auskragend):

    $$F_B = \frac{{\sqrt{{F_t^2+F_r^2}}\,(_z_K - _z_A) + F_a\,_d_m/2}}{{_z_B - _z_A}},\qquad
      P_0 = \max(F_B;\ 0{{,}}6\,F_B + 0{{,}}5\,F_a),\qquad s_0 = \frac{{C_0}}{{P_0}},\ C_0 = 1370\ \mathrm{{N}}$$

    | Lastfall | $F_t$ | $F_a$ | $F_r$ | $F_B$ | $P_0$ [N] | $s_0$ | |
    |---|---|---|---|---|---|---|---|
    {_rows}
    Dynamisch nicht maßgebend: Schwenkwinkel ≈ 46° je Griff.
    """)
    return


@app.cell
def _(F_soll, P, mo, n, ok):
    _z_pad = 0.5 * (P.PAD_Z[0] + P.PAD_Z[1])
    _z_mesh = P.PINION_Z0 + P.PINION_B / 2
    _dz = abs(_z_mesh - _z_pad)
    _dy = P.PINION_D / 2
    _y_rail = abs(P.RAIL_Y)
    _C0, _MT0, _ML0 = P.CARRIAGE_C0, P.CARRIAGE_MT0 * 1000, P.CARRIAGE_ML0 * 1000
    _Fz = P.B_MASSE * (P.G + P.A_BAHN) / 2
    _My, _Mz, _Mx = F_soll * _dz, F_soll * _dy, _Fz * _y_rail
    _Fc = _Fz + _C0 * _Mx / _MT0 + _C0 * _My / _ML0 + _C0 * _Mz / _ML0
    _S0 = _C0 / _Fc
    mo.md(rf"""
    ## 6 Kugelschienenführung Rexroth Gr. 12, Wagen SLS (statisch)

    Hebelarme aus dem CAD: Belagmitte → Zahneingriff $\Delta z$ = {n(_dz,1)} mm, Teilkreisradius $\Delta y$ = {n(_dy,1)} mm,
    Schienenabstand $y_S$ = {n(_y_rail,1)} mm. Katalog R999001206: $C_0$ = {n(_C0,0)} N, $M_{{t0}}$ = {n(_MT0/1000,1)} N·m,
    $M_{{L0}}$ = {n(_ML0/1000,1)} N·m.

    $$M_y = F_\mathrm{{soll}}\,\Delta z = {n(_My/1000,2)}\ \mathrm{{N\,m}},\quad M_z = F_\mathrm{{soll}}\,\Delta y = {n(_Mz/1000,2)}\ \mathrm{{N\,m}},\quad
      M_x = \frac{{m(g+a)}}{{2}}\,y_S = {n(_Mx/1000,2)}\ \mathrm{{N\,m}}$$

    $$F_\mathrm{{comb}} = F_z + C_0\frac{{M_x}}{{M_{{t0}}}} + C_0\frac{{M_y}}{{M_{{L0}}}} + C_0\frac{{M_z}}{{M_{{L0}}}} = {n(_Fc,0)}\ \mathrm{{N}},\qquad
      S_0 = \frac{{C_0}}{{F_\mathrm{{comb}}}} = \mathbf{{{n(_S0,1)}}}$$

    Anforderung (Rexroth, hängende Anordnung mit Auffangsicherung durch den Deckel): $S_0 \ge 5$: {ok(_S0 >= 5)}.
    Not-Halt-Fall mit Querverzögerung: V2 § 6.
    """)
    return


@app.cell
def _(F_soll, P, mo, n, ok):
    _A_M5, _tau = 14.2, 0.5 * 0.8 * 500                      # mm2 stress area M5; shear strength 5.8 approx 0.5 Rm
    mo.md(rf"""
    ## 7 Backenwechsel: Zylinderstifte und Rändelschraube

    Die Greifkraft wird von den zwei Zylinderstiften ISO 8734 4 m6 auf Abscheren übertragen:

    $$\_tau = \frac{{F_\max}}{{2\,A}} = \frac{{{n(P.F_JAW_MAX,1)}}}{{2 \cdot \pi \cdot 4^2/4}} = {n(P.F_JAW_MAX/(2*3.14159*4), 1)}\ \mathrm{{MPa}}\ \ll\ \tau_\mathrm{{zul}}\ (\text{{gehärtet}},\ 550\ ...\ 650\ \mathrm{{HV}})$$

    Rändelschraube DIN 653 M5 (5.8) hält die Backe nur in Abziehrichtung auf den Stiften (Backengewicht und
    Trägheit, < 5 N); gegen Lösen durch Vibration: Polyamid-Klemmbeschichtung DIN 267-28.
    """)
    return


@app.cell
def _(F_soll, P, math, mo, n):
    _C, _C0 = 3450.0, 1370.0                                 # N, SKF 608-2Z dynamic / static load rating
    _dk = P.BEVEL_M * P.BEVEL_Z
    _delta, _beta, _alpha = math.radians(45), math.radians(35), math.radians(20)
    _dm = _dk - P.BEVEL_B * math.sin(_delta)
    _zA = P.BEARING_LOWER_Z + P.BEARING[2] / 2
    _zB = P.BEARING_UPPER_Z + P.BEARING[2] / 2
    _zK = P.DRIVE_Z - _dm / 2
    _T = 2 * F_soll * P.PINION_D / 2 / (P.ETA_RP * P.ETA_BEVEL)
    _Ft = 2 * _T / _dm
    _k = _Ft / math.cos(_beta)
    _cases = []
    for _sg in (1, -1):
        _Fa = abs(_k * (math.tan(_alpha) * math.sin(_delta) + _sg * math.sin(_beta) * math.cos(_delta)))
        _Fr = abs(_k * (math.tan(_alpha) * math.cos(_delta) - _sg * math.sin(_beta) * math.sin(_delta)))
        _FB = (math.hypot(_Ft, _Fr) * (_zK - _zA) + _Fa * _dm / 2) / (_zB - _zA)
        _cases.append((_FB, _Fa))
    _FB, _Fa = max(_cases, key=lambda c: c[0] + c[1])
    _Pd = max(_FB, 0.56 * _FB + 1.8 * _Fa)                  # X = 0,56, Y = 1,8 for f0 Fa/C0 ~ 0,5 (DIN ISO 281 / SKF)
    _L10 = (_C / _Pd) ** 3                                   # 10^6 revolutions
    _stroke = P.D_OPEN - P.D_GRIP
    _phi = math.degrees(_stroke / (P.PINION_D / 2))         # pinion swing per stroke
    _rev = 2 * _phi / 360                                    # equivalent revolutions per cycle (close + open)
    _cyc_h = 3600 / P.TAKTZEIT
    _Lh = _L10 * 1e6 / (_rev * _cyc_h)
    mo.md(rf"""
    ## 8 Lebensdauer Lager 608-2Z (dynamisch, DIN ISO 281)

    Dynamische Tragzahl $C$ = {n(_C,0)} N (SKF 608-2Z). Lagerkräfte am Lager B aus 5 (Sollwert, ungünstigere Drehrichtung):
    $F_r$ = {n(_FB,0)} N, $F_a$ = {n(_Fa,0)} N. Äquivalente Belastung (sicher: Maximum aus reiner Radiallast und
    $X$ = 0,56, $Y$ = 1,8):

    $$P = \max(F_r;\ X F_r + Y F_a) = \max({n(_FB,0)};\ 0{{,}}56 \cdot {n(_FB,0)} + 1{{,}}8 \cdot {n(_Fa,0)}) = {n(_Pd,0)}\ \mathrm{{N}}$$

    $$L_{{10}} = \left(\frac{{C}}{{P}}\right)^3 = \left(\frac{{{n(_C,0)}}}{{{n(_Pd,0)}}}\right)^3 = {n(_L10,0)} \cdot 10^6\ \text{{Umdrehungen}}$$

    Schwenkbetrieb: Hub je Backe $s$ = {n(_stroke,1)} mm (offen → gegriffen), Ritzelradius $r$ = {n(P.PINION_D/2,1)} mm →
    Schwenkwinkel $\varphi = s/r$ = {n(_phi,1)}° je Hub; Schließen + Öffnen = {n(2*_phi,1)}° je Zyklus =
    {n(_rev,3)} äquivalente Umdrehungen. Takt {n(P.TAKTZEIT,1)} s → {n(_cyc_h,0)} Zyklen/h:

    $$L_{{10h}} = \frac{{L_{{10}}\cdot 10^6}}{{{n(_rev,3)} \cdot {n(_cyc_h,0)}\ \mathrm{{h^{{-1}}}}}} = {n(_Lh/1e6,1)} \cdot 10^6\ \mathrm{{h}}$$

    Die Lebensdauer ist nicht begrenzend; maßgebend bleibt der statische Nachweis (5). Hinweis: Der Schwenkwinkel
    ({n(2*_phi,0)}°) ist kleiner als die Kugelteilung (7 Kugeln, 51°) - Riffelbildung (false brinelling) möglich;
    Abhilfe: Lager mit Fettfüllung 2Z (vorhanden), bei Wartung Laufgeräusch prüfen.
    """)
    return


@app.cell
def _(F_soll, P, mo, n):
    _w = P.PAD_W - 1.2                                       # NBR face (0,6 mm edge step each side)
    _h = (P.PAD_Z[1] - P.PAD_Z[0]) - 1.2
    _gw, _gd, _gp = P.PAD_GROOVE
    _A = _w * _h * (1 - _gw / _gp)                            # contact area without the oil-drain grooves
    _p = F_soll / _A
    _S = 70.0
    _E = 0.0981 * (56 + 7.62336 * _S) / (0.137505 * (254 - 2.54 * _S))   # Gent: Shore A -> E [MPa]
    _eps = _p / _E
    _cyc_a = 3600 / P.TAKTZEIT * 16 * 250
    mo.md(rf"""
    ## 9 Lebensdauer Greifbeläge NBR 70 Shore A (Abschätzung)

    Tragende Fläche (Belag {n(_w,1)} × {n(_h,1)} mm, abzüglich Ölablaufrillen {n(_gw,1)}/{n(_gp,1)} mm):
    $A$ = {n(_A,0)} mm².

    $$p = \frac{{F_\mathrm{{soll}}}}{{A}} = \frac{{{n(F_soll,1)}}}{{{n(_A,0)}}} = {n(_p,3)}\ \mathrm{{MPa}},\qquad
      E_{{70\,ShA}} \approx \frac{{0{{,}}0981\,(56 + 7{{,}}62\,S)}}{{0{{,}}1375\,(254 - 2{{,}}54\,S)}} = {n(_E,1)}\ \mathrm{{MPa}},\qquad
      \varepsilon = \frac{{p}}{{E}} = {n(_eps*100,2)}\ \%$$

    Pressung und Stauchung sind sehr klein (Richtwert für NBR im Dauerbetrieb: Stauchung < 10 ... 15 %):
    keine Ermüdung und praktisch kein Druckverformungsrest aus der Last. Lastspiele:
    {n(_cyc_a/1e6,1)} · 10⁶ Griffe/Jahr (2 Schichten à 8 h, 250 Tage).

    Begrenzend sind deshalb nicht Pressung oder Lastspiele, sondern:
    - Abrieb bei Relativbewegung (Einfahren auf das Teil, Mikroschlupf beim Beschleunigen; konstruktiv durch S = 2 gegen
      Rutschen klein gehalten), Grate und Späne am Bauteil;
    - Alterung und Quellung in Öl (NBR ist ölbeständig, Gebrauchsdauer in Mineralöl mehrere Jahre).

    Eine Tragzahl gibt es für Beläge nicht; festgelegt wird ein **Wartungsintervall**: Sichtprüfung monatlich, Wechsel
    der Belagplatte bei Rillentiefe < 0,5 mm (neu {n(_gd,1)} mm), Rissen oder Ausbrüchen, spätestens nach 12 Monaten
    (≈ {n(_cyc_a/1e6,1)} · 10⁶ Griffe; Annahme, im Versuch V5 zu bestätigen). Wechsel ohne Kleber: 2 × M5.
    """)
    return


@app.cell
def _(F_G, F_max, F_soll, P, mo, n):
    mo.md(rf"""
    ## Zusammenfassung

    | Nachweis | Ergebnis |
    |---|---|
    | Greifkraft erforderlich / Sollwert / Festigkeitsfall | {n(F_G,1)} / {n(F_soll,1)} / {n(F_max,1)} N je Backe |
    | Motor, Bremse | Sicherheit siehe 2 |
    | Zahnstange / Ritzel | Zahnfuß und Flanke siehe 3 |
    | Kegelrad | Auslastung siehe 4 |
    | Lager 608-2Z | $s_0$ siehe 5 |
    | Führung | $S_0$ siehe 6 |
    | Lebensdauer Lager 608-2Z | siehe 8 |
    | Lebensdauer Greifbeläge, Wartungsintervall | siehe 9 |

    Härteangaben (Stückliste, Einzelteilzeichnungen): Ritzelwelle 16MnCr5 einsatzgehärtet 58 ... 62 HRC,
    Zahnstangen C45 induktionsgehärtet ≥ 50 HRC, Kegelräder S45C 45 ... 55 HRC, Zylinderstifte 550 ... 650 HV.
    """)
    return


if __name__ == "__main__":
    app.run()
