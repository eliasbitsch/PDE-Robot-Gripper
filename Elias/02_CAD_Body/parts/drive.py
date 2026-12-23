"""Lying drive: bevel gear pair over an offset pinion shaft, hood with the robot adapter on top."""
import math

import Part
from FreeCAD import Vector as V

import gripper_params as P
from parts.fasteners import hex_socket
from parts.core import box, cylz, cylx, cut_all, rounded_box, chamfer_z_edges, fillet_concave, chamfer_end_faces

XP, ZA = P.PINION_X, P.DRIVE_Z
SEAL_T = 1.0                    # DIN 7603 A 8 x 12 x 1


def bevel_gears(doc):
    from freecad.gears.bevelgear import BevelGear
    g = doc.addObject("Part::FeaturePython", "_bevel_gen")
    BevelGear(g)
    g.num_teeth, g.module, g.height, g.pitch_angle = P.BEVEL_Z, P.BEVEL_M, P.BEVEL_B, 45
    doc.recompute()
    s = g.Shape.copy()
    doc.removeObject(g.Name)
    return s                      # base (large end) at z = 0, apex at z = d/2 for 45 deg


def bearing(x, y, z0):
    """DIN 625 608-2Z, 8 x 22 x 7: rings, 7 balls, two shields (inner dimensions typical, not from a data sheet)."""
    d, D, b = P.BEARING
    ri, ro, rp, rb = 6.05, 9.3, 7.5, 1.984          # shoulder radii, pitch radius, ball radius (5/32 in)
    inner = cylz(ri, z0, z0 + b, x, y).cut(cylz(d / 2, z0 - 1, z0 + b + 1, x, y))
    outer = cylz(D / 2, z0, z0 + b, x, y).cut(cylz(ro, z0 - 1, z0 + b + 1, x, y))
    race = Part.makeTorus(rp, rb + 0.02, V(x, y, z0 + b / 2), V(0, 0, 1))
    balls = [Part.makeSphere(rb, V(x + rp * math.cos(2 * math.pi * i / 7), y + rp * math.sin(2 * math.pi * i / 7), z0 + b / 2)) for i in range(7)]
    shields = [cylz(ro, z, z + 0.3, x, y).cut(cylz(ri + 0.2, z - 1, z + 1, x, y)) for z in (z0 + 0.4, z0 + b - 0.7)]
    return Part.makeCompound([inner.cut(race), outer.cut(race), *balls, *shields])


def pinion_shaft(gear_shape):
    """Pinion and shaft in one piece (own part), teeth below the plate, shaft up to the bevel wheel."""
    s = chamfer_end_faces(gear_shape.copy(), P.TOOTH_CHAMFER)               # tooth ends broken (feedback Probst)
    s.translate(V(XP, 0, P.PINION_Z0 - s.BoundBox.ZMin))
    top = P.SHAFT_TOP if P.DRIVE == "electric" else P.BOSS_TOP - 0.5        # pneumatic: only the synchronising pinion
    s = s.fuse(cylz(P.BEARING[0] / 2, P.PINION_Z0 + P.PINION_B - 0.1, top, XP, 0))
    s = s.fuse(cylz(P.COLLAR_D / 2, P.PINION_Z0 + P.PINION_B - 0.1, P.BEARING_LOWER_Z, XP, 0))   # collar under the lower inner ring
    z471 = P.BEARING_UPPER_Z - 0.85
    s = s.cut(cylz(P.BEARING[0] / 2 + 1, z471 - 0.05, z471 + 0.85, XP, 0).cut(cylz(3.8, z471 - 1, z471 + 2, XP, 0)))  # DIN 471 groove
    if P.DRIVE == "electric":
        k0, k1 = key_z()
        s = s.cut(box(XP + P.BEARING[0] / 2 - P.KEY_T1, XP + P.BEARING[0] / 2 + 1, -P.KEY_B / 2, P.KEY_B / 2, k0, k1))   # keyway
    return s.removeSplitter()


def hub_z0():
    return P.BEARING_UPPER_Z + P.BEARING[2] + P.SHIM_T


def key_z():
    return hub_z0() + 0.5, hub_z0() + 0.5 + P.KEY_L


def key():
    """DIN 6885 A 2x2x12 in the shaft (t1 = 1.2) and the wheel hub (t2 = 1.0)."""
    k0, k1 = key_z()
    x0 = XP + P.BEARING[0] / 2 - P.KEY_T1 + 0.05
    return box(x0, x0 + P.KEY_H, -P.KEY_B / 2, P.KEY_B / 2, k0, k1)


def shim():
    """DIN 988 8 x 14 x SHIM_T between the upper inner ring and the wheel hub."""
    z0 = P.BEARING_UPPER_Z + P.BEARING[2]
    return cylz(7.0, z0, z0 + P.SHIM_T, XP, 0).cut(cylz(P.BEARING[0] / 2 + 0.05, z0 - 1, z0 + 1, XP, 0))


def circlip_shaft():
    """DIN 471 8 x 0.8 under the upper inner ring (fixed bearing)."""
    z1 = P.BEARING_UPPER_Z - 0.05
    return cylz(5.9, z1 - 0.8, z1, XP, 0).cut(cylz(3.85, z1 - 2, z1 + 1, XP, 0))


def circlip_bore():
    """DIN 472 22 x 1 above the upper outer ring (fixed bearing)."""
    z0 = P.BEARING_UPPER_Z + P.BEARING[2] + 0.15
    return cylz(11.45, z0, z0 + 1.0, XP, 0).cut(cylz(9.4, z0 - 1, z0 + 2, XP, 0))


def wheel(bev):
    """Bevel wheel on the pinion shaft: large end down, apex on the drive axis."""
    s = bev.copy()
    s.translate(V(XP, 0, ZA - P.BEVEL_Z * P.BEVEL_M / 2 + P.BEVEL_WHEEL_DZ))
    z_hub = hub_z0()
    s = s.fuse(cylz(P.BEVEL_HUB_D / 2, z_hub, ZA - P.BEVEL_Z * P.BEVEL_M / 2 + 0.1, XP, 0))
    s = s.cut(cylz(P.BEARING[0] / 2, z_hub - 1, ZA + 1, XP, 0))
    s = s.cut(box(XP + P.BEARING[0] / 2 - 1, XP + P.BEARING[0] / 2 + P.KEY_T2, -P.KEY_B / 2, P.KEY_B / 2, z_hub - 1, ZA + 1))   # keyway
    s = s.cut(cylx(1.65, XP - P.BEVEL_HUB_D / 2 - 1, XP - P.BEARING[0] / 2 + 0.5, 0, z_hub + 3))   # M4 set screw, axial only
    return s.removeSplitter()


def bevel_pinion(bev):
    """Bevel pinion on the gearbox shaft: axis along X, apex at the pinion shaft axis."""
    r = P.BEVEL_Z * P.BEVEL_M / 2
    s = bev.copy()
    s = s.fuse(cylz(P.BEVEL_HUB_D / 2, -P.BEVEL_HUB_L, 0.1))
    s = s.cut(cylz(P.BEARING[0] / 2, -P.BEVEL_HUB_L - 1, r + 1))
    # keyway for the key of the GP42-S1 SRS shaft: torque by the key, the set screw only holds it axially
    s = s.cut(box(-P.BEARING[0] / 2 - P.KEY_T2, -P.BEARING[0] / 2 + 1, -P.KEY_B / 2, P.KEY_B / 2, -P.BEVEL_HUB_L - 1, r + 1))
    s = s.cut(Part.makeCylinder(1.65, P.BEVEL_HUB_D / 2 + 1, V(0, 0, -P.BEVEL_HUB_L / 2), V(1, 0, 0)))  # M4 set screw (local +x = up)
    s.rotate(V(0, 0, 0), V(0, 1, 0), -90)        # local z -> global -X, local x -> global +Z
    s.translate(V(XP + r, 0, ZA))
    return s.removeSplitter()


def pinion_setscrew():
    """ISO 4029 M4x4 in the bevel pinion hub, in the pinion's frame as built by bevel_pinion()."""
    from parts import fasteners as F
    r = P.BEVEL_Z * P.BEVEL_M / 2
    s = F.iso4029_x(4, 4, P.BEVEL_HUB_D / 2, 0, -P.BEVEL_HUB_L / 2, -1)
    s.rotate(V(0, 0, 0), V(0, 1, 0), -90)
    s.translate(V(XP + r, 0, ZA))
    return s


def gearbox_flange_x():
    return XP + 5.0 + P.GEAR_SHAFT_L    # shaft end 5 mm from the pinion shaft axis, inside the m 1.5 bevel pinion's bore


def bracket_screws():  # M5 into HELICOIL M5 x 1 d
    return [(x, y) for x in (-41.0, -10.0) for y in (-P.BRACKET_FOOT_Y, P.BRACKET_FOOT_Y)]   # -41: 1.5 mm to the wall fillet


def gearbox_screws():
    r = 18.0
    return [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]   # (y, z - ZA)


def bracket():
    """Drive bracket: wall carries the gearbox output flange, two feet screwed to the top plate."""
    xf = gearbox_flange_x()
    w0, w1 = xf - P.BRACKET_T, xf
    hw = P.BRACKET_FOOT_W / 2
    s = box(w0, w1, -P.BRACKET_FOOT_Y - hw, P.BRACKET_FOOT_Y + hw, P.PLATE_T, ZA + 22)
    for sg in (-1, 1):
        s = s.fuse(box(-46, 0, sg * (P.BRACKET_FOOT_Y - hw), sg * (P.BRACKET_FOOT_Y + hw), P.PLATE_T, P.PLATE_T + P.BRACKET_FOOT_H))
        # rib from the wall down onto each foot, beside the gearbox (feedback Probst: motor mount too thin)
        rib = Part.makePolygon([V(w1 - 0.1, 0, P.PLATE_T + P.BRACKET_FOOT_H - 0.1), V(w1 - 0.1, 0, P.BRACKET_RIB_TOP),
                                V(w1 + P.BRACKET_RIB_L, 0, P.PLATE_T + P.BRACKET_FOOT_H - 0.1),
                                V(w1 - 0.1, 0, P.PLATE_T + P.BRACKET_FOOT_H - 0.1)])
        rib = Part.Face(rib).extrude(V(0, P.BRACKET_FOOT_W, 0))
        rib.translate(V(0, sg * P.BRACKET_FOOT_Y - P.BRACKET_FOOT_W / 2, 0))
        s = s.fuse(rib)
    s = s.removeSplitter()
    s = fillet_concave(s, P.FILLET_R)                                      # wall to feet and ribs
    tools = [cylx(8.0, w0 - 1, w1 + 1, 0, ZA)]                                         # shaft + seal ring
    for y, dz in gearbox_screws():
        tools += [cylx(2.25, w0 - 1, w1 + 1, y, ZA + dz), cylx(3.75, w0 - 1, w0 + 4, y, ZA + dz)]
    tools += [cylz(2.75, P.PLATE_T - 1, P.PLATE_T + P.BRACKET_FOOT_H + 1, x, y) for x, y in bracket_screws()]   # M5 clearance
    return cut_all(s, tools)


def hood_screws():
    return [(sx * P.HOOD_SCREW_X, y) for sx in (-1, 1) for y in P.HOOD_SCREW_Y]


def lube_port():
    """Grease port in the hood top straight above the bevel mesh (wheel on the shaft at XP, pinion towards +X)."""
    return XP + P.BEVEL_Z * P.BEVEL_M / 2 * 0.70, 0.0      # collar 0.5 mm clear of the adapter seat


def lube_plug():
    """DIN 908 M8x1 screw plug with sealing ring: grease for the bevel pair goes in here (feedback Probst)."""
    m, dk, k, l = P.LUBE_PLUG
    lx, ly = lube_port()
    top = P.HOOD_TOP
    top += SEAL_T                                                  # the collar sits on the sealing ring
    s = cylz(m / 2, top - l, top, lx, ly).fuse(cylz(dk / 2, top, top + k, lx, ly)).removeSplitter()
    return s.cut(hex_socket(4.0, 5.0, V(lx, ly, top + k), V(0, 0, -1)))


def lube_seal():
    """DIN 7603 A 8 x 12 x 1, copper, under the plug collar."""
    lx, ly = lube_port()
    return cylz(6.0, P.HOOD_TOP, P.HOOD_TOP + SEAL_T, lx, ly).cut(cylz(4.05, P.HOOD_TOP - 1, P.HOOD_TOP + 2, lx, ly))


WIN_X, WIN_Z = (30.0, 60.0), (30.0, 48.0)


def window_screws():
    return [(x, z) for x in (WIN_X[0] - 7, WIN_X[1] + 7) for z in (WIN_Z[0] - 7, WIN_Z[1] + 7)]


def hood():
    """Flat hood over the drive, milled from the solid; a seat ring on top carries the robot adapter."""
    hx, y0, hy = P.HOUSING_X / 2, -P.HOOD_Y, P.HOOD_Y
    top = P.HOOD_TOP
    s = rounded_box(-hx, hx, y0, hy, P.PLATE_T, top, P.HOOD_R)
    s = chamfer_z_edges(s, top, P.EDGE_CHAMFER)
    s = s.fuse(cylz(P.ADAPTER_D / 2, top - 0.1, top + P.HOOD_SEAT))
    s = s.cut(rounded_box(-hx + P.HOOD_WALL, hx - P.HOOD_WALL, y0 + P.HOOD_WALL, hy - P.HOOD_WALL,
                          P.PLATE_T - 1, top - P.HOOD_TOP_T, P.HOOD_R - P.HOOD_WALL))
    for x, y in hood_screws():
        s = s.fuse(cylz(5.0, P.PLATE_T, P.PLATE_T + 13.5, x, y))   # 2.5 mm above the blind M5 thread
    lx, ly = lube_port()
    s = s.fuse(cylz(P.LUBE_PLUG[1] / 2, top - P.LUBE_PLUG[3], top - P.HOOD_TOP_T + 0.1, lx, ly))   # boss: full thread length
    c = P.CABLE_SIDE
    for x, z in window_screws():                                   # bosses: M5 gets 5.5 mm of thread (deeper hits the hood screw bosses)
        s = s.fuse(Part.makeCylinder(4.6, 2.5, V(x, c * (hy - P.HOOD_WALL - 2.0), z), V(0, c, 0)))
    s = s.removeSplitter()
    seat = top + P.HOOD_SEAT
    tools = [cylz(P.LID_HOLE_D / 2, top - P.HOOD_TOP_T - 1, seat + 1)]
    r = P.ADAPTER_SCREW_PCD / 2
    tools += [cylz(2.6, top - P.HOOD_TOP_T - 1, seat + 1, r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]   # HELICOIL M5 x 1.5 d (STI 5.2), through
    tools += [cylz(2.1, P.PLATE_T - 1, P.PLATE_T + 11, x, y) for x, y in hood_screws()]           # M5 tapped from below
    tools.append(cylz(3.5, top - P.LUBE_PLUG[3] - 1, top + 1, lx, ly))                             # M8x1 (drill 7) grease port
    tools.append(box(WIN_X[0], WIN_X[1], c * (hy - P.HOOD_WALL - 1), c * (hy + 1), WIN_Z[0], WIN_Z[1]))
    tools += [Part.makeCylinder(2.1, P.HOOD_WALL + 3, V(x, c * (hy - P.HOOD_WALL - 2.5), z), V(0, c, 0)) for x, z in window_screws()]
    return cut_all(s, tools).removeSplitter()


def gland_axis():
    """Point on the outer face of the window plate and direction of the 45 deg gland axis."""
    return V(sum(WIN_X) / 2, P.CABLE_SIDE * (P.HOOD_Y + P.WINDOW_PLATE_T), P.GLAND_Z), V(*P.GLAND_DIR)


def window_plate():
    """Cover of the cable window, milled in one piece with the 45 deg boss for the gland (M16x1.5)."""
    hy, c = P.HOOD_Y, P.CABLE_SIDE
    s = box(WIN_X[0] - 14, WIN_X[1] + 14, c * hy, c * (hy + P.WINDOW_PLATE_T), WIN_Z[0] - 14, WIN_Z[1] + 14)
    p, a = gland_axis()
    d, l = P.GLAND_BOSS
    boss = Part.makeCylinder(d / 2, l + 30, p - a * 30, a)
    s = s.fuse(boss.common(box(-200, 200, c * (hy + 0.5), c * 200, -100, 200))).removeSplitter()
    tools = [Part.makeCylinder(P.GLAND[1] / 2, P.GLAND_THREAD_L + 3, p + a * (l - P.GLAND_THREAD_L - 2), a),
             Part.makeCylinder(7.25, 60, p - a * 30, a)]                                        # core drill, through
    tools += [Part.makeCylinder(2.75, 10, V(x, c * (hy - 1), z), V(0, c, 0)) for x, z in window_screws()]
    tools += [Part.makeCone(5.6, 2.75, 2.85, V(x, c * (hy + P.WINDOW_PLATE_T + 0.01), z), V(0, -c, 0)) for x, z in window_screws()]   # ISO 10642 M5, flush
    return cut_all(s, tools)


def gland():
    _, m, dk, l_out = P.GLAND
    p, a = gland_axis()
    p = p + a * P.GLAND_BOSS[1]                                                                   # seat on the boss
    sw = dk * math.sqrt(3) / 2
    s = Part.makeCylinder(m / 2, P.GLAND_THREAD_L, p - a * P.GLAND_THREAD_L, a)
    s = s.fuse(hex_socket(sw, 5.0, p, a))                                                         # body hexagon
    s = s.fuse(Part.makeCylinder(m / 2 + 0.5, 3.0, p + a * 5, a))
    s = s.fuse(hex_socket(sw, 9.0, p + a * 7, a))                                                 # dome nut
    s = s.fuse(Part.makeCone(sw / 2, 6.5, l_out - 16, p + a * 16, a))
    return s.cut(Part.makeCylinder(P.CABLE_D / 2 + 0.05, 60, p - a * 25, a)).removeSplitter()


def brake_x0():
    """Motor rear face: gearbox 21 + 23.7, motor 5.5 + 24.5 behind the gearbox output flange (STEP files)."""
    return gearbox_flange_x() + 21.0 + 23.7 + 5.5 + 24.5


def brake_adapter():
    """Plate between the motor's rear face (case screws on a 31 mm square, 3 mm longer) and the brake (3 x M3, PCD 27)."""
    x0, x1 = brake_x0(), brake_x0() + P.BRAKE_ADAPTER_T
    s = box(x0, x1, -21, 21, ZA - 21, ZA + 21)
    s = s.makeChamfer(2.5, [e for e in s.Edges if e.BoundBox.XLength > 1])
    tools = [cylx(4.8, x0 - 1, x1 + 1, 0, ZA)]
    tools += [cylx(1.6, x0 - 1, x1 + 1, sy * 15.5, ZA + sz * 15.5) for sy in (-1, 1) for sz in (-1, 1)]
    for y, z in P.BRAKE_HOLES:                                        # ISO 10642 M3 from the motor side
        tools += [cylx(1.7, x0 - 1, x1 + 1, y, ZA + z), Part.makeCone(3.6, 2.0, 1.95, V(x0 - 0.01, y, ZA + z), V(1, 0, 0))]
    return cut_all(s, tools)


def encoder_x0():
    return brake_x0() + P.BRAKE_ADAPTER_T + P.BRAKE_L + 1.0           # 1 mm off the turning armature


def encoder_support_screws():
    c = P.CABLE_SIDE
    return [(encoder_x0() + 7.0, c * 10.0), (encoder_x0() + 7.0, c * 23.0)]


def encoder():
    """Nanotec NME2 with closed cover, rebuilt from the data sheet: 38 x 46, 16 high, end R19 around the shaft,
    connector (Molex CLIK-Mate, 7 poles) in the flat end towards the cable window."""
    x0, c = encoder_x0(), P.CABLE_SIDE
    s = cylx(19.0, x0, x0 + 16.0, 0, ZA).fuse(box(x0, x0 + 16.0, 0, c * 27.0, ZA - 19.0, ZA + 19.0)).removeSplitter()
    s = s.makeFillet(1.0, [e for e in s.Edges if abs(e.BoundBox.XMin - (x0 + 16.0)) < 1e-6 and e.BoundBox.XLength < 1e-6])
    s = s.cut(cylx(3.0, x0 - 1, x0 + 14.0, 0, ZA))                    # hub on the d5 shaft
    s = s.cut(box(x0 + 2.0, x0 + 8.0, c * 21.0, c * 28.0, ZA - 7.0, ZA + 7.0))
    return s.fuse(box(x0 + 2.5, x0 + 7.0, c * 20.9, c * 26.0, ZA - 6.0, ZA + 6.0)).removeSplitter()


def encoder_support():
    """Block under the flat side of the encoder housing: the encoder must not hang on the brake's turning armature."""
    c, (xs, _) = P.CABLE_SIDE, encoder_support_screws()[0]
    s = box(xs - 7.0, xs + 7.0, c * 4.0, c * 29.0, P.PLATE_T, ZA - 19.0)
    return cut_all(s, [cylz(2.1, P.PLATE_T - 1, ZA - 18.0, x, y) for x, y in encoder_support_screws()])   # M5 tapped
