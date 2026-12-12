# CAD Plan - 2-finger rack-and-pinion gripper

Status: 10 Nov 2026, proposal. Replaces "Onshape is the leading CAD model" in PLAN.md § 2.

## 1. Decisions

| # | Topic | Decision | Why |
|---|---|---|---|
| D1 | CAD tool | **FreeCAD 1.1, built by Python scripts** (headless `freecadcmd`) | The assignment does not prescribe a tool. Scripts read one parameter file, so a change in sizing is one edit plus a rebuild. STEP is the exchange format to Onshape/Viktoriia. |
| D2 | Mechanism | **One pinion, two opposed racks, one jaw per rack** (half of the Cartesian Hand) | Parallel jaws, constant jaw force over the stroke, one gear mesh to prove. |
| D3 | Standard parts | **Standard or catalogue part wherever one exists**, from large, well-known (preferably German) manufacturers, metric; own parts only where the geometry is specific to part B or to our layout | Shorter BOM, ratings come from datasheets instead of own proofs, cheaper to justify. |
| D4 | Guide | **Miniature ball rail size 12, one rail, two carriages** (Bosch Rexroth: carriage SLS long **R0444 213 01**, rail **R0445 203 31**, L = 125), carriages hang under the base plate, rail aligned to a straightedge; C0 = 5630 N, Mt0 = 33.5 N·m, ML0 = 29.2 N·m (catalogue R999001206). V2 § 6: S0 = 8.4 at the 44.5 N setpoint, 7.5 at the calibrated setpoint +5 % with the e-stop, 5.7 at full current plus e-stop (size 9 gave 2.5 ... 3.7). **Hanging arrangement (review 1.9):** Rexroth asks S0 ≥ 12 for overhead arrangements (R999001206 p. 9) because a failed carriage drops the load. Here the slide hangs 2 mm above the bottom cover and is wider than the holder slot: a slide that loses its carriage rests on the cover (≈ 2800 ... 3300 mm²) and its rack stays 7 of 10 mm in mesh - nothing falls out. With this catch the "normal design" row S0 5 ... 8 applies (V2 § 6a); SLS 15 would be needed for ≥ 12. The catch is checked in every build (`carriage_loss_check`) | Catalogue part with rated static moments; changed from size 9 back to size 12 for the tilting moment of the long jaw. One shared rail keeps both jaws parallel by construction. |
| D5 | Gear | **m = 1, pinion z = 20 (d = 20 mm), steel racks, both catalogue** | z = 20 is above the undercut limit (17), no profile shift. Stroke 10 mm per jaw (D_OPEN) = 57° pinion rotation. Pinion torque at the 44.5 N setpoint: 2 · 44.5 N · 10 mm = **0.89 N·m** (first estimate: 14 mm / 80° / 14.3 N / 0.29 N·m, superseded). |
| D6 | Drive | **Lying drive under a flat hood** (variant 4, decided 10 Nov 2026): Nanotec ST4118S1404-B + GP42-S1-7-SR + brake (BRAKE-BKE-0,4-5,0 since 21 Nov, before BWA-0,35-5) along X; a 1:1 bevel pair (KHK SMSG1.5-20 R/L since 21 Nov, ground spiral teeth, m = 1.5, z = 20) turns it onto a pinion shaft (own part, two DIN 625 608-2Z) at x = -56. Racks of 35 and 14 teeth keep jaws, hood and flange centred because both racks always run at the same speed in opposite directions. | Stem 63 mm instead of 124 mm, flange to grip centre 148 mm instead of 208 mm, nothing overhangs; COG 3 mm off the flange axis. GPLE22 rejected: 20 N permissible shaft load against ≈ 30 N from the bevel pinion. Static torque at the pinion 1.27 N·m (63.6 N per jaw), brake 2.83 N·m. |
| D7 | Jaw quick change | **2 dowel pins ISO 8734 + 1 knurled thumb screw DIN 653 M5x20 per jaw** in the holder | The assignment requires quick-change jaws ("Greiferzangen ... mit einem Schnellwechselsystem"), not a tool changer. Pins locate, the thumb screw holds the jaw on them in the pull-off direction, turned by hand. Until 23 Nov a GN 617 indexing plunger: it lay along the dowel axis and did not stop the jaw sliding off when the gripper opens (review). |
| D8 | Robot interface | **Round adapter Ø76 to ISO 9409-1-40-4-M6** (ABB IRB 1300-7/1.4), fixed to the motor housing lid from the top with 4 × ISO 10642 M4 on PCD 62 | Prescribed by the robot; screw heads stay reachable outside the robot flange. |
| D9 | Visuals | **Blender** (glTF from FreeCAD) for materials, renders and the open/close animation | FreeCAD has no proper material rendering. Same parameters drive the Blender rig. |
| D10 | Animation | Kinematic check in the **FreeCAD Assembly workbench** (rack-pinion joint + "Create Simulation"); the **presentation animation in Blender**; the cell sequence stays in **MuJoCo** | FreeCAD proves the kinematics are right, Blender makes it look good, MuJoCo proves the cell. |
| D11 | Motor control | **Closed-loop stepper with an external controller** (e.g. Nanotec CL3-E in the cabinet): ST4118 + encoder + brake + GP42 stay in the hood (decided 15 Nov 2026, replaces the Plug & Drive idea of 12 Nov) | Grip force set by motor current, "part gripped / nothing gripped" from current and following error, no lost steps, fieldbus to the robot. A Plug & Drive (PD2-C/PD2-E) fits only without brake: its only brake (BCD42, front-mounted) adds 45.5 mm and the chain would end at x ≈ 132 against 79 inside the hood. Holding on power failure wins; cost: a thicker cable (motor, encoder, brake) through the dress pack. Encoder type and the extra motor length are still open (open point 2). |

## 2. Parts list (target BOM)

Own parts (milled, drawn):

| Part | Material | Note |
|---|---|---|
| Housing / base plate | EN AW-6082 T6, anodised | carries rail, motor, flange adapter |
| Flange adapter | EN AW-6082 T6 | ISO 9409-1-40-4-M6 pattern + centring (ABB IRB 1300) |
| Carriage plate x2 | EN AW-6082 T6 | sits on MGN carriage, carries rack and jaw interface (pins + thumb screw) |
| Jaw x2 | **EN AW-7075 T6** | the part under FEM; contour matched to part B |
| Pad plate x2 (bought, rubber-metal) | steel 3 mm + vulcanised NBR 70 Shore A 3 mm (oil resistant) | sits in a 3 mm pocket in the jaw, 2 × ISO 4762 M3×8 + ISO 7089 washer from the back; replaced without glue. No catalogue standard part found (Ganter GN 351/352 are natural rubber and 10-20 mm tall), ordered from a rubber-metal supplier to our drawing |
| Cover | EN AW-6082 or sheet | keeps chips out of the mesh |

Standard / catalogue parts:

| Part | Standard / source |
|---|---|
| Miniature ball rail size 12 R0445 203 31 + 2 carriages SLS long R0444 213 01 | Bosch Rexroth |
| Rack m = 1, steel, 10 × 12 mm (pitch line 11 mm), cut to length x2 | Mädler |
| Pinion m = 1, z = 20, d = 20 mm, b = 10 mm, bored to the gearbox shaft | Mädler |
| Stepper ST4118S1404-B + gearbox GP42-S1-7-SR + permanent-magnet brake BRAKE-BKE-0,4-5,0 (adapter plate) | Nanotec (supplied assembled) |
| Cap screws | ISO 4762 |
| Washers | ISO 7089 |
| Dowel pins | ISO 8734 |
| Jaw retention | knurled thumb screw DIN 653 M5x20 |
| Set screw / clamping on pinion | ISO 4029 or clamping hub from catalogue |
| End stops (rubber buffer) | catalogue |

Vendor STEP files go into `vendor/` and are **gitignored** (the repo is public, vendor licences usually forbid redistribution). `vendor/SOURCES.md` lists where each file comes from so the build can be reproduced.

## 3. Script architecture

```
Elias/02_CAD_Body/
  CAD_PLAN.md          this file
  gripper_params.py    gripper geometry; imports part/cell values from shared params
  parts/               one module per own part -> returns Part.Shape, names every face group it exports
  std/                 standard parts: Fasteners workbench calls, vendor STEP loaders
  vendor/              downloaded catalogue STEP (gitignored)
  build.py             builds the assembly, runs the checks, writes out/
  out/                 FCStd, STEP per part + assembly, glTF, STL (generated, gitignored)
blender/
  render.py            imports glTF, assigns materials by part name, renders stills
  animate.py           open/close animation from the same stroke/angle parameters
```

Rules (from the build123d lessons, `pde-werkzeugkette-stolperfallen`):

- **One parameter source.** No number in a part module that is not in `gripper_params.py`.
- **Each part is its own named solid.** Never fuse parts across part boundaries; the BOM and the STEP depend on it.
- **Re-import the STEP after every build** and compare body count and volume with the model. What is in memory says nothing about what arrives in the file.
- **Parts that touch must overlap or be separate on purpose.** Zero-thickness contact does not fuse.
- Headless for build and checks. GUI only for screenshots and the Assembly simulation.

## 4. Checks that run on every build

1. Interference: pairwise `common()` volume of all parts = 0, at **open, grip and closed** positions
2. Stroke: jaws open ≥ part width + clearance (95 + 2 · 1.5 mm), close ≤ 70 mm minus margin, so the motor still presses at grip
3. Mesh: pinion pitch circle tangent to rack pitch line within 0.01 mm
4. Mass and centre of gravity of the gripper → feed back into payload check (E1) and `M_GREIFER`
5. STEP round trip: body count and volume match
6. Clearance to part B and to the buffer belt at the pick position (jaw tips above the belt)

## 5. Steps

| # | Step | Result | Done when |
|---|---|---|---|
| 0 | Setup | Fasteners + Gears workbenches installed, folder skeleton, `fc.sh` build runs empty | `build.py` writes an empty FCStd |
| 1 | Freeze inputs | Gear, rail, motor, jaw retention chosen with catalogue numbers; vendor STEP downloaded; jaw interface (carriage plate ↔ jaw) dimensioned in `params.py` | Viktoriia has seen the interface |
| 2 | Layout | 2 layouts (motor axis vertical beside flange vs. motor coaxial under flange with offset pinion) as boxes only, pick one | one layout picked, reason written down |
| 3 | Core | housing, rail, carriages, racks, pinion, motor, flange adapter | checks 1-3 pass |
| 4 | Jaws | carriage plates, quick change, jaws, pads | checks 1-6 pass |
| 5 | Assembly | FreeCAD Assembly with joints (fixed, slider x2, revolute, rack-pinion x2), simulation runs open → closed | screenshot of open / grip / closed |
| 6 | Exports | STEP per part + assembly, glTF, STL for FEM and MuJoCo | round trip passes |
| 7 | Blender | materials, stills, open/close animation | images and MP4 in `out/` |
| 8 | Handover | jaw STEP to FEM (E5), gripper STEP to cell (E7) and MuJoCo (E4), drawing start (E3) | - |

## 6. Timeline (to the interim report on Thu 3 Dec)

PLAN.md M2 "CAD closes" was due 1 Nov and is late; the FEM (M3) depends on the jaw geometry. Order is therefore jaw-first where it matters:

| Dates | Steps |
|---|---|
| 10-12 Nov | 0, 1 |
| 13-17 Nov | 2, 3 |
| 18-20 Nov | 4, 5 (jaw geometry frozen on 20 Nov → FEM can start) |
| 21-25 Nov | 6, FEM of the jaw (E5) against V4 |
| 26-28 Nov | 7, slides |
| 29 Nov - 2 Dec | buffer |
| **3 Dec** | interim report: concept, sizing, CAD, renders, first FEM |

December: drawing + BOM in TechDraw (E3), cell (E7), MuJoCo sequence (E4).

## 7. Open points

0. **Assumption, part position on the buffer belt:** part B arrives within about ±5 mm of its nominal position (the assignment does not say; a guide on the belt is assumed that leaves the part free to slide across the grip axis, no tight nest, so the centric jaws can centre it). The closing profile covers the tolerance (review 1.11): fast to 6 mm before the nominal part, then 20 mm/s, grip force after 0.37 s without overshoot, closing budget 0.4 s, cycle 4.48 s (`04_Simulation/closing_time.py`). The 10 mm stroke per jaw opens to 86 mm, 8 mm clearance per side over the 70 mm grip faces. Without redesign the stroke can grow to about 12.5 mm (carriage at the rail end, long rack still covering the pinion) if a larger tolerance is required.

1. **Placement orientation on the workpiece carrier** (PLAN § 8.2) - still the only point that can change the grip direction.

2. **D11 drive electronics (chosen 15 Nov 2026, to be confirmed against the CL4-E manual):**
   - Gripper: ST4118S1404-B with long B shaft, BRAKE-BKE-0,4-5,0 on a 3 mm adapter plate, NME2 incremental encoder (5 V)
     on its own bracket 1 mm behind the brake's turning armature; body 200 mm (192 mm with the BWA). Assumed
     (virtual design, datasheet gaps): adapter plate for the d33.5 hole circle, rear shaft long enough, zero backlash.
   - Cabinet: **Nanotec CL4-E-1-12** (12-58 V, 3 A rated / 6 A peak, encoder input, brake output, 4 DI / 2 DO,
     CANopen / Modbus RTU / USB, programmable in NanoJ). Supply 24 V, so the brake runs from the same rail.
   - Robot interface over plain 24 V I/O (no fieldbus option needed on the OmniCore): DI "close", DI "open" to the
     controller; DO "part gripped" (current limit reached and position inside the part window), DO "fault / nothing
     gripped" (closed end stop reached). A NanoJ program on the CL4-E runs the current-limited close move.
   - Cable: one shielded robot-rated hybrid cable (motor 4 + encoder 6 + brake 2 cores, about 8-9 mm), fits the
     existing SKINTOP M16 (clamping range 4.5-10 mm).
   - **Power failure (19 Nov 2026, revised 21 Nov, review 1.10):** the brake alone does not keep the part. Without
     current the elastic preload opens the jaws within 2.0 ... 2.1 ms (chain stiffness from FEM, pad and shaft
     against the reflected inertia, `04_Simulation/brake_play.py`; MuJoCo gives the same, `power_fail.py`), long
     before any brake engages. Hence a 24 V buffer module **PULS UF20.241** (≥ 200 ms at 20 A, > 1 s at the ≈ 2 A of
     controller + motor + brake) in front of the CL4-E and a brake-first shutdown. The gripper 24 V is a separate,
     non-e-stop-switched supply (the e-stop stops the robot, it must not open the jaws).
   - **Brake play:** the BWA's hex hub has up to 2° play at the motor = 49 µm per jaw, against 40 ... 42 µm stored
     elastically at 44.5 N: nothing would be left, the part (14.8 N) drops even with brake-first. Changed to the
     **permanent-magnet brake BRAKE-BKE-0,4-5,0** (diaphragm-spring armature, hub clamped, no play; 0.4 N·m; engages
     ≤ 10 ms): the full 44.5 N stays. The brake output must give the full 24 V (+6 / -10 %); no PWM holding-voltage
     reduction, since a PM brake starts to grip again at reduced voltage.
   - Shutdown on power loss (NanoJ): undervoltage detected -> motor keeps its current (preload stays) -> brake output
     off, the magnet closes the brake -> wait 50 ms (≥ 5 × the 10 ms switching time) -> motor current off, the brake
     holds the preload. Encoder fault: error reaction "keep open-loop holding current, close brake, then disable".
   - **Not covered (single faults, residual risk):** motor cable / connector, controller power-stage trip, fuse behind
     the buffer take the current away at once, and the part drops inside the guarded cell (material damage only).
     Only a self-locking stage would hold then. Full table in `04_Simulation/README.md`, "Power failure".
   - **Brake test:** the BKE would need a running-in every 4 weeks as a pure holding brake, which the 0.20 N·m motor
     cannot do (it cannot slip 0.4 N·m). Instead a cyclic brake test at rest (jaws open, brake closed, full motor
     torque, encoder must not move) proves ≥ 0.20 N·m, 1.6 × the 0.126 N·m the preload needs.
   - **Cabinet BOM** (`parts/cabinet.py` -> `out/bom_cabinet.csv`, written by every build):

     | Pos | Qty | Part | Type |
     |---|---|---|---|
     | 1 | 1 | Closed-loop stepper controller (encoder input, brake output, NanoJ) | Nanotec CL4-E-1-12 |
     | 2 | 1 | Power supply 24 V DC, 5 A, DIN rail | Mean Well SDR-120-24 |
     | 3 | 1 | Buffer module 24 V, >= 200 ms at 20 A | PULS UF20.241 |
     | 4 | 1 | Circuit breaker C6 A, 230 V AC feed | e.g. ABB S201-C6 |
     | 5 | 1 | Fuse terminal 24 V, 4 A slow (controller supply) | e.g. Phoenix Contact UT 4-HESI |
     | 6 | 1 | Hybrid robot cable motor + brake + encoder, shielded, torsion-rated, 5 m | e.g. igus chainflex (to be selected) |
     | 7 | 1 | Control cable 4 x 0.25 shielded, 3 m (OmniCore I/O <-> CL4-E) | standard |
     | 8 | 10 | DIN rail terminal blocks 2.5 mm2 | e.g. Phoenix Contact PT 2.5 |
   - Still to check: NME2 output level against the CL4-E encoder input, NanoJ sequence, V2 motor sizing unchanged
     (ST4118S stays).
   Candidates (15 Nov 2026): **PD2-C4118L1804-E-08** (CANopen; -E-01 USB/IO), 0.50 N·m holding, 1.8 A, 12-48 V,
   single-turn absolute encoder 1024 CPR, body ≈ 74 mm (ST4118S: 34 mm); or the newer **PD2-E** (up to 0.80 N·m,
   CANopen / Modbus RTU / EtherCAT, PWM output for an external holding brake). Open: where the brake goes - the
   controller sits on the motor's rear end, so the BRAKE-BWA can no longer sit on the rear shaft; the PD2-C page lists
   a brake accessory, its mounting and length are still to be read from the datasheet drawing.
   Datasheets read (vendor/nanotec_pd2, gitignored): PD2-E421M 0.28 N·m, 74.7 mm long but 69.5 mm high (controller
   box on one side), brake output on X4; PD2-C4118L1804 74 mm, 58.7 mm high; the only brake that fits a Plug & Drive
   is the front-mounted BRAKE-BCD42-0,4-5 (45.5 mm between motor and gearbox, needs the motor shaft cut to 10-11 mm).
   Fit check against the lying layout: gearbox input flange at x ≈ 12, hood inside to x ≈ 79, hood top z = 66.
   Without brake the PD2 ends at x ≈ 87 (8 mm too long) and its controller box does not fit in height or width;
   with the BCD42 it ends at x ≈ 132. **The integrated drive does not fit the current hood.** Decision pending
   (see options in the 15 Nov chat: external closed-loop controller, self-locking worm stage, or a larger hood).

## 8. Manufacturing and assembly

**Manufacturing.** One gripper per cell, so all housings are milled from the solid (EN AW-6082 T6): no tooling,
chips are recycled. For a series the motor housing would become an extruded profile or a casting.
Rules the build checks or the layout follows:

- every hole of every own part keeps at least **1.5 mm** wall (`wall_check` in `build.py`)
- inner pocket corners R6, standard d10 cutter; small bosses at the pocket ends carry the countersunk cover screws
- each housing is machined from two sides only (pocket from below, holes from the top)
- housing 192 × 91.5 mm (y -53.5 ... +38), walls 7 mm, outer edges R12; flat hood 192 × 76 mm (y ±38) with R12,
  flush with the housing on the +y side and with the Ø76 robot adapter; 1.5 mm chamfer on the top edges
- visible screw heads are countersunk (ISO 10642) or sit in counterbores, nothing stands proud of the outer faces

**Fastener variants** (as in the model): ISO 4762 M3×6 (pad plates), M3×8 (rail, carriages), M3×10 (racks, bracket into HELICOIL plus M3 × 1.5 d),
M4×12 (gearbox, hood), M4×25 (jaw holders); ISO 10642 M3×8 (window plate), M3×10 (cover), M4×16 (adapter, into
HELICOIL plus M4 × 1.5 d inserts in the hood seat); ISO 4029 M4×4; ISO 7089 3; ISO 8734 3×14 and 4×12;
DIN 6885 A 2×2×8; DIN 471 8; DIN 472 22; DIN 988 8×14.
Thread engagement in aluminium is at least 1.5 × d with an insert or 2 × d without (window plate 1.7 × d on 2 mm bosses). Brake and encoder are fixed with the screws Nanotec specifies
for them (3 × M3 brake to motor, 2 × M2.5 encoder to brake). The Rexroth hole pattern fixes M3 at rail and carriages.

**Why not fewer lengths** (checked 23 Nov): each length follows from a bought part or a wall.
Rail and carriages stay M3×8 (Rexroth counterbore in the rail, 3.5 mm thread in the carriage), the bracket M3×10
(M3×8 leaves 2 mm in the HELICOIL; a thinner or counterbored foot breaks the 1.5 mm wall), the pad plates M3×6
(M3×8 would reach the rubber), M4×12 / ×16 / ×25 follow the clamped thickness. Two lengths could be merged: racks
M3×10 to M3×8 (3.2 mm in C45, > 1 × d) and cover ISO 10642 M3×10 to M3×8 (1.7 × d, as the window plate). That saves
one variant out of eight, so the design was left as it is.

**Assembly order** (every screw reachable with a straight hex key at its step; same text as the FreeCAD demo and
the assembly GIF, kept in `parts/demo_seq.py`):

1. Housing upside down: rail against the reference edge, 5 × M3×8 (Rexroth asks for all holes)
2. Drive bracket with the gearbox (4 × M4×12), motor, brake, encoder and bevel pinion onto the top plate;
   bracket 4 × M3×10 from the top into HELICOIL inserts
3. Pinion shaft with the two 608 bearings from below: the lower one is the floating bearing (inner ring on the
   shaft collar, outer ring slides in the bore), the upper one the fixed bearing (DIN 471 on the shaft, DIN 472 in the
   bore). Shim DIN 988 on the upper inner ring, bevel wheel with key DIN 6885 and the M4×4 set screw (axial only).
   Set the mesh with the shim thickness (0.1 / 0.2 / 0.5) until the flank backlash is right. Before the hood:
   the wheel sits under it.
4. Hood over the drive, 4 × M4×12 from below through the top plate, heads flush
5. Carriages onto the rail, slides onto the carriages (4 × M3×8 each), racks onto the slides
   (2 × M3×10 each in slots, jaws aligned symmetric, then drilled and pinned with a dowel 3×14)
6. Jaw holders with pressed-in dowels onto the slides, 2 × M4×25 each
7. Bottom cover, 4 × M3×10 countersunk
8. Jaws onto the dowels, thumb screw in by hand (6 mm of thread in the jaw); pad plates 2 × M3×6 in the counterbores
9. Window plate with cable gland, 4 × M3×8 countersunk; one hybrid cable (motor, encoder, brake)
10. Adapter onto the robot (ISO screws, robot side), gripper onto the adapter with 4 × M4×16 countersunk
    from the top (heads lie outside the robot flange)

Jaw change in the cell: unscrew the thumb screw by hand, pull the jaw off the dowels, push the new one on, screw in. The jaw has one
round hole and one slot along the dowel line, so two dowels locate it without over-constraining it.

**Sealing.** Parts may be oily. A brush seal strip along each holder slot in the cover keeps chips and oil off rail and
racks (bought, cut to length, in the BOM; not modelled because it touches the moving holder).

## 9. Fits and tolerances (for the drawings, E3)

General tolerances ISO 2768-mK. Fits:

| Place | Fit | Why |
|---|---|---|
| 608 outer rings in the housing (lower and upper) | Ø22 H7 | point load on the outer ring; the lower (floating) ring must slide axially |
| 608 inner rings on the pinion shaft | Ø8 k5 | circumferential load on the inner ring |
| Housing shoulders | Ø15, touch the outer rings only | the rotating inner ring must not rub on the housing |
| Retaining ring grooves | DIN 471 / 472 groove dimensions | standard |
| Bevel wheel and bevel pinion bores | Ø8 H7 / shafts h6 (gearbox shaft as supplied) | slide-on fit, torque by the key (wheel: DIN 6885 A 2x2x12; pinion: the key of the GP42-S1 SRS shaft), set screw ISO 4029 M4 for axial hold |
| Keyway shaft / hub | width 2 P9 / 2 JS9 | DIN 6885 tight fit in the shaft, normal fit in the hub |
| Dowels in the jaw holder | Ø4 H7 / m6 | pressed in |
| Dowel holes in the jaw | Ø4 F7 round hole, 4 F7 × 5 slot along the dowel line | quick change without jamming |
| Thumb screw in holder / jaw | Ø5.5 clearance / M5 through thread | holds only, does not locate |
| Rack dowel | Ø3 H7 / m6, drilled and reamed at assembly | after aligning the jaws |
| Rail reference edge | parallelism 0.01 to the rail axis over 125 mm, flatness of the land 0.01 | Rexroth mounting tolerances for size 12 [verify table] |
| Pinion / rack centre distance | ±0.02 via the slots, set at assembly | backlash |
| Robot adapter spigot | ISO 9409-1-40 centring Ø25 H7 / the robot flange | as prescribed by the standard |

## 10. Design review (16 Nov 2026)

Checked against the usual design rules (statically determined location and bearing arrangement, shaft-hub joints
for the load, thread engagement by material, sealing, fits). Found and fixed in the model:

1. Jaw located by two round dowels in two round holes: over-constrained. Now one round hole and one slot.
2. Bevel wheel held by a set screw on a round shaft: unreliable under 1.27 N·m alternating torque. Now key DIN 6885;
   the set screw only holds it axially. Key pressure about 66 MPa (l_eff = 6 mm), fine for C45.
3. Pinion shaft without axial location and housing shoulders touching the rotating inner rings. Now fixed / floating
   bearing with DIN 471 and DIN 472, shaft collar under the lower inner ring, shoulders at Ø15.
4. Bevel mesh without adjustment. Now a DIN 988 shim under the wheel hub.
5. Short thread engagement in aluminium: window plate (1 × d), bracket (1.3 × d), adapter (1.5 × d, carries the whole
   gripper). Now 2 mm bosses (1.7 × d), HELICOIL inserts for bracket and adapter (1.5 × d with insert; a 2 × d thread would come within 1 mm of the pocket edge).
6. Holder slots in the cover open to oil and chips: brush seal strips (BOM).
7. Fits and tolerances missing: section 9.

## 11. Drive chain margins (review 1.7, 21 Nov 2026, `drive_margin.py`, `out/drive_margin.json`)

The setpoint 44.5 N per jaw puts 0.94 N·m on the bevel teeth (driving side, after the losses of bevel and rack).
The m 1 pair KHK SMSG1-20 is rated 0.97 N·m (flank) / 1.17 N·m (root), so it only held at K_A = 1 and with no
scatter of the current setting. Life: one load cycle per grip on the same few teeth, 2.9e7 in 10 years (2 shifts).

| | current set from data sheets (k_T ±10 %, driver ±3 %, η ranges) | calibrated at commissioning (force gauge, ±5 %) |
|---|---|---|
| lowest jaw force (needed 35.9 N: path with twist, S 2) | 35.6 N ✗ | **42.3 N** ✓ |
| highest bevel torque | 1.12 N·m | 1.01 N·m |
| SMSG1-20 (m 1): K_A·T / T_root, K_A·T / T_flank | 1.20, 1.44 ✗ | 1.08, 1.31 ✗ |
| **SMSG1.5-20 (m 1.5, built)** | 0.34, 0.40 ✓ | **0.31, 0.37** ✓ |

Rare overloads against the static capacity (ISO 6336 life factors, induction hardened: flank Z_NT 1.6, root
Y_NT 2.5) with the m 1.5 pair: full current if the current limit is lost 1.48 N·m (use 0.17), direct close in 0.12 s
without the two-stage profile, 160 N impact (`closing_time.py`) 3.36 N·m (0.38), LC5 jaw pushed with the power off until the brake slips 2.83 N·m with the BKE (0.32; 2.47 N·m with the BWA, where the
m 1 pair was at 1.00). Key DIN 6885 A 2×2×12 in the S45C hub: 32 MPa in operation, 88 MPa at LC5 (static limit
310 MPa).

Consequences: bevel pair m 1.5 (bore 8 as bought, hubs turned to Ø16, wheel faced to mounting distance 19), drive
axis 32.5 → 36 mm, hood 2 mm higher, gearbox shaft reaches 5 mm from the pinion shaft axis so motor, brake and
encoder stay where they were; gripper 3.053 kg (3.036 kg with the BKE brake and the 200 mm body, review 1.10). The grip force is calibrated once at commissioning with a grip
force gauge (current setting from the data sheets alone may give 35.6 N). The current limit is now the motor at full
current (60.5 N per jaw), no longer the bevel pair.

## Second version: pneumatic drive (21 Nov 2026, `GRIPPER_DRIVE=pneumatic`, output `out_pneumatic/`) - not pursued, not shown

Checkpoint of the electric version: tag `v1-electric`. Built from the same parameters with a switch (`DRIVE` in
`gripper_params.py`); racks, slides, rail, jaws, pinion with its bearings and the FEM models stay the same.

- Festo ADN-16-10-A-P-A compact cylinder in a flat riser on the top plate, driver plate on the rod with a pin
  (ISO 8734 5 x 27) through a slot in the plate into the right rack; the pinion keeps the left jaw in step.
- Double-acting: air closes with the force set on a pressure regulator (2.9 bar for 44.5 N per jaw, the counterpart
  of the current limit), air opens (108.6 N at 6 bar against 90 N of spring). Spring-only closing was dropped: a
  spring that alone gives 95 N over 10 mm stroke does not fit (block length) or needs a Ø25-32 cylinder.
- Safety spring (d 1.8 x Dm 12 x L0 46, c ~ 5 N/mm) adds 50 N at the grip position and alone holds 25 N per jaw
  when the air fails (22 N needed with S = 1.5 at standstill): fail-safe without check valves.
- The riser top is the robot flange (ISO 9409-1-40-4-M6 machined in, M6 from the inside): no separate adapter.
- Strength case if the regulator fails (full 6 bar): 70.2 N per jaw (electric 63.6 N).

| | electric | pneumatic |
|---|---|---|
| mass | 2.92 kg | 2.08 kg (-29 %) |
| flange face to grip centre (TCP) | 150.5 mm | 123.5 mm (-18 %) |
| housing length | 192 mm | 160 mm |
| height above the top plate | 76 mm (hood + adapter) | 49 mm (riser with flange) |
| bounding box | 3.38 l | 2.80 l (-17 %) |

Not pursued (decision below): the pneumatic version is an internal design study only, it is not part of the submission
and not shown as an alternative; its spring and cylinder sizing was not finished (review 1.13 dropped with it).

## Decision 21 Nov 2026: the electric version stays the main design

Compared on the same jaws and part: electric 2.92 kg / flange to TCP 150.5 mm, pneumatic 2.08 kg / 123.5 mm
(`GRIPPER_DRIVE=pneumatic`), wedge hook (rough, `concepts/wedge_hook.py`) about 1.4 kg / 102.5 mm.
The electric drive is kept: grip force set in software (current limit), part detection from current and position
without extra sensors, programmable stroke and speed (two-stage close), no compressed air in the cell, holding on mains failure (zero-backlash brake + buffer + brake-first shutdown; single faults in the motor circuit stay as residual risk, review 1.10). The weight is no limit for the IRB 1300 (3.64 kg of
7 kg, 52 %). No further slimming: the drive chain (motor, brake, encoder, gearbox, about 165 mm) sets
the length, and the hood, housing and flange close flush on the +y face on purpose; narrowing the hood would only
gain a few percent and break that line. Pneumatic version and wedge-hook study stay in the repo as internal
studies only; they are not shown as alternatives (21 Nov 2026). The variant comparison V1 compares the gripper
principles (kinematics), all with the electric drive.

## Review interim presentation (Probst, 12 Dec 2026): answers and changes

| Point | Answer / change | Where |
|---|---|---|
| Housing: printed instead of milled? | Stays milled (EN AW-6082 T6). The housing carries the two 608 seats (22 H7), the rail land (rail aligned to a straightedge) and the tapped holes of rail, carriages and cover; a printed housing would need metal inserts and machined bearing seats anyway, and PA12 creeps under the bearing preload. For a prototype a printed housing with HELICOIL/press-fit inserts and reamed seats would be fine and cheaper. | this table |
| Module 1.5 bevel small, chamfer the teeth | m 1.5 kept (KHK catalogue gear, rating with K_A 1.25 in drive_margin.py). Tooth ends chamfered 0.3 x 45 deg: racks in the model, pinion shaft as a note on its drawing (OCC refuses the chamfer on the involute flanks). | `TOOTH_CHAMFER`, BOM |
| Hardness, from Roloff/Matek | Pinion shaft 16MnCr5 case hardened 58 ... 62 HRC (RM TB 20-1 Nr. 29); racks C45 teeth induction hardened >= 50 HRC (RM TB 20-1 Nr. 19: 50 ... 56 HRC; course leader: about 51 HRC); bevel gears S45C induction hardened 45 ... 55 HRC (KHK); dowels ISO 8734 550 ... 650 HV. Pinion harder than the racks, as usual for a pair. Marked copy: `vendor/marked/roloff_matek_marked.pdf` via `mark_literature.py`, values in `literature_values.json`. | BOM, `mark_literature.py` |
| Motor mount very thin | The wall cannot grow towards -X (bevel pinion hub 1.6 mm away). Ribs from the wall onto both feet (beside the gearbox) and R2 fillets wall/feet/ribs stiffen it; the ribs stop before the x = -10 foot screws. | `drive.bracket`, `BRACKET_RIB_*` |
| Fillets everywhere (cutter is round) | Inner corners of milled outlines and pockets R3 (d6 end mill), inner edges between milled faces R2: cover slots, slides, holders, housing (bosses, rail land), bracket. Housing and hood pockets were R6 / R9 already. The wall check now skips fillet arcs. | `core.fillet_concave`, `CUTTER_R`, `FILLET_R` |
| Thin cover cannot be milled | Cover is laser cut from 3 mm EN AW-6082 sheet (outline, slots with R3 corners, holes), countersinks drilled; no milling. | BOM pos. cover |
| Lubrication accessible | Bevel pair: grease port M8x1 with screw plug DIN 908 + sealing ring in the hood top straight above the mesh. Rack/pinion: reached through the holder slots in the cover with the jaws open (racks lie inside the slot width). Grease: adhesive gear grease for open gears, relubricate at each service (about every 6 months, to be confirmed in V5). Plastic racks (POM/PA) could run dry, but at m 1 and 64 N tooth force they are near their tooth-root limit, so steel racks + grease stay. | `drive.lube_port`, BOM |
| Does the thumb screw loosen? | It carries no grip force (the dowels take it) and only holds the jaw on the dowels; vibration could still turn it. Locking: polyamide locking patch DIN 267-28 on the thread (reusable for many jaw changes, still turned by hand). | BOM pos. thumb screw |
| Guide | Rexroth miniature ball rail size 12 ("good stuff, fits"). | D4 |
| Rack rubbing on the plate below? | No, 1 mm gap (`RACK_GAP`). | D4 |
| Centre lines in the assembly drawing | Added on every visible screw, pin, shaft, bearing, gear and drive axis and on open holes (`03_Drawing/centre_lines.py`). | E3 |

### Screws at least M5 (PLAN point 13, 12 Dec 2026)

Changed to M5: cover (ISO 10642 M5x12, tapped bosses), jaw holders (ISO 4762 M5x30, holder 12 mm thick at the top and
1 mm longer so the slide gives 8 mm of thread), robot adapter into the hood (ISO 10642 M5x16 into HELICOIL M5 x 1.5 d),
hood from below (DIN 7984 M5x12, low head flush in the plate underside with 3.1 mm floor), drive bracket feet
(ISO 4762 M5x10 into HELICOIL M5 x 1 d; feet 10 mm wide and moved out to y = +-26.5 beside the GP42), cable window plate
(ISO 10642 M5x8, plate and hood bosses enlarged). Build: no interference, every wall >= 1.5 mm, mass 3.024 kg.

Stay smaller, with the reason:
- gearbox flange M4: thread in the Nanotec GP42 flange (catalogue interface);
- rail and carriages M3: Rexroth size 12 miniature rail and carriage threads (catalogue interface);
- racks M3: the rack sits at the slide edge; tried 12 Dec with M5 low heads: the counterbores cut the slide edge
  (0.6 mm left) and the holder screw holes;
- cable window plate M5x8 instead of M5x12 like the cover: deeper bosses come within 0.4 mm of the hood screw bosses;
- pad plates now M5x6 (Elias' T-jaw, decision 12 Dec 2026, Viktoriia's V3 jaw no longer used): head 1.5 mm deep in
  the jaw, 2.5 mm of thread in the 3 mm steel plate, tip 0.5 mm short of the rubber;
- set screws M4 in the bevel hubs: KHK hub turned to d16 over the 8 mm bore leaves 4 mm of wall.

Screw variants after harmonising (12 Dec 2026): M5 - DIN 7984 M5x12, ISO 10642 M5x8 / M5x12 / M5x16, ISO 4762 M5x6 /
M5x10 / M5x30, thumb screw DIN 653 M5x20; smaller only where the bought part dictates it - M3x8 (Rexroth rail and
carriages, 13 pieces), M3x10 (racks), M4x12 (Nanotec gearbox flange), set screws M4x4 (KHK hubs, 16 x 5 hub);
M6x10 robot flange (ISO 9409). One tool set: 4 mm hex key for all M5 socket heads, 3 mm for the countersunk M5.
