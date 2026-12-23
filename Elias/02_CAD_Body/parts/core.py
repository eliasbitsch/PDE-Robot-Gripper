"""Own parts and simplified catalogue parts. All shapes in the gripper frame (see gripper_params)."""
import math

import Part
from FreeCAD import Vector as V

import gripper_params as P


def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cylz(r, z0, z1, x=0.0, y=0.0):
    return Part.makeCylinder(r, z1 - z0, V(x, y, z0))


def cylx(r, x0, x1, y=0.0, z=0.0):
    x0, x1 = sorted((x0, x1))
    return Part.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def rounded_box(x0, x1, y0, y1, z0, z1, r):
    b = box(x0, x1, y0, y1, z0, z1)
    return b.makeFillet(r, [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[-1].Point.z) > 1e-6])


def concave_edges(s, axis=None, min_len=1.0):
    """Straight inner (concave) edges: a point just off the edge, on the side of one face and behind the other, lies in
    the material. axis: only edges along this direction (the cutter axis of a pocket)."""
    out = []
    for e in s.Edges:
        if not isinstance(e.Curve, Part.Line) or e.Length < min_len:
            continue
        d = e.Vertexes[-1].Point - e.Vertexes[0].Point
        d.normalize()
        if axis is not None and abs(abs(d.dot(axis)) - 1) > 1e-6:
            continue
        faces = s.ancestorsOfType(e, Part.Face)
        if len(faces) != 2:
            continue
        mid = e.valueAt(0.5 * (e.FirstParameter + e.LastParameter))
        try:
            n1, n2 = (f.normalAt(*f.Surface.parameter(mid)) for f in faces)
        except Exception:
            continue
        if abs(n1.dot(n2)) > 0.999:
            continue
        if s.isInside(mid + (n1 - n2) * 0.05, 1e-4, False) and s.isInside(mid + (n2 - n1) * 0.05, 1e-4, False):
            out.append(e)
    return out


def fillet_concave(s, r, axis=None, min_len=1.0):
    """Round the inner corners a milling cutter leaves (r = cutter radius). Tries all edges at once, then one by one;
    an edge OCC cannot round keeps its sharp corner (reported by the caller's wall check, never silently thickened)."""
    edges = concave_edges(s, axis, min_len)
    if not edges:
        return s
    try:
        return s.makeFillet(r, edges)
    except Exception:
        pass
    for e0 in edges:
        for e in s.Edges:
            if e.isSame(e0) or (e.CenterOfMass - e0.CenterOfMass).Length < 1e-6 and abs(e.Length - e0.Length) < 1e-6:
                try:
                    s = s.makeFillet(r, [e])
                except Exception:
                    pass
                break
    return s


def chamfer_end_faces(s, size, axis=V(0, 0, 1)):
    """Edge break on the two end faces of a gear or rack (tooth ends), size x 45 deg."""
    bb = s.BoundBox
    lo, hi = (bb.ZMin, bb.ZMax)
    edges = [e for e in s.Edges if e.BoundBox.ZLength < 1e-6 and (abs(e.BoundBox.ZMin - lo) < 1e-6 or abs(e.BoundBox.ZMin - hi) < 1e-6)]
    try:
        c = s.makeChamfer(size, edges)
    except Exception:
        return s
    # OCC sometimes returns a broken solid on involute flanks: keep only a valid result that lost a sliver of volume
    if c.isValid() and len(c.Solids) == 1 and 0.97 * s.Volume < c.Volume < s.Volume:
        return c
    return s


def holes_pcd(r_hole, pcd, z0, z1, angles=(45, 135, 225, 315)):
    return [cylz(r_hole, z0, z1, pcd / 2 * math.cos(math.radians(a)), pcd / 2 * math.sin(math.radians(a))) for a in angles]


def cut_all(shape, tools):
    for t in tools:
        shape = shape.cut(t)
    return shape


def rail_hole_x():
    return [-P.RAIL_L / 2 + P.RAIL_T1 + i * P.RAIL_PITCH for i in range(P.RAIL_NB)]


def carriage_holes(xc):
    return [(xc + dx, P.RAIL_Y + dy) for dx in (-P.CARRIAGE_HOLES_E1 / 2, P.CARRIAGE_HOLES_E1 / 2)
            for dy in (-P.CARRIAGE_HOLES_E2 / 2, P.CARRIAGE_HOLES_E2 / 2)]


def jaw_x(side):
    """x of pad face, jaw inner/outer face, holder outer faces at d = 0."""
    xp = side * P.PAD_X0
    xj0 = xp + side * P.PAD_T
    xj1 = xj0 + side * P.JAW_T
    return xp, xj0, xj1, xj1 + side * P.HOLDER_T_TOP, xj1 + side * P.HOLDER_T_LOW


def holder_screws(side):
    _, _, xj1, _, _ = jaw_x(side)
    return [(xj1 + side * P.HOLDER_SCREW_X, y) for y in (-P.HOLDER_SCREW_Y, P.HOLDER_SCREW_Y)]


def cover_screws():
    x0, x1 = P.HOUSING_XR
    y0, y1 = P.HOUSING_Y
    return [(x, y) for x in (x0 + COVER_SCREW_IN, x1 - COVER_SCREW_IN) for y in (y0 + 18, y1 - 18)]


COVER_SCREW_IN = 8.0                # countersunk M5 (head d 10.4) needs 8 mm to the edge; bosses reach into the pocket


def chamfer_z_edges(s, z, size):
    """Chamfer the outer horizontal edges lying at height z; keeps the part if OCC refuses."""
    if size <= 0:
        return s
    edges = [e for e in s.Edges if all(abs(v.Point.z - z) < 1e-6 for v in e.Vertexes)
             and e.BoundBox.ZLength < 1e-6 and e.Length > 5]
    try:
        return s.makeChamfer(size, edges)
    except Part.OCCError:
        return s


def housing_body():
    x0, x1 = P.HOUSING_XR
    y0, y1 = P.HOUSING_Y
    s = rounded_box(x0, x1, y0, y1, P.POCKET_Z, P.PLATE_T, P.HOUSING_R)
    s = chamfer_z_edges(s, P.PLATE_T, P.EDGE_CHAMFER)
    s = s.cut(rounded_box(x0 + P.WALL, x1 - P.WALL, y0 + P.WALL, y1 - P.WALL, P.POCKET_Z - 1, 0, 6.0))   # R6: standard d10 cutter
    if P.RAIL_BASE_Z < 0:
        s = s.fuse(box(-P.RAIL_L / 2 - 2, P.RAIL_L / 2 + 2, P.RAIL_Y - P.RAIL_W / 2 - 5, P.RAIL_Y + P.RAIL_W / 2 + 5, P.RAIL_BASE_Z, 0.01))  # rail land
    for x, y in cover_screws():
        s = s.fuse(cylz(5.0, P.POCKET_Z, P.POCKET_Z + 13, x, y))                                 # cover screw bosses (M5)
    xp = P.PINION_X
    s = s.fuse(cylz(P.BOSS_D / 2, P.PLATE_T - 0.1, P.BOSS_TOP, xp, 0)).removeSplitter()     # bearing boss
    s = fillet_concave(s, P.FILLET_R, V(0, 0, 1))                          # where the bosses and the rail land meet the walls
    tools = [cylz(P.BEARING[1] / 2, -1, P.BEARING_LOWER_Z + P.BEARING[2], xp, 0),              # lower 608 seat
             cylz(P.SHOULDER_D / 2, -1, P.BEARING_UPPER_Z + 0.1, xp, 0),                       # shoulders touch the outer rings only
             cylz(P.BEARING[1] / 2, P.BEARING_UPPER_Z, P.BOSS_TOP + 1, xp, 0),
             cylz(11.5, P.BEARING_UPPER_Z + P.BEARING[2] + 0.1, P.BEARING_UPPER_Z + P.BEARING[2] + 1.2, xp, 0)]   # DIN 472 22 groove
    if P.DRIVE == "electric":
        from parts import drive as D
        tools += [cylz(2.6, P.PLATE_T - 5.0, P.PLATE_T + 1, x, y) for x, y in D.bracket_screws()]   # HELICOIL M5 x 1 d (STI 5.2), 2 mm floor
        tools += [cylz(2.75, -1, P.PLATE_T + 1, x, y) for x, y in D.hood_screws()]                   # hood M5 from below
        tools += [cylz(4.5, -1, P.HOOD_SCREW_CBORE, x, y) for x, y in D.hood_screws()]                # DIN 7984 head
        tools += [cylz(r, -1, z, x, y) for x, y in D.encoder_support_screws() for r, z in ((2.75, P.PLATE_T + 1), (4.5, P.HOOD_SCREW_CBORE))]
    else:
        from parts import pneumatic as PN
        tools += PN.plate_tools()
    tools += [cylz(1.25, P.RAIL_BASE_Z - 1, 5, x, P.RAIL_Y) for x in rail_hole_x()]   # rail M3 tapped
    tools += [cylz(2.1, P.POCKET_Z - 1, P.POCKET_Z + 11, x, y) for x, y in cover_screws()]    # cover M5 tapped
    return cut_all(s, tools)


def cover():
    x0, x1 = P.HOUSING_XR
    y0, y1 = P.HOUSING_Y
    z1 = P.POCKET_Z
    s = rounded_box(x0, x1, y0, y1, z1 - P.COVER_T, z1, P.HOUSING_R)
    s = chamfer_z_edges(s, z1 - P.COVER_T, P.COVER_CHAMFER)
    for sg in (1, -1):
        _, _, xj1, xh_top, _ = jaw_x(sg)
        s = s.cut(box(xj1 - sg * 1, xh_top + sg * (P.D_OPEN + 1), -P.HOLDER_W / 2 - 1, P.HOLDER_W / 2 + 1, z1 - P.COVER_T - 1, z1 + 1))
    s = fillet_concave(s, P.CUTTER_R, V(0, 0, 1))                          # slot corners: laser / cutter radius
    tools = [cylz(6.0, z1 - P.COVER_T - 1, z1 + 1)]                        # access to the pinion set screw
    tools += [cylz(2.75, z1 - P.COVER_T - 1, z1 + 1, x, y) for x, y in cover_screws()]
    tools += [Part.makeCone(5.6, 2.75, 2.85, V(x, y, z1 - P.COVER_T - 0.01)) for x, y in cover_screws()]   # ISO 10642 M5, flush
    return cut_all(s, tools)


def rail():
    x = P.RAIL_L / 2
    y = P.RAIL_Y
    zb = P.RAIL_BASE_Z - P.RAIL_H
    s = box(-x, x, y - P.RAIL_W / 2, y + P.RAIL_W / 2, zb, P.RAIL_BASE_Z)
    for xi in rail_hole_x():
        s = s.cut(cylz(P.RAIL_HOLE_D / 2, zb - 1, P.RAIL_BASE_Z + 1, xi, y))
        s = s.cut(cylz(P.RAIL_CBORE_D / 2, zb - 1, zb + P.RAIL_CBORE_DEPTH, xi, y))
    return s


def carriage(xc):
    """Hanging carriage: mounting face at z = -CARRIAGE_H, wraps the rail."""
    y = P.RAIL_Y
    zb, zt = P.RAIL_BASE_Z - P.CARRIAGE_H, P.RAIL_BASE_Z - P.CARRIAGE_GAP
    hb, hl = P.CARRIAGE_L_BODY / 2, P.CARRIAGE_L / 2
    body = box(xc - hb, xc + hb, y - P.CARRIAGE_W / 2, y + P.CARRIAGE_W / 2, zb, zt)
    seals = box(xc - hl, xc + hl, y - P.CARRIAGE_W / 2 + 0.5, y + P.CARRIAGE_W / 2 - 0.5, zb + 0.5, zt - 0.5)
    s = body.fuse(seals)
    s = s.cut(box(xc - hl - 1, xc + hl + 1, y - P.RAIL_W / 2, y + P.RAIL_W / 2, P.RAIL_BASE_Z - P.RAIL_H, zt + 1))
    s = cut_all(s, [cylz(1.25, zb - 1, zb + 3.5, hx, hy) for hx, hy in carriage_holes(xc)])
    return s.removeSplitter()


def slide(side):
    """side = +1 right jaw (rack at -Y), -1 left jaw (rack at +Y); built at d = 0."""
    xc = side * P.CARR_X0
    hl = P.CARRIAGE_L / 2
    z0, z1 = P.SLIDE_Z_TOP - P.SLIDE_T, P.SLIDE_Z_TOP
    y_car0 = P.RAIL_Y - P.CARRIAGE_W / 2 - P.SLIDE_EDGE
    _, _, _, xh_top, _ = jaw_x(side)
    x_outer = side * max(abs(xc) + hl, abs(xh_top))
    s = box(xc - side * hl, x_outer, y_car0, P.RAIL_Y + P.CARRIAGE_W / 2 + P.SLIDE_EDGE, z0, z1)
    y_top = (P.RACK_H + P.PINION_D / 2 + 0.5) if side < 0 else P.HOLDER_W / 2
    s = s.fuse(box(xc - side * hl, x_outer, y_car0, y_top, z0, z1))      # pinion runs 1 mm above, no cut-out needed
    ry = -side * (P.PINION_D / 2 - 1.0)
    xs = list(P.RACK_SCREW_XS[side]) + [P.RACK_PIN_XS[side]]
    bx0 = max(min(xs) - 5.5, min(P.RACK_SPAN[side]), min(xc - side * hl, x_outer))
    bx1 = min(max(xs) + 5.5, max(P.RACK_SPAN[side]), max(xc - side * hl, x_outer))
    s = s.fuse(box(bx0, bx1, ry, ry - side * P.RACK_H, z1, z1 + P.RACK_GAP)).removeSplitter()   # boss under the own rack
    s = fillet_concave(s, P.CUTTER_R, V(0, 0, 1))                          # inner corners of the L outline
    tools = []
    for hx, hy in carriage_holes(xc):
        tools += [cylz(1.7, z0 - 1, z1 + 1, hx, hy), cylz(3.0, z0 - 1, z0 + P.SLIDE_CBORE_CARR, hx, hy)]
    tools += [cylz(2.1, z0 - 1, z1 + 1, hx, hy) for hx, hy in holder_screws(side)]    # holder M5 tapped
    for hx, hy in rack_screws(side):
        tools += [slot_z(1.7, hx, hy, z0 - 1, z1 + P.RACK_GAP + 1, P.RACK_SLOT), slot_z(3.0, hx, hy, z0 - 1, z0 + 3.2, P.RACK_SLOT)]
    px, py = rack_pin(side)
    tools.append(cylz(1.5, z0 - 1, z1 + P.RACK_GAP + 1, px, py))
    return cut_all(s, tools).removeSplitter()


def rack_y(side):
    return -side * (P.PINION_D / 2 + 2.25 + (P.RACK_H - 2.25) / 2)


def rack_screws(side):
    """Two M3 from below through slots in the slide into the rack body, behind the teeth."""
    return [(x, rack_y(side)) for x in P.RACK_SCREW_XS[side]]


def rack_pin(side):
    return P.RACK_PIN_XS[side], rack_y(side)


def slot_z(r, x, y, z0, z1, half):
    """Slot along X: two half cylinders joined by a box."""
    s = cylz(r, z0, z1, x - half, y).fuse(cylz(r, z0, z1, x + half, y))
    return s.fuse(box(x - half, x + half, y - r, y + r, z0, z1))


def holder(side):
    """Jaw holder under the slide; the jaw rests on its inner face, pins + thumb screw along X."""
    _, _, xj1, xh_top, xh_low = jaw_x(side)
    w = P.HOLDER_W / 2
    z_cov = P.POCKET_Z - P.COVER_T - 0.5
    s = box(xj1, xh_top, -w, w, z_cov, P.SLIDE_Z_TOP - P.SLIDE_T)
    s = s.fuse(box(xj1, xh_low, -w, w, P.HOLDER_Z_LOW, z_cov)).removeSplitter()
    s = fillet_concave(s, P.FILLET_R)                                      # step between the upper and lower part
    tools = [cylx(P.DOWEL_D / 2, xj1 - side, xh_low + side, y, P.DOWEL_Z) for y in (-P.DOWEL_Y, P.DOWEL_Y)]
    tools.append(cylx(2.75, xj1 - side, xh_low + side, 0, P.RETAIN_Z))     # 5.5 clearance for the thumb screw
    for hx, hy in holder_screws(side):
        tools += [cylz(2.75, P.HOLDER_Z_LOW - 1, 0, hx, hy), cylz(5.0, P.HOLDER_Z_LOW - 1, P.HOLDER_Z_LOW + 5.5, hx, hy)]
    return cut_all(s, tools).removeSplitter()


def pad_screws(side):
    zc = (P.PAD_Z[0] + P.PAD_Z[1]) / 2
    return [(-P.PAD_SCREW_Y, zc), (P.PAD_SCREW_Y, zc)]


def jaw(side):
    """EN AW-7075 jaw with a pocket for the bought rubber-metal pad plate and quick-change holes at the top."""
    xp, xj0, xj1, _, _ = jaw_x(side)
    w, wp, wk = P.JAW_W / 2, P.JAW_W_PAD / 2, P.PAD_W / 2
    s = box(xj0, xj1, -w, w, P.JAW_PAD_TOP, P.JAW_Z_TOP).fuse(box(xj0, xj1, -wp, wp, P.JAW_Z_BOTTOM, P.JAW_PAD_TOP))
    x_plate = xj0 + side * P.PAD_PLATE_T
    s = s.cut(box(xj0 - side, x_plate, -wk, wk, P.PAD_Z[0], P.PAD_Z[1]))
    # one round hole and one slot along the dowel line: two round holes would over-constrain the jaw
    tools = [cylx(P.DOWEL_D / 2, xj1 - side * 6.5, xj1 + side, -P.DOWEL_Y, P.DOWEL_Z)]
    tools += [cylx(P.DOWEL_D / 2, xj1 - side * 6.5, xj1 + side, P.DOWEL_Y + dy, P.DOWEL_Z) for dy in (-0.5, 0.5)]
    tools.append(box(*sorted((xj1 - side * 6.5, xj1 + side)), P.DOWEL_Y - 0.5, P.DOWEL_Y + 0.5, P.DOWEL_Z - P.DOWEL_D / 2, P.DOWEL_Z + P.DOWEL_D / 2))
    tools.append(cylx(2.1, xj0 - side, xj1 + side, 0, P.RETAIN_Z))      # M5 through thread (tapping drill 4.2)
    tools += [cylx(2.75, x_plate - side, xj1 + side, y, z) for y, z in pad_screws(side)]  # M5 clearance
    tools += [cylx(4.75, xj1 - side * P.PAD_SCREW_CBORE, xj1 + side, y, z) for y, z in pad_screws(side)]   # seat for the head
    s = cut_all(s, tools)
    plate = box(xj0, x_plate, -wk + 0.1, wk - 0.1, P.PAD_Z[0] + 0.1, P.PAD_Z[1] - 0.1)
    plate = cut_all(plate, [cylx(2.1, xj0 - side, x_plate + side, y, z) for y, z in pad_screws(side)])   # M5 tapped through, rubber covers it
    rubber = box(xp, xj0, -wk + 0.6, wk - 0.6, P.PAD_Z[0] + 0.6, P.PAD_Z[1] - 0.6)
    return s.removeSplitter(), plate, rubber


def dowel(side, y):
    _, _, xj1, _, _ = jaw_x(side)
    return cylx(P.DOWEL_D / 2, xj1 - side * 6, xj1 + side * (P.DOWEL_L - 6), y, P.DOWEL_Z)


def thumb_screw(side):
    """DIN 653 M5x20, head on the holder's outer face, tip 2 mm short of the jaw's inner face (6 mm of thread)."""
    _, xj0, _, _, xh_low = jaw_x(side)
    x_tip = xh_low - side * P.RETAIN_L
    assert abs(x_tip - (xj0 + side * 2.0)) < 1e-6, "screw length does not match holder + jaw"
    s = cylx(P.RETAIN_D / 2, x_tip, xh_low + side * 0.1)
    s = s.fuse(cylx(P.RETAIN_HEAD_D / 2, xh_low, xh_low + side * P.RETAIN_HEAD_K))
    s.translate(V(0, 0, P.RETAIN_Z))
    return s.removeSplitter()


def adapter_screws():
    r = P.ADAPTER_SCREW_PCD / 2
    return [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]


def iso_adapter(z0):
    """Round adapter plate to ISO 9409-1-40-4-M6, fixed to the housing lid from the top."""
    s = cylz(P.ADAPTER_D / 2, z0, z0 + P.ADAPTER_T)
    s = chamfer_z_edges(s, z0 + P.ADAPTER_T, 1.0)
    s = s.fuse(cylz(P.ISO_SPIGOT_D / 2, z0 + P.ADAPTER_T, z0 + P.ADAPTER_T + P.ISO_SPIGOT_H))
    tools = holes_pcd(3.3, P.ISO_PCD, z0 - 1, z0 + 20)
    tools += holes_pcd(5.5, P.ISO_PCD, z0 - 1, z0 + 6.5)
    tools.append(cylz(3.0, z0 + 2, z0 + 20, P.ISO_PCD / 2, 0))             # locating pin d6 H7
    for x, y in adapter_screws():
        tools.append(cylz(2.75, z0 - 1, z0 + P.ADAPTER_T + 1, x, y))
        tools.append(Part.makeCone(2.75, 5.6, 2.85, V(x, y, z0 + P.ADAPTER_T - 2.85)))  # ISO 10642 M5 countersink
    return cut_all(s, tools)


def tower(z_top):
    """Round motor housing, milled from the solid, open at the bottom; flat pod on +X carries the window plate."""
    ro, ri = P.TOWER_D / 2, P.TOWER_D / 2 - P.TOWER_WALL
    s = cylz(ro, P.PLATE_T, z_top + P.LID_T)
    s = s.fuse(box(P.POD_X[0], P.POD_X[1], P.POD_Y[0], P.POD_Y[1], WINDOW_Z0 - 14, window_top(z_top) + 14))
    s = chamfer_z_edges(s, z_top + P.LID_T, P.EDGE_CHAMFER)
    s = s.cut(cylz(ri, P.PLATE_T - 1, z_top))
    for x, y in P.TOWER_BOSS:
        s = s.fuse(cylz(5.0, P.PLATE_T, P.PLATE_T + P.TOWER_BOSS_H, x, y).cut(cylz(ri + 10, P.PLATE_T - 1, P.PLATE_T - 0.5)))
    tools = [cylz(P.LID_HOLE_D / 2, z_top - 1, z_top + P.LID_T + 1)]
    tools += [cylz(1.65, z_top + P.LID_T - 6.5, z_top + P.LID_T + 1, x, y) for x, y in adapter_screws()]   # M4 blind, 1.5 mm floor
    tools += [cylz(1.65, P.PLATE_T - 1, P.PLATE_T + 14, x, y) for x, y in P.TOWER_BOSS]                  # M4 tapped from below
    tools.append(box(ri - 6, P.POD_X[1] + 1, WINDOW_Y[0], WINDOW_Y[1], WINDOW_Z0, window_top(z_top)))   # connector and leads
    tools += [cylx(1.25, P.POD_X[1] - 8, P.POD_X[1] + 1, y, z) for y, z in window_screws(z_top)]          # M3 for the plate
    return cut_all(s, tools).removeSplitter()


def gears(doc):
    """Involute pinion and rack from the Gears workbench, returned in their local frames."""
    from freecad.gears.involutegear import InvoluteGear
    from freecad.gears.involutegearrack import InvoluteGearRack
    g = doc.addObject("Part::FeaturePython", "_pinion_gen")
    InvoluteGear(g)
    g.num_teeth, g.module, g.height = P.Z_RITZEL, P.MODUL, P.PINION_B
    racks = {}
    for n in sorted(set(P.RACK_TEETH_SIDE.values())):
        r = doc.addObject("Part::FeaturePython", f"_rack_gen{n}")
        InvoluteGearRack(r)
        r.num_teeth, r.module, r.height = n, P.MODUL, P.PINION_B
        r.thickness = P.RACK_H - 2.25 * P.MODUL
        doc.recompute()
        racks[n] = r.Shape.copy()
        doc.removeObject(r.Name)
    doc.recompute()
    pin = g.Shape.copy()
    doc.removeObject(g.Name)
    return pin, racks


def pinion(gear_shape):
    s = gear_shape.copy()
    s.translate(V(0, 0, P.RACK_Z0 - s.BoundBox.ZMin))
    s = s.fuse(cylz(P.PINION_HUB_D / 2, P.RACK_Z0 - P.PINION_HUB_L, P.RACK_Z0 + 0.1))
    s = s.cut(cylz(P.PINION_BORE / 2, P.RACK_Z0 - P.PINION_HUB_L - 1, P.RACK_Z0 + P.PINION_B + 1))
    s = s.cut(box(-1.5, 1.5, P.PINION_BORE / 2 - 0.5, P.PINION_BORE / 2 + 1.8, P.RACK_Z0 - P.PINION_HUB_L - 1, P.RACK_Z0 + P.PINION_B + 1))
    s = s.cut(cylx(1.65, -P.PINION_HUB_D / 2 - 1, -P.PINION_BORE / 2 + 0.5, 0, P.SETSCREW_Z))   # M4 tapped
    return s.removeSplitter()


WINDOW_Y, WINDOW_Z0 = (-12.0, 16.0), 72.0
WINDOW_YC = (WINDOW_Y[0] + WINDOW_Y[1]) / 2


def window_top(z_top):
    return z_top - 16.0


def window_screws(z_top):
    return [(y, z) for y in (WINDOW_Y[0] - 6, WINDOW_Y[1] + 6) for z in (WINDOW_Z0 - 6, window_top(z_top) + 6)]


def window_plate(z_top):
    """Cover over the cable window with the cable gland."""
    x1 = P.POD_X[1]
    s = box(x1, x1 + P.WINDOW_PLATE_T, WINDOW_Y[0] - 11, WINDOW_Y[1] + 11, WINDOW_Z0 - 11, window_top(z_top) + 11)
    zc = (WINDOW_Z0 + window_top(z_top)) / 2
    tools = [cylx(P.GLAND[1] / 2, x1 - 1, x1 + P.WINDOW_PLATE_T + 1, WINDOW_YC, zc)]
    tools += [cylx(1.7, x1 - 1, x1 + P.WINDOW_PLATE_T + 1, y, z) for y, z in window_screws(z_top)]
    return cut_all(s, tools), zc


def gland(zc):
    _, m, dk, l_out = P.GLAND
    x1 = P.POD_X[1] + P.WINDOW_PLATE_T
    s = cylx(m / 2, x1 - P.WINDOW_PLATE_T - 6, x1)                                  # thread + lock nut inside
    s = s.fuse(cylx(dk / 2, x1, x1 + 6))                                           # hex body (as cylinder)
    s = s.fuse(cylx(dk / 2 - 2, x1 + 6, x1 + l_out))                                # dome nut
    s = s.cut(cylx(4.0, x1 - 20, x1 + l_out + 1))                                   # cable bore
    s.translate(V(0, WINDOW_YC, zc))
    return s


def rack(rack_shape, side, shift=0.0):
    """Right jaw rack at -Y with teeth to +Y, left at +Y with teeth to -Y."""
    s = chamfer_end_faces(rack_shape.copy(), P.TOOTH_CHAMFER)               # tooth ends broken (feedback Probst)
    bb = s.BoundBox
    probe = box(bb.XMax - 0.3, bb.XMax, bb.YMin, bb.YMax, bb.ZMin, bb.ZMax)
    tips_plus_x = s.common(probe).Volume < 0.5 * probe.Volume
    s.rotate(V(0, 0, 0), V(0, 0, 1), -90 if tips_plus_x == (side < 0) else 90)
    bb = s.BoundBox
    pitch = P.PINION_D / 2 + P.BACKLASH_SHIFT - P.MODUL
    dy = (pitch - bb.YMin) if side < 0 else (-pitch - bb.YMax)
    dx = P.RACK_SPAN[side][1] - bb.XMax + shift          # shift: tooth phase found by build.phase_pinion
    s.translate(V(dx, dy, P.RACK_Z0 - bb.ZMin))
    px, py = rack_pin(side)
    tools = [cylz(1.25, P.RACK_Z0 - 1, P.RACK_Z0 + 7, hx, hy) for hx, hy in rack_screws(side)]   # M3 tapped
    tools.append(cylz(1.5, P.RACK_Z0 - 1, P.RACK_Z0 + 6, px, py))                                # pin, reamed at assembly
    return cut_all(s, tools)


def rack_dowel(side):
    px, py = rack_pin(side)
    z0 = P.SLIDE_Z_TOP - P.SLIDE_T
    return cylz(1.5, z0, z0 + 14.0, px, py)


def thread_insert(x, y, z0, length):
    """HELICOIL plus M5 (wire thread insert, DIN 8140) as a sleeve between the tapped hole and the screw core."""
    return cylz(2.59, z0, z0 + length, x, y).cut(cylz(2.15, z0 - 1, z0 + length + 1, x, y))


BRUSH_X0, BRUSH_BODY, BRUSH_H, BRUSH_L = 69.0, 8.0, 6.0, 42.0      # aluminium holder 8 x 6 [assumed], cut to 42


def brush_strip(side):
    """Strip brush under the cover at the outer end of each holder slot: 10 mm PA bristles point at the holder and
    close the opening it leaves on its 10 mm of travel."""
    z1 = P.POCKET_Z - P.COVER_T
    body = box(side * BRUSH_X0, side * (BRUSH_X0 + BRUSH_BODY), -BRUSH_L / 2, BRUSH_L / 2, z1 - BRUSH_H, z1)
    hair = box(side * (BRUSH_X0 - 10.0), side * BRUSH_X0, -BRUSH_L / 2, BRUSH_L / 2, z1 - 3.0, z1 - 1.0)
    return body.fuse(hair)
