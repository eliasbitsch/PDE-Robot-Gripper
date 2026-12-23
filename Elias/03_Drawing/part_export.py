"""E3, part drawings step 1 (FreeCAD): views and holes of every own part as 2D data.

freecadcmd part_export.py  ->  out/parts/<name>.json

Every part is taken from 02_CAD_Body/out/gripper.FCStd in its rest position (BasePlacement, grip position) and moved
so the corner of its bounding box with the smallest x, y, z is the origin (datum for the hole table). Views: front
(seen from -y), top (seen from +z), left (seen from -x), iso; visible and hidden edges as polylines in part mm.
Holes: coaxial cylindrical hole faces grouped per axis, with their diameters, depths and whether they go through.
"""
import json
import math
import os
import sys

import FreeCAD as App
import Part
import TechDraw

HERE = os.environ.get("E3_DIR") or os.path.dirname(os.path.abspath(sys.argv[0]))
CAD = os.path.join(HERE, "..", "02_CAD_Body")
OUT = os.path.join(HERE, "out", "parts")
V = App.Vector
VIEWS = {"front": V(0, -1, 0), "top": V(0, 0, 1), "left": V(-1, 0, 0), "iso": V(1, -1, 1)}
PARTS = ["Housing", "Cover", "Hood", "Bracket", "Slide_L", "Slide_R", "Holder_R", "Jaw_R", "Adapter_ISO9409", "Pinion_Shaft",
         "Window_Plate", "Bevel_Wheel", "Bevel_Pinion", "Brake_Adapter", "Encoder_Support"]
DEFL = 0.05


def poly(shape):
    if shape is None or shape.isNull():
        return []
    out = []
    for e in shape.Edges:
        try:
            out.append([[round(p.x, 3), round(p.y, 3)] for p in e.discretize(Deflection=DEFL)])
        except Exception:
            pass
    return out


def affine(d):
    import numpy as np
    P3 = [V(0, 0, 0), V(100, 0, 0), V(0, 100, 0), V(0, 0, 100)]
    P2 = []
    for p in P3:
        es = [e for s in TechDraw.projectEx(Part.makeSphere(1.0, p), d) if s and not s.isNull() for e in s.Edges]
        bb = Part.makeCompound(es).BoundBox
        P2.append([0.5 * (bb.XMin + bb.XMax), 0.5 * (bb.YMin + bb.YMax)])
    A = np.array([[p.x, p.y, p.z, 1.0] for p in P3])
    return np.linalg.lstsq(A, np.array(P2), rcond=None)[0].tolist()


def holes(s):
    """Coaxial hole faces grouped: axis, entry point, list of (diameter, depth), through flag."""
    groups = []
    for f in s.Faces:
        su = f.Surface
        if not isinstance(su, Part.Cylinder) or su.Radius > 16:
            continue
        u0, u1, v0, v1 = f.ParameterRange
        if u1 - u0 < math.pi - 0.01:
            continue                                         # fillet arc, not a hole
        p = f.valueAt((u0 + u1) / 2, (v0 + v1) / 2)
        n = f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
        a = V(su.Axis).normalize()
        c = V(su.Center)
        to_axis = c + a * (p - c).dot(a) - p
        if to_axis.dot(n) <= 0:
            continue                                         # outer surface (boss, shaft), not a hole
        ts = [(vx.Point - c).dot(a) for vx in f.Vertexes]
        t0, t1 = min(ts), max(ts)
        for g in groups:
            if abs(abs(g["a"].dot(a)) - 1) < 1e-6 and ((c - g["c"]).cross(g["a"])).Length < 0.05:
                g["seg"].append((round(2 * su.Radius, 2), t0 + (c - g["c"]).dot(g["a"]) * 0, t1))
                g["faces"].append((round(2 * su.Radius, 2), (c - g["c"]).dot(g["a"]) + t0, (c - g["c"]).dot(g["a"]) + t1))
                break
        else:
            groups.append(dict(a=a, c=c, seg=[(round(2 * su.Radius, 2), t0, t1)], faces=[(round(2 * su.Radius, 2), t0, t1)]))
    out = []
    bb = s.BoundBox
    for g in groups:
        a, c = g["a"], g["c"]
        # extent of the part along the axis through this hole, to tell through holes from blind ones
        line = Part.makeLine(c - a * 500, c + a * 500)
        try:
            com = s.common(line)
            ts = [(vx.Point - c).dot(a) for vx in com.Vertexes]
        except Exception:
            ts = []
        dia = {}
        for d, t0, t1 in g["faces"]:
            lo, hi = dia.get(d, (1e9, -1e9))
            dia[d] = (min(lo, t0), max(hi, t1))
        tmin = min(v[0] for v in dia.values())
        tmax = max(v[1] for v in dia.values())
        through = bool(ts) and abs(tmin - min(ts)) < 0.05 and abs(tmax - max(ts)) < 0.05 and not com.isNull() and len(com.Edges) <= 1
        # entry: an open end of the hole (just beyond it the axis leaves the part); through holes: the end with the
        # largest diameter (counterbore side), else the end towards +x/+y/+z
        open_lo = not s.isInside(c + a * (tmin - 0.3), 1e-4, True)
        open_hi = not s.isInside(c + a * (tmax + 0.3), 1e-4, True)
        big = max(dia, key=lambda d: d)
        e_lo, e_hi = dia[big]
        if open_lo and not open_hi:
            entry_t = tmin
        elif open_hi and not open_lo:
            entry_t = tmax
        elif abs(e_lo - tmin) < 0.05 and abs(e_hi - tmax) > 0.05:
            entry_t = tmin
        else:
            entry_t = tmax
        through = open_lo and open_hi
        sign = -1 if entry_t == tmin else 1                  # direction out of the part at the entry
        steps = sorted(((d, round(hi - lo, 2)) for d, (lo, hi) in dia.items()), key=lambda x: -x[0])
        ent = c + a * entry_t
        out.append(dict(axis=[a.x * sign, a.y * sign, a.z * sign], entry=[ent.x, ent.y, ent.z], steps=steps,
                        through=through, depth=round(tmax - tmin, 2)))
    return out


def outer_diameters(s):
    """Turned features: outer cylinders (shaft steps, hubs, spigots) as (diameter, axis, from, to) along their axis."""
    out = []
    for f in s.Faces:
        su = f.Surface
        if not isinstance(su, Part.Cylinder):
            continue
        u0, u1, v0, v1 = f.ParameterRange
        if u1 - u0 < math.pi - 0.01:
            continue
        p = f.valueAt((u0 + u1) / 2, (v0 + v1) / 2)
        n = f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
        a, c = V(su.Axis).normalize(), V(su.Center)
        if (c + a * (p - c).dot(a) - p).dot(n) > 0:
            continue                                         # hole
        ax = max(range(3), key=lambda i: abs([a.x, a.y, a.z][i]))
        ts = [[v.Point.x, v.Point.y, v.Point.z][ax] for v in f.Vertexes]
        rec = (round(2 * su.Radius, 2), "xyz"[ax], round(min(ts), 2), round(max(ts), 2))
        if rec not in out:
            out.append(rec)
    return sorted(out, key=lambda r: (r[1], r[2]))


def bosses(s):
    """Round outer features (bosses, spigots): diameter, centre and length along their axis."""
    out = []
    for f in s.Faces:
        su = f.Surface
        if not isinstance(su, Part.Cylinder):
            continue
        u0, u1, v0, v1 = f.ParameterRange
        p, n = f.valueAt((u0 + u1) / 2, (v0 + v1) / 2), f.normalAt((u0 + u1) / 2, (v0 + v1) / 2)
        a, c = V(su.Axis).normalize(), V(su.Center)
        if u1 - u0 < math.pi - 0.01 or (c + a * (p - c).dot(a) - p).dot(n) > 0:
            continue
        ts = [(v.Point - c).dot(a) for v in f.Vertexes]
        e0, e1 = c + a * min(ts), c + a * max(ts)
        out.append(dict(d=round(2 * su.Radius, 2), p0=[round(q, 2) for q in e0], p1=[round(q, 2) for q in e1]))
    return sorted(out, key=lambda r: -r["d"])


def planes(s):
    """Faces square to an axis: axis, position and extent on the other two axes. Round faces (hole floors, shoulders)
    are left out, the hole table gives their depth."""
    out = {}
    for f in s.Faces:
        if not isinstance(f.Surface, Part.Plane):
            continue
        n = f.normalAt(0, 0)
        ax = max(range(3), key=lambda i: abs(n[i]))
        if abs(n[ax]) < 1 - 1e-6 or all(isinstance(e.Curve, Part.Circle) and e.isClosed() for e in f.Edges):
            continue
        b = f.BoundBox
        lo, hi = (b.XMin, b.YMin, b.ZMin), (b.XMax, b.YMax, b.ZMax)
        key = ("xyz"[ax], round(lo[ax], 2))
        ext = [[lo[i], hi[i]] for i in range(3)]
        if key in out:
            ext = [[min(a[0], c[0]), max(a[1], c[1])] for a, c in zip(ext, out[key])]
        out[key] = ext
    return [dict(axis=k[0], pos=k[1], ext=[[round(v, 2) for v in e] for e in x]) for k, x in sorted(out.items())]


def radii(s):
    """Fillets and rounded corners (cylinder or torus faces below half a turn): radius -> number of faces."""
    out = {}
    for f in s.Faces:
        su = f.Surface
        r = su.Radius if isinstance(su, Part.Cylinder) else su.MinorRadius if isinstance(su, Part.Toroid) else None
        u0, u1, _, _ = f.ParameterRange
        if r and (isinstance(su, Part.Toroid) or u1 - u0 < math.pi - 0.01):
            out[round(r, 2)] = out.get(round(r, 2), 0) + 1
    return sorted(out.items())


def chamfers(s):
    """Narrow plane faces at 45 deg to two axes: leg length -> number of faces."""
    out = {}
    for f in s.Faces:
        if not isinstance(f.Surface, Part.Plane):
            continue
        n = sorted(abs(c) for c in f.normalAt(0, 0))
        if n[0] > 1e-3 or abs(n[1] - n[2]) > 1e-3:
            continue
        b = f.BoundBox
        nn = f.normalAt(0, 0)
        leg = min(d for d, c in zip((b.XLength, b.YLength, b.ZLength), nn) if abs(c) > 0.1)
        if leg < 4:
            out[round(leg, 2)] = out.get(round(leg, 2), 0) + 1
    return sorted(out.items())


def main():
    os.makedirs(OUT, exist_ok=True)
    doc = App.openDocument(os.path.join(CAD, "out", "gripper.FCStd"))
    for name in PARTS:
        o = doc.getObject(name)
        if o is None:
            print("missing", name)
            continue
        s = o.Shape.copy()
        s.Placement = o.BasePlacement.multiply(o.Placement.inverse()).multiply(s.Placement)
        bb = s.BoundBox
        s.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))
        bb = s.BoundBox
        res = dict(name=name, material=getattr(o, "Material", ""), bbox=[bb.XLength, bb.YLength, bb.ZLength],
                   volume=s.Volume, views={}, holes=holes(s), outer=outer_diameters(s),
                   bosses=bosses(s), planes=planes(s), radii=radii(s), chamfers=chamfers(s))
        for vn, d in VIEWS.items():
            r = TechDraw.projectEx(s, d)
            res["views"][vn] = dict(dir=[d.x, d.y, d.z], M=affine(d), visible=poly(r[0]) + poly(r[3]),
                                    hidden=poly(r[5]) + poly(r[8]))
        json.dump(res, open(os.path.join(OUT, f"{name}.json"), "w"))
        print(name, [round(v, 1) for v in res["bbox"]], len(res["holes"]), "holes")


main()
