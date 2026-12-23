"""Demo sequence shared by the headless check and the FreeCAD play macro."""
import gripper_params as P   # callers put 02_CAD_Body on sys.path

LIFT = 60.0
OPEN = 10.0                         # set from gripper_params.D_OPEN by the callers
# (time s, opening travel d mm, gripper z offset mm)
KEYS = [(0.0, "o", LIFT), (0.8, "o", LIFT), (1.8, "o", 0), (2.4, 2, 0), (2.8, 2, 0), (3.8, 2, LIFT),
        (4.6, 2, LIFT), (5.6, 2, 0), (6.0, 2, 0), (6.6, "o", 0), (7.6, "o", LIFT), (8.2, "o", LIFT)]
DURATION = KEYS[-1][0]


def _ease(u):
    return u * u * (3 - 2 * u)


def state(t, d_grip, d_open=None):
    """-> (d, gripper_z, part_z). The part rides along only while the jaws hold it."""
    t = t % DURATION
    o = OPEN if d_open is None else d_open
    keys = [(k, o if d == "o" else d, z) for k, d, z in KEYS]
    for (t0, d0, z0), (t1, d1, z1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = _ease((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            d, z = d0 + (d1 - d0) * u, z0 + (z1 - z0) * u
            return d, z, (z if d <= d_grip + 1e-6 else 0.0)
    return o, KEYS[-1][2], 0.0


# Assembly steps (CAD_PLAN.md section 8); index 0 is the housing as the base. Screws as in the model.
STEP_TEXT = [
    "housing as the base",
    "rail against the reference edge, 5 x M3x8",
    "drive bracket with gearbox (4 x M4x12), motor, brake, encoder and bevel pinion; bracket 4 x M5x10 from the top",
    "pinion shaft with two 608 bearings (upper one fixed by DIN 471/472), shim, bevel wheel with key and M4x4 set screw",
    "hood over the drive, 4 x M5x12 (DIN 7984) from below, heads flush",
    "carriages, slides (4 x M3x8 each), racks (2 x M3x10 in slots, align, dowel 3x14)",
    "jaw holders on dowels, 2 x M5x30 each",
    "bottom cover, 4 x M5x12 countersunk",
    "jaws onto the dowels, thumb screw in by hand; pad plates 2 x M5x6 in the counterbores",
    "window plate with cable gland, 4 x M5x8 countersunk",
    "adapter on the robot; gripper onto it with 4 x M5x16 countersunk from the top",
]


# Exploded view: (assembly step from CAD_PLAN.md section 8, offset at full explosion), s = side (-1 left, +1 right).
def explode_rules(s):
    return [
        ("Screw_ISO10642-M5x16_Adapter", 10, (0, 0, 230)), ("Insert_HELICOIL_M5x1.5d", 10, (0, 0, 160)),
        ("Screw_ISO4762-M6x10_Flange", 10, (0, 0, 215)), ("Dowel_ISO8734-6x14_Flange", 10, (0, 0, 215)), ("Adapter_ISO9409", 10, (0, 0, 190)),
        ("Screw_ISO10642-M5x8_Window", 9, (0, 80 * P.CABLE_SIDE, 0)), ("Cable_Gland", 9, (0, 65 * P.CABLE_SIDE, 65)), ("Window_Plate", 9, (0, 50 * P.CABLE_SIDE, 0)),
        ("Screw_DIN7984-M5x12_Hood", 4, (0, 0, -60)), ("Plug_", 4, (0, 0, 165)), ("Seal_", 4, (0, 0, 155)), ("Hood", 4, (0, 0, 140)),
        ("Screw_ISO4762-M4x12_Gearbox", 2, (-40, 0, 60)), ("Screw_ISO4762-M5x10_Bracket", 2, (0, 0, 95)), ("Insert_HELICOIL_M5x1d", 2, (0, 0, 10)), ("Setscrew_ISO4029-M4x4_Pinion", 2, (0, 0, 85)),
        ("Screw_ISO10642-M3x6_Brake", 2, (0, 0, 85)), ("Screw_DIN7984-M5x12_Encoder", 2, (0, 0, 85)), ("Bracket", 2, (0, 0, 70)),
        ("Bevel_Pinion", 2, (0, 0, 85)), ("Setscrew_ISO4029-M4x4_Wheel", 3, (-25, 0, 40)), ("Bevel_Wheel", 3, (0, 0, 40)),
        ("Key_", 3, (20, 0, 45)), ("Shim_", 3, (0, 0, 32)), ("Circlip_DIN472", 3, (0, 0, 28)), ("Circlip_DIN471", 3, (0, 0, -45)),
        ("Bearing_608_upper", 3, (0, 0, 25)), ("Bearing_608_lower", 3, (0, 0, -30)), ("Pinion_Shaft", 3, (0, 0, -60)),
        ("Screw_ISO4762-M5x6_Pad", 8, (45 * s, 0, -200)),
        ("PadPlate_", 8, (-10 * s, 0, -235)), ("Pad_", 8, (-10 * s, 0, -235)), ("Jaw_", 8, (12 * s, 0, -200)),
        ("Screw_ISO10642-M5x12_Cover", 7, (0, 0, -175)), ("Cover", 7, (0, 0, -140)),
        ("Thumbscrew_", 6, (40 * s, 0, -120)), ("Dowel_ISO8734-4x12", 6, (-15 * s, 0, -120)),
        ("Brush_Strip", 7, (0, 0, -140)), ("Screw_ISO4762-M5x30_Holder", 6, (0, 0, -150)), ("Holder_", 6, (0, 0, -120)),
        ("Screw_ISO4762-M3x8_Carriage", 5, (0, 0, -115)), ("Screw_ISO4762-M3x10_Rack", 5, (0, 0, -115)),
        ("Dowel_ISO8734-3x14_Rack", 5, (0, 0, -115)), ("Slide_", 5, (0, 0, -90)), ("Carriage_", 5, (0, 0, -55)),
        ("Rack_", 5, (0, 0, -55)),
        ("Gearbox", 2, (0, 0, 85)), ("Motor", 2, (0, 0, 85)), ("Brake", 2, (0, 0, 85)), ("Encoder", 2, (0, 0, 85)),
        ("Screw_ISO4762-M3x8_Rail", 1, (0, 0, -60)), ("Rail", 1, (0, 0, -35)),
    ]


def explode(name, side):
    """-> (step, (dx, dy, dz)) for a part name; FreeCAD turns "-" into "_" in labels, so compare normalised."""
    n = name.replace("-", "_")
    for prefix, step, off in explode_rules(side):
        if n.startswith(prefix.replace("-", "_")):
            return step, off
    return 0, (0, 0, 0)
