"""E3, centre lines (FreeCAD): axes of all round parts and whether they show in each view of the drawing.

freecadcmd centre_lines.py  ->  out/axes.json

Round parts are screws, pins, keys' shafts, bearings, circlips, gears, shafts and the drive units. Each part's axis is
the axis of its largest cylindrical face; its length spans the part. Per view (same directions as drawing_export.py):
  - axis in the view plane  -> centre line along the axis (ISO 128-2 type 04.1, thin long-dash dot)
  - axis towards the viewer -> centre cross over the largest radius
  - otherwise (oblique, iso) -> nothing
An axis is drawn only if it can be seen: a short ray from the part surface towards the viewer must not run through
another part first. In A-A only the parts left in the half model (y >= 0) count, as in the section.
"""
import json
import os
import sys

import FreeCAD as App
import Part

HERE = os.environ.get("E3_DIR") or os.path.dirname(os.path.abspath(sys.argv[-1]))
CAD = os.path.join(HERE, "..", "02_CAD_Body")
OUT = os.path.join(HERE, "out")
V = App.Vector
VIEWS = {"A-A": V(0, -1, 0), "top": V(0, 0, 1), "left": V(-1, 0, 0)}
ROUND = ("Screw", "Dowel", "Setscrew", "Thumbscrew", "Pinion_Shaft", "Bearing", "Circlip", "Bevel", "Gearbox",
         "Motor", "Brake", "Encoder", "Cable_Gland", "Shim", "Adapter", "Pinion")
UNCUT = ("Screw", "Dowel", "Washer", "Setscrew", "Key", "Pinion_Shaft", "Gearbox", "Motor", "Brake", "Encoder",
         "Thumbscrew", "Circlip", "Cable_Gland", "Plug")
CUT = ("Brake_Adapter", "Encoder_Support")                       # own parts whose names start like a bought one


def norm(n):
    return n.replace("-", "_")


def axis_of(shape):
    cyl = [f for f in shape.Faces if isinstance(f.Surface, Part.Cylinder)]
    if not cyl:
        return None
    big = max(cyl, key=lambda f: f.Area)
    a = V(big.Surface.Axis).normalize()
    c = V(big.Surface.Center)
    r = max(f.Surface.Radius for f in cyl if abs(abs(V(f.Surface.Axis).normalize().dot(a)) - 1) < 1e-6
            and (V(f.Surface.Center) - c).cross(a).Length < 0.05)
    ts = [(v.Point - c).dot(a) for v in shape.Vertexes] or [0.0]
    return c + a * min(ts), c + a * max(ts), a, r


def blocked(p, d, others, length=400.0, steps=60):
    """True if the segment from p towards the viewer (TechDraw direction d points to the viewer) enters another part."""
    to_viewer = d
    for k in range(1, steps + 1):
        q = p + to_viewer * (length * k / steps)
        for bb, s in others:
            if bb.isInside(q) and s.isInside(q, 0.01, False):
                return True
    return False


def main():
    doc = App.openDocument(os.path.join(CAD, "out", "gripper.FCStd"))
    parts = {}
    for o in doc.Objects:
        if not hasattr(o, "Shape") or o.Shape.isNull() or getattr(o, "Role", "") in ("part", "table"):
            continue
        if o.Shape.Volume > 0:
            parts[norm(o.Name)] = o.Shape.copy()
    half = Part.makeBox(1000, 1000, 1000, V(-500, 0, -500))
    cut = {}
    for n, s in parts.items():
        if (n.startswith(UNCUT) and n not in CUT):
            if s.BoundBox.Center.y >= -1e-6 or s.BoundBox.YMax > 0 and n.startswith(("Pinion_Shaft", "Motor", "Encoder")):
                cut[n] = s
            continue
        if s.BoundBox.YMax <= 0:
            continue
        c = s.common(half)
        if not c.isNull() and c.Volume > 1e-6:
            cut[n] = c
    axes = {n: axis_of(s) for n, s in parts.items() if n.startswith(ROUND)}
    axes = {n: a for n, a in axes.items() if a}
    # open holes in own parts (no screw in them, e.g. the robot flange pattern): one axis per hole
    for n, s in parts.items():
        if (n.startswith(UNCUT) and n not in CUT) or (n.startswith(ROUND) and not n.startswith("Adapter")):
            continue
        for k, f in enumerate(s.Faces):
            if not isinstance(f.Surface, Part.Cylinder) or f.Surface.Radius > 4.5:
                continue
            a, c = V(f.Surface.Axis).normalize(), V(f.Surface.Center)
            u, v = f.ParameterRange[0:2], f.ParameterRange[2:4]
            pt = f.valueAt(0.5 * (u[0] + u[1]), 0.5 * (v[0] + v[1]))
            radial = (pt - c) - a * (pt - c).dot(a)
            if radial.dot(f.normalAt(0.5 * (u[0] + u[1]), 0.5 * (v[0] + v[1]))) >= 0:
                continue                                     # outer surface (a pin, boss), not a hole
            if any(((c - q0).cross(qa)).Length < 0.2 and abs(abs(qa.dot(a)) - 1) < 1e-3 for q0, _, qa, _ in axes.values()):
                continue                                     # a screw or pin already sits in it
            ts = [(vx.Point - c).dot(a) for vx in f.Vertexes] or [0.0]
            axes[f"{n}_hole{k}"] = (c + a * min(ts), c + a * max(ts), a, f.Surface.Radius)
    for n in [m for m in axes if "_hole" in m]:
        base = n.split("_hole")[0]
        parts[n], cut[n] = parts[base], cut.get(base, parts[base])
    res = {}
    for view, d in VIEWS.items():
        src = cut if view == "A-A" else parts
        out = []
        for n, (p0, p1, a, r) in axes.items():
            if n not in src:
                continue
            if "_hole" in n and view == "A-A" and abs(p0.y) > 0.2:
                continue                                     # in the section only holes cut in their axis
            own = n.split("_hole")[0]
            others = [(s.BoundBox, s) for m, s in src.items() if m != n and m != own and "_hole" not in m]
            dot = abs(a.dot(d))
            if dot < 0.02:                                  # axis lies in the view plane
                mid = (p0 + p1) * 0.5
                probe = mid + d * r                       # surface point facing the viewer
                if view == "A-A" and not (n.startswith(UNCUT) and n not in CUT):
                    probe = mid                              # cut parts: the axis lies in the cutting plane
                if blocked(probe, d, others):
                    continue
                out.append(dict(part=n, kind="line", p0=[p0.x, p0.y, p0.z], p1=[p1.x, p1.y, p1.z], r=r))
            elif dot > 0.98:                                 # axis towards the viewer
                end = p0 if (p0 - p1).dot(d) > 0 else p1    # the end nearer the viewer
                if blocked(end + d * 0.05, d, others):
                    continue
                out.append(dict(part=n, kind="cross", c=[end.x, end.y, end.z], r=r))
        res[view] = out
        print(view, len(out), "centre lines")
    json.dump(res, open(os.path.join(OUT, "axes.json"), "w"), indent=0)


main()
