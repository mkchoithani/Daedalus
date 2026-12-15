"""Daedalus legs with arms (`biped_arms`): the biped legs plus the two bimanual arms, no torso or head.

The cheapest legged manipulator: it walks to a spot, squats, and picks things from the floor in front of its feet, or
from a low table (~450 mm) standing.

Nothing is copied. `biped.biped_parts()` builds the pelvis and both legs with their joints, and `bimanual.arm_local()`
builds each 5-joint arm with its 2-finger gripper; both modules are imported, never edited, so changes there flow
in here. What this module adds:

- a **shoulder beam** bolted to the pelvis front face. Its cross bar sits forward of the legs (X_SH) and is wider
  than them (Y_SH), and each arm hangs *under* it: the bimanual arm turned upside down, its shoulder yaw servo
  bolted to the underside of the bar. Hanging the arms puts the shoulders 100 mm lower than standing them on top,
  so the hands reach the floor in a squat. Forward of the legs, a hip swung out 45 deg passes behind the arms;
  wider than the legs, a leg swinging forward when walking passes inside them.
- a gripper servo body on each palm (bimanual has none), and joints for every arm axis, so the arms pose.

Frame and signs, as biped.py: +X forward, +Y left, +Z up, soles on z = 0, built standing straight with the arms in
a ready pose (upper arm straight down, forearm forward 30 deg below horizontal, wrist pointing down); every joint is
0 there. Right-hand rule about each axis: arm pitch joints (shoulder, elbow, wrist) about +Y, so a negative angle
raises the link forward; shoulder yaw about +Z; wrist roll about the wrist's pointing direction; gripper fingers
slide outward (+ opens). Units: millimetres, degrees.

    cad run cad/templates/biped_arms.py
    cad model export <id> portal/public/models/biped_arms.glb
    cad run cad/templates/biped_arms.py --spec    # writes spec/examples/biped_arms.robot.json
    cad run cad/templates/biped_arms.py --reach   # reach, centre of mass and mass table
"""
import contextlib
import json
import math
import sys
from pathlib import Path

import build123d as bd
from cad import model
from cad.build123d import configuration_sequence, free, mechanism_state

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
import bimanual as arms  # noqa: E402  (the arm builder; never edited here)
import biped as legs  # noqa: E402  (the legs builder; never edited here)

REPO = _HERE.parent.parent

# ---- Arm mount (mm) ---------------------------------------------------------------------------
X_SH = 130.0          # shoulder yaw axes, forward of the hip pitch axes (toe: x = 85, 95 with the hip yawed)
Y_SH = 200.0          # shoulder yaw axes from the mid-plane (legs: |y| <= 151 at the knee yokes)
BEAM_X = 60.0         # cross bar depth (fore-aft)
BEAM_T = 20.0         # cross bar and rail thickness
FLANGE_T = 8.0        # plate bolted to the pelvis front face
RAIL_Y = 120.0        # the two rails joining the flange to the cross bar, centred at +-RAIL_Y
RAIL_W = 40.0
BEAM_RAISE = 61.0     # cross bar underside above the pelvis underside (its top then flush with the pelvis top):
                      # shoulders as high over a table as the floor reach in a squat allows

# ---- Arm ready pose (built pose), absolute pitch of each link below horizontal, deg --------------
POSE_UPPER = 90.0     # upper arm straight down
POSE_FOREARM = 30.0   # forearm forward, 30 deg below horizontal
POSE_WRIST = 90.0     # wrist (and gripper) pointing straight down

# ---- Arm joint limits (deg, gripper mm), relative to the ready pose; physical ranges in the comments --------
ARM_LIMITS = {
    "shoulder_yaw": (-90, 90),        # bimanual's range
    "shoulder_pitch": (-140, 90),     # upper arm from 50 deg above horizontal (forward) to horizontal backward
    "elbow_pitch": (-55, 175),        # the forearm meets the upper arm at -57 and +177 (cad model ranges)
    "wrist_pitch": (-165, 45),        # the wrist link meets the forearm at -169 and +49 (cad model ranges)
    "wrist_roll": (-180, 180),
    "gripper": (-10, 15),             # per finger: closes to an 8 mm gap, opens to 58 mm
}
ARM_MIRRORED = ("shoulder_yaw",)      # the right arm mirrors these

# ---- Arm actuators that differ from bimanual's (catalog id, diameter, length) ---------------------
# Sizing with 0.2 kg per hand (engine/sizing, poses/biped_arms.realistic.json): the STS3250 shoulder pitch held
# arms straight out at margin 1.28 and the STS3215 elbow 1.48 (target 1.5). The elbow takes the STS3250 (same body);
# the shoulder pitch takes the MyActuator X4-36-L, the lightest catalog actuator that passes (the legs already
# carry its 48 V CAN bus).
ARM_ACT = {
    "shoulder_pitch": ("myactuator-x4-36-l", 55.0, 61.0),
    "elbow_pitch": ("feetech-sts3250", 35.0, 45.2),
}


def act(joint):
    return ARM_ACT.get(joint, arms.ACT[joint])

# ---- Reach targets --------------------------------------------------------------------------------
TABLE_Z = 450.0       # low table top
TABLE_EDGE_X = 150.0  # near edge of the table (toes at x = 85): elbow and wrist servo stay above the top beyond it
HAND_TILTS = (90, 75, 60, 45, 30, 15, 0)   # hand pitch below horizontal tried in turn (90 = straight down)
SERVO_R = ARM_ACT["elbow_pitch"][1] / 2
GRASP_ABOVE = 30.0    # grasp point above the surface (middle of a ~60 mm object)
FLOOR_SQUAT = dict(legs.SQUAT)   # biped's squat: hip -95, knee 130, ankle -35 (pelvis level, feet flat)

# ---- Masses for the estimate (as the biped and two-arm specs) -----------------------------------
PA12_G_PER_CM3 = 0.575  # legs and shoulder beam: PA12-CF at ~50 % effective fill (biped estimate)
PLA_G_PER_CM3 = 0.42    # arm links and gripper: PLA ~30 % fill (bimanual estimate)
PRINT_G_PER_H = 18.0
MISC_FRACTION = 0.10    # fasteners, bearings, wiring

C_STRUCT = "#1C2429"
C_LINK = "#DCE6EA"
C_MOTOR = "#2BA9BF"
C_GRIP = "#A8EDE4"
SIDES = (("left", 1), ("right", -1))
GRIP_SERVO = arms.ACT["gripper"]   # (catalog id, diameter, length)

# ---- Derived ------------------------------------------------------------------------------------
PELVIS_X0 = legs.X_HIP_YAW                                   # pelvis centre (x)
PELVIS_FRONT = PELVIS_X0 + 80.0                              # pelvis front face (biped.pelvis_part)
PELVIS_HALF_W = legs.HIP_Y + legs._r("hip_yaw") + 12         # 184
Z_PELVIS_BOT = legs.Z_HIP_YAW - legs._len("hip_yaw") / 2 + 2
Z_BEAM_BOT = Z_PELVIS_BOT + BEAM_RAISE                       # cross bar underside: the arms hang from here
Z_ARM0 = Z_BEAM_BOT + arms.Z_BEAM_TOP                         # world z of the arm frame's origin (flipped)
YAW_LEN = arms.ACT["shoulder_yaw"][2]
L_UPPER, L_FOREARM = arms.L_UPPER, arms.L_FOREARM
L_HAND_GRASP = arms.L_WRIST + arms.ACT["wrist_roll"][2] + 32.0   # wrist pitch axis -> between the fingertips' middles
L_HAND_TIP = arms.L_WRIST + arms.ACT["wrist_roll"][2] + 52.0     # wrist pitch axis -> fingertips


def _tag(shape, label, color):
    shape.label = label
    shape.color = color
    return shape


def _box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


# ---- Arm frame: bimanual's arm local frame, turned upside down under the cross bar ----------------
def arm_place(s):
    """Location taking bimanual's arm-local frame to the world: turned 180 deg about X, hung under the bar."""
    return bd.Pos(X_SH, s * Y_SH, Z_ARM0) * bd.Rot(180, 0, 0)


def to_world(p, s):
    return (X_SH + p[0], s * Y_SH - p[1], Z_ARM0 - p[2])


def dir_world(pitch_below):
    """World direction of a link pitched `pitch_below` deg below horizontal (in the arm's plane, yaw 0)."""
    a = math.radians(pitch_below)
    return (math.cos(a), 0.0, -math.sin(a))


@contextlib.contextmanager
def _arm_pose():
    """bimanual builds its arm in the pose its module globals say; set ours, then put theirs back.

    Turned upside down, a link at local pitch p points p deg *below* horizontal, so the ready pose is local
    (POSE_UPPER, POSE_FOREARM, POSE_WRIST).
    """
    keep = {k: getattr(arms, k) for k in ("PITCH_UPPER", "PITCH_FOREARM", "PITCH_WRIST", "ROLL", "FINGER_OPEN")}
    keep_act = dict(arms.ACT)
    arms.PITCH_UPPER, arms.PITCH_FOREARM, arms.PITCH_WRIST = POSE_UPPER, POSE_FOREARM, POSE_WRIST
    arms.ROLL, arms.FINGER_OPEN = 0.0, 0.0
    arms.ACT.update(ARM_ACT)
    try:
        yield arms.arm_frames()
    finally:
        for k, v in keep.items():
            setattr(arms, k, v)
        arms.ACT.clear()
        arms.ACT.update(keep_act)


def frames_world(s):
    with _arm_pose() as f:
        return {k: to_world(v, s) for k, v in f.items()}


# ---- Parts --------------------------------------------------------------------------------------
def shoulder_beam_part():
    """Flange on the pelvis front face, two rails forward, and the cross bar the arms hang from."""
    zb, zt = Z_BEAM_BOT, Z_BEAM_BOT + BEAM_T
    pelvis_top = legs.PELVIS_TOP
    flange_w = PELVIS_HALF_W - 24 - 4                        # inside the pelvis's rounded corners
    xf = PELVIS_FRONT + FLANGE_T
    body = _box(PELVIS_FRONT, xf, -flange_w, flange_w, zb, pelvis_top)
    body -= _box(PELVIS_FRONT - 1, xf + 1, -(flange_w - 60), flange_w - 60, zt + 12, pelvis_top - 12)  # window
    for sy in (1, -1):
        body += _box(xf, X_SH - BEAM_X / 2, sy * (RAIL_Y - RAIL_W / 2), sy * (RAIL_Y + RAIL_W / 2), zb, zt)
    bar = _box(X_SH - BEAM_X / 2, X_SH + BEAM_X / 2, -(Y_SH + 30), Y_SH + 30, zb, zt)
    try:
        bar = bd.fillet(bar.edges().filter_by(bd.Axis.Z), 12)
    except Exception:
        pass
    body += bar
    return _tag(body, "shoulder_beam", C_STRUCT)


def arm_parts(side, s):
    """One arm's parts in the world, labelled per the contract: {role: part}."""
    place = arm_place(s)
    with _arm_pose() as f:
        local = arms.arm_local(side)
        # Gripper servo body (bimanual has none): on the palm's back, clear of the wrist roll servo and fingers.
        _, gd, gl = GRIP_SERVO
        grip = bd.Pos(*f["palm"]) * bd.Rot(0, -arms.PITCH_WRIST, 0)
        servo = grip * bd.Pos(6, 0, 15 + 0.5 + gd / 2) * bd.Rot(90, 0, 0) * bd.Cylinder(gd / 2, gl)
        local.append(_tag(servo, f"actuator_gripper_{side}", C_MOTOR))
    out = {}
    for p in local:
        role = p.label[: -len(side) - 1]
        # Turned upside down, bimanual's local +Y finger lands on world -Y: name fingers by where they are.
        role = {"finger_left": "finger_right", "finger_right": "finger_left"}.get(role, role)
        moved = place * p
        moved.label, moved.color = f"{role}_{side}", p.color
        out[role] = moved
    yd, yl = arms.ACT["shoulder_yaw"][1:]
    out["actuator_shoulder_yaw"] = _tag(bd.Pos(X_SH, s * Y_SH, Z_BEAM_BOT - yl / 2) * bd.Cylinder(yd / 2, yl),
                                        f"actuator_shoulder_yaw_{side}", C_MOTOR)
    return out


# ---- Joints -------------------------------------------------------------------------------------
def arm_limits(joint, side):
    lo, hi = ARM_LIMITS[joint]
    if side == "right" and joint in ARM_MIRRORED:
        lo, hi = -hi, -lo
    return lo, hi


def arm_joint_table(side, s):
    """Spec records for one arm's joints, in tree order (world frame, ready pose)."""
    fw = frames_world(s)
    wdir = dir_world(POSE_WRIST)
    _, gd, _ = GRIP_SERVO
    yaw_out = (X_SH, s * Y_SH, Z_BEAM_BOT - YAW_LEN)   # yaw servo output face
    J = []

    def fixed(name, parent, child, origin, axis):
        J.append(dict(name=name, type="fixed", parent=parent, child=child, axis=list(axis), origin_mm=list(origin)))

    def rev(joint, parent, child, origin, axis):
        J.append(dict(name=f"{joint}_{side}", type="revolute", parent=parent, child=child, axis=list(axis),
                      origin_mm=list(origin), limits_deg=list(arm_limits(joint, side)), actuator=act(joint)[0]))

    with _arm_pose() as f:
        palm = f["palm"]
        grip_servo = to_world(arms._add(palm, arms.gripper_axis((6, 0, 15 + 0.5 + gd / 2))), s)
        fingers = {}
        for local_name, sgn in (("finger_left", 1), ("finger_right", -1)):
            c = to_world(arms._add(palm, arms.gripper_axis((32, sgn * (18.0 + arms.FINGER_OPEN), 0))), s)
            fingers["finger_right" if local_name == "finger_left" else "finger_left"] = c
    L = lambda r: f"{r}_{side}"  # noqa: E731
    fixed(f"shoulder_yaw_mount_{side}", "shoulder_beam", L("actuator_shoulder_yaw"),
          (X_SH, s * Y_SH, Z_BEAM_BOT - YAW_LEN / 2), (0, 0, 1))
    rev("shoulder_yaw", "shoulder_beam", L("shoulder_bracket"), yaw_out, (0, 0, 1))
    fixed(f"shoulder_pitch_mount_{side}", L("shoulder_bracket"), L("actuator_shoulder_pitch"), fw["shoulder"], (0, 1, 0))
    rev("shoulder_pitch", L("shoulder_bracket"), L("link_upper"), fw["shoulder"], (0, 1, 0))
    fixed(f"elbow_pitch_mount_{side}", L("link_upper"), L("actuator_elbow_pitch"), fw["elbow"], (0, 1, 0))
    rev("elbow_pitch", L("link_upper"), L("link_forearm"), fw["elbow"], (0, 1, 0))
    fixed(f"wrist_pitch_mount_{side}", L("link_forearm"), L("actuator_wrist_pitch"), fw["wrist"], (0, 1, 0))
    rev("wrist_pitch", L("link_forearm"), L("link_wrist"), fw["wrist"], (0, 1, 0))
    fixed(f"wrist_roll_mount_{side}", L("link_wrist"), L("actuator_wrist_roll"), fw["roll"], wdir)
    rev("wrist_roll", L("link_wrist"), L("gripper_palm"), fw["palm"], wdir)
    fixed(f"gripper_mount_{side}", L("gripper_palm"), L("actuator_gripper"), grip_servo, (0, 1, 0))
    J.append(dict(name=f"gripper_{side}", type="prismatic", parent=L("gripper_palm"), child=L("finger_left"),
                  axis=[0, 1, 0], origin_mm=list(fingers["finger_left"]), limits_mm=list(ARM_LIMITS["gripper"]),
                  actuator=GRIP_SERVO[0]))
    J.append(dict(name=f"gripper_mimic_{side}", type="prismatic", parent=L("gripper_palm"), child=L("finger_right"),
                  axis=[0, -1, 0], origin_mm=list(fingers["finger_right"]), limits_mm=list(ARM_LIMITS["gripper"]),
                  mimic={"joint": f"gripper_{side}", "ratio": 1.0}))
    return J


def leg_joint_table(side):
    """Spec records for one leg, as biped.biped_parts() connects them (world frame, standing)."""
    s = 1 if side == "left" else -1
    y0 = s * legs.HIP_Y
    at = {
        "hip_yaw": ((legs.X_HIP_YAW, y0, legs.Z_HIP_YAW), (0, 0, 1)),
        "hip_roll": ((legs.X_HIP_ROLL, y0, legs.Z_HIP_ROLL), (1, 0, 0)),
        "hip_pitch": ((0, y0, legs.Z_HIP), (0, 1, 0)),
        "knee": ((0, y0, legs.Z_KNEE), (0, 1, 0)),
        "ankle_pitch": ((0, y0, legs.Z_ANKLE), (0, 1, 0)),
        "ankle_roll": ((0, y0, legs.Z_ANKLE_ROLL), (1, 0, 0)),
    }
    label = {"pelvis": "pelvis", "hip_yaw_bracket": f"hip_yaw_bracket_{side}",
             "hip_roll_bracket": f"hip_roll_bracket_{side}", "thigh": f"link_thigh_{side}",
             "shank": f"link_shank_{side}", "ankle_bracket": f"ankle_bracket_{side}", "foot": f"foot_{side}"}
    J = []
    for joint, parent, child in legs.CHAIN:
        o, ax = at[joint]
        J.append(dict(name=f"{joint}_{side}_mount", type="fixed", parent=label[parent],
                      child=f"actuator_{joint}_{side}", axis=list(ax), origin_mm=list(o)))
        J.append(dict(name=f"{joint}_{side}", type="revolute", parent=label[parent], child=label[child],
                      axis=list(ax), origin_mm=list(o), limits_deg=list(legs.limits(joint, side)),
                      actuator=legs.ACTUATOR[joint]))
    return J


def joint_table():
    J = []
    for side, _ in SIDES:
        J += leg_joint_table(side)
    J.append(dict(name="shoulder_beam_mount", type="fixed", parent="pelvis", child="shoulder_beam", axis=[1, 0, 0],
                  origin_mm=[PELVIS_FRONT, 0.0, (Z_BEAM_BOT + legs.PELVIS_TOP) / 2]))
    for side, s in SIDES:
        J += arm_joint_table(side, s)
    return J


def connect_arms(parts):
    """build123d joints for the beam and both arms (the legs come connected from biped_parts())."""
    for rec in joint_table():
        if rec["parent"] in ("pelvis",) and rec["name"] != "shoulder_beam_mount":
            continue
        if any(rec["name"].startswith(j) for j in legs.LIMITS):
            continue
        parent, child = parts[rec["parent"]], parts[rec["child"]]
        name = rec["name"]
        if rec["type"] == "fixed":
            bd.RigidJoint(name, parent, bd.Location())
            bd.RigidJoint(name, child, bd.Location())
            parent.joints[name].connect_to(child.joints[name])
        elif rec["type"] == "revolute":
            j = bd.RevoluteJoint(name, parent, axis=bd.Axis(rec["origin_mm"], rec["axis"]),
                                 angular_range=tuple(rec["limits_deg"]))
            bd.RigidJoint(name, child, j.location)
            j.connect_to(child.joints[name], angle=0)
        else:
            ax = bd.Axis(tuple(rec["origin_mm"]), tuple(rec["axis"]))
            j = bd.LinearJoint(name, parent, axis=ax, linear_range=tuple(rec["limits_mm"]))
            bd.RigidJoint(name, child, bd.Location(ax.position))
            j.connect_to(child.joints[name], position=0)


def biped_arms_parts():
    """Every part in the built pose (legs from biped.py, arms from bimanual.py), jointed."""
    parts = legs.biped_parts()
    beam = shoulder_beam_part()
    parts.append(beam)
    for side, s in SIDES:
        parts += list(arm_parts(side, s).values())
    by_label = {p.label: p for p in parts}
    assert len(by_label) == len(parts), "part labels must be unique"
    connect_arms(by_label)
    return parts


# ---- Reach (sagittal plane of each arm, yaw 0) ----------------------------------------------------
SHOULDER_BUILT = frames_world(1)["shoulder"]       # (x, y, z) of the left shoulder pitch axis, standing


def pelvis_shift(q):
    """(dx, dz) of the pelvis when the legs take pitch angles q (feet flat, pelvis level)."""
    a, k, h = q.get("ankle_pitch", 0), q.get("knee", 0), q.get("hip_pitch", 0)
    assert abs(a + k + h) < 1e-6, "pose must keep the pelvis level (hip + knee + ankle pitch = 0)"
    t_sh, t_th = math.radians(-a), math.radians(-(a + k))
    x = legs.L_SHANK * math.sin(t_sh) + legs.L_THIGH * math.sin(t_th)
    z = legs.Z_ANKLE + legs.L_SHANK * math.cos(t_sh) + legs.L_THIGH * math.cos(t_th)
    return x, z - legs.Z_HIP


def arm_ik(shoulder, grasp, surface=None):
    """Arm joint angles (relative to the ready pose) putting the grasp point at `grasp` (x, z), the hand as close to
    pointing straight down as HAND_TILTS allow. `surface` (edge x, top z): the elbow and wrist servos stay above it
    beyond its edge. None if out of reach, outside the joint limits or through the surface."""
    for tilt in HAND_TILTS:
        q = _arm_ik(shoulder, grasp, tilt, surface)
        if q:
            return q
    return None


def _arm_ik(shoulder, grasp, wrist_below, surface):
    hx, hz = dir_world(wrist_below)[0], dir_world(wrist_below)[2]
    wx, wz = grasp[0] - L_HAND_GRASP * hx, grasp[1] - L_HAND_GRASP * hz
    dx, dz = wx - shoulder[0], wz - shoulder[1]
    d = math.hypot(dx, dz)
    if d > L_UPPER + L_FOREARM - 1e-6 or d < abs(L_UPPER - L_FOREARM) + 1e-6:
        return None
    phi = math.degrees(math.atan2(-dz, dx))
    alpha = math.degrees(math.acos((L_UPPER ** 2 + d ** 2 - L_FOREARM ** 2) / (2 * L_UPPER * d)))
    best = None
    for e_u in (phi + alpha, phi - alpha):                     # elbow below / above the line
        ex = shoulder[0] + L_UPPER * math.cos(math.radians(e_u))
        ez = shoulder[1] - L_UPPER * math.sin(math.radians(e_u))
        e_f = math.degrees(math.atan2(-(wz - ez), wx - ex))
        q = {"shoulder_pitch": e_u - POSE_UPPER,
             "elbow_pitch": (e_f - e_u) - (POSE_FOREARM - POSE_UPPER),
             "wrist_pitch": (wrist_below - e_f) - (POSE_WRIST - POSE_FOREARM)}
        for j in q:                                              # wrap into (-180, 180]
            q[j] = (q[j] + 180) % 360 - 180
        if surface and any(x + SERVO_R > surface[0] and z - SERVO_R < surface[1] + 5 for x, z in ((ex, ez), (wx, wz))):
            continue
        if all(ARM_LIMITS[j][0] <= v <= ARM_LIMITS[j][1] for j, v in q.items()):
            q["hand_below_deg"] = wrist_below
            if best is None or abs(q["elbow_pitch"]) < abs(best["elbow_pitch"]):
                best = q
    return best


def both_arms(q):
    return {f"{j}_{side}": round(v, 2) for side, _ in SIDES for j, v in q.items()}


def both_legs(q):
    return {f"{j}_{side}": v for side, _ in SIDES for j, v in q.items()}


def reach_report():
    """Where the grasp point can go with the hand pointing down: floor in a squat, low table standing."""
    sx, _, sz = SHOULDER_BUILT
    dx, dz = pelvis_shift(FLOOR_SQUAT)
    toe_x = legs.FOOT_X + legs.FOOT_L / 2
    out = {"shoulder_standing_mm": [round(sx, 1), round(sz, 1)],
           "shoulder_squat_mm": [round(sx + dx, 1), round(sz + dz, 1)], "toe_x_mm": toe_x}
    for name, shoulder, z, x0, surf in (
            ("floor_squat", (sx + dx, sz + dz), GRASP_ABOVE, toe_x, None),
            ("table_standing", (sx, sz), TABLE_Z + GRASP_ABOVE, TABLE_EDGE_X, (TABLE_EDGE_X, TABLE_Z))):
        qs = {x: arm_ik(shoulder, (x, z), surf) for x in range(int(x0), 701, 2)}
        xs = [x for x, q in qs.items() if q]
        spans = []
        for x in xs:
            if spans and x - spans[-1][1] <= 2:
                spans[-1][1] = x
            else:
                spans.append([x, x])
        out[name] = {"grasp_z_mm": z, "x_min_mm": min(xs) if xs else None, "x_max_mm": max(xs) if xs else None,
                     "x_spans_mm": spans,
                     "hand_tilt_deg": sorted({qs[x]["hand_below_deg"] for x in xs})}
    out["floor_standing_reachable"] = any(arm_ik((sx, sz), (x, GRASP_ABOVE)) for x in range(int(toe_x), 701, 2))
    return out


FLOOR_PICK_X = 200.0
TABLE_PICK_X = 300.0
TABLE_FAR_X = 390.0


def pick_poses():
    sx, _, sz = SHOULDER_BUILT
    dx, dz = pelvis_shift(FLOOR_SQUAT)
    surf = (TABLE_EDGE_X, TABLE_Z)
    out = {"floor": arm_ik((sx + dx, sz + dz), (FLOOR_PICK_X, GRASP_ABOVE)),
           "table": arm_ik((sx, sz), (TABLE_PICK_X, TABLE_Z + GRASP_ABOVE), surf),
           "table_far": arm_ik((sx, sz), (TABLE_FAR_X, TABLE_Z + GRASP_ABOVE), surf)}
    assert all(out.values()), f"pick poses out of reach: {out}"
    return {k: {j: v for j, v in q.items() if j != "hand_below_deg"} for k, q in out.items()}


ARMS_DOWN = {"elbow_pitch": 60.0, "wrist_pitch": -60.0}   # forearm and hand straight down under the shoulders


@model
def biped_arms():
    parts = biped_arms_parts()
    assembly = bd.Compound(children=parts, label="daedalus_biped_arms")
    bb = assembly.bounding_box()
    assert abs(bb.min.Z) < 0.05, f"soles must sit on z = 0, got {bb.min.Z}"
    free(assembly)
    pp = pick_poses()
    mechanism_state(assembly, "standing")
    mechanism_state(assembly, "arms_down", **both_arms(ARMS_DOWN))
    mechanism_state(assembly, "table_pick", **both_arms(pp["table"]))
    mechanism_state(assembly, "table_far", **both_arms(pp["table_far"]))
    mechanism_state(assembly, "squat_ready", **both_legs(FLOOR_SQUAT))
    mechanism_state(assembly, "floor_pick", **both_legs(FLOOR_SQUAT), **both_arms(pp["floor"]))
    mechanism_state(assembly, "hip_out", **both_arms(ARMS_DOWN), hip_roll_left=45, hip_roll_right=-45)
    mechanism_state(assembly, "hip_out_yaw", **both_arms(ARMS_DOWN), hip_roll_left=45, hip_roll_right=-45,
                    hip_yaw_left=30, hip_yaw_right=-30, ankle_roll_left=-25, ankle_roll_right=25)
    mechanism_state(assembly, "hip_out_ready", hip_roll_left=45, hip_roll_right=-45)
    mechanism_state(assembly, "step", **both_arms(ARMS_DOWN), hip_pitch_left=-60, knee_left=70,
                    ankle_pitch_left=-10, hip_pitch_right=20, ankle_pitch_right=-20)
    configuration_sequence(assembly, "pick_cycle", [(0, "standing"), (2, "squat_ready"), (3.5, "floor_pick"),
                                                    (5, "squat_ready"), (7, "standing"), (8.5, "table_pick"),
                                                    (10, "standing")])
    return assembly


# ---- Spec ---------------------------------------------------------------------------------------
def _catalog():
    data = json.loads((REPO / "actuators" / "catalog.json").read_text())
    return {a["id"]: a for a in data["actuators"]}


NAMES = {
    "pelvis": "Pelvis", "hip_yaw_bracket": "Hip yaw bracket", "hip_roll_bracket": "Hip roll bracket",
    "link_thigh": "Thigh", "link_shank": "Shank", "ankle_bracket": "Ankle bracket", "foot": "Foot",
    "shoulder_beam": "Shoulder beam", "shoulder_bracket": "Shoulder bracket", "link_upper": "Upper arm",
    "link_forearm": "Forearm", "link_wrist": "Wrist link", "gripper_palm": "Gripper palm",
    "finger_left": "Left finger", "finger_right": "Right finger",
}
LEG_ROLES = ("pelvis", "hip_yaw_bracket", "hip_roll_bracket", "link_thigh", "link_shank", "ankle_bracket", "foot")


def _split(label):
    for side, _ in SIDES:
        if label.endswith("_" + side):
            return label[: -len(side) - 1], side
    return label, "center"


def _unit(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [round(x / n, 3) + 0.0 for x in v]


def explode(label, part, joints_by_child):
    """(direction, mm) for the portal's exploded view."""
    role, side = _split(label)
    s = -1 if side == "right" else 1
    leg_key = {"link_thigh": "thigh", "link_shank": "shank"}.get(role, role)
    if leg_key in legs.EXPLODE:
        d, mm = legs.explode(leg_key, side if side != "center" else "left")
        return list(d), mm
    if role == "shoulder_beam":
        return [1.0, 0.0, 0.0], 60
    if role in ("actuator_shoulder_yaw", "shoulder_bracket", "actuator_shoulder_pitch"):
        return [0.0, 0.0, -1.0], 40
    # Arm parts: out from the shoulder pitch axis through the part's own centre.
    root = frames_world(s)["shoulder"]
    c = part.center()
    return _unit((c.X - root[0], c.Y - root[1], c.Z - root[2])), 40


def spec_dict():
    cat = _catalog()
    parts = biped_arms_parts()
    joints = joint_table()
    by_child = {j["child"]: j for j in joints}
    drives = {j["child"]: j["name"] for j in joints if j["type"] == "fixed" and j["child"].startswith("actuator_")}
    # An actuator part drives the moving joint of the same name (actuator_<joint>).
    entries = []
    act_kg = printed_kg = 0.0
    for p in parts:
        role, side = _split(p.label)
        e = {"label": p.label}
        if role.startswith("actuator_"):
            joint = p.label[len("actuator_"):]
            rec = next(j for j in joints if j["name"] == joint)
            a = rec["actuator"]
            e["name"] = f"{role[len('actuator_'):].replace('_', ' ').capitalize()} actuator ({side})"
            e["layer"] = "actuators"
            e["side"] = side
            e["actuator"] = a
            e["cad_fidelity"] = "proxy"
            e["drives"] = joint
            act_kg += cat[a]["mass_kg"]
        else:
            e["name"] = NAMES[role] + ("" if side == "center" else f" ({side})")
            e["layer"] = ("links" if role.startswith("link_") or role == "foot" else
                          "gripper" if role.startswith(("gripper_", "finger_")) else "structure")
            e["side"] = side
            leg_or_beam = role in LEG_ROLES or role == "shoulder_beam"
            mat, dens = ("PA12-CF", PA12_G_PER_CM3) if leg_or_beam else ("PLA", PLA_G_PER_CM3)
            grams = round(p.volume / 1000.0 * dens)
            e["printed"] = {"material": mat, "grams": grams, "hours": round(grams / PRINT_G_PER_H, 1)}
            printed_kg += grams / 1000.0
        d, mm = explode(p.label, p, by_child)
        e["explode_dir"], e["explode_mm"] = d, mm
        entries.append(e)
    assert all(e["drives"] in {j["name"] for j in joints} for e in entries if "drives" in e)
    total = (act_kg + printed_kg) * (1 + MISC_FRACTION)
    com = centre_of_mass(parts, entries, cat)
    rr = reach_report()
    for j in joints:
        j["origin_mm"] = [round(v, 1) + 0.0 for v in j["origin_mm"]]
        j["axis"] = [round(v, 4) + 0.0 for v in j["axis"]]
    return {
        "spec_version": "0.2",
        "id": "biped_arms",
        "name": "Daedalus legs with arms",
        "summary": "Two legs with two small arms on the hips and no torso: it squats to pick things off the floor "
                   "or reaches a low table standing.",
        "morphology": "biped_arms",
        "description": (
            "The biped legs (cad/templates/biped.py, imported) with the two 5-joint bimanual arms and 2-finger grippers "
            "(cad/templates/bimanual.py, imported) hung upside down under a shoulder beam bolted to the pelvis front "
            f"(cad/templates/biped_arms.py). Shoulder yaw axes {X_SH:.0f} mm forward of the hip pitch axes and "
            f"{Y_SH:.0f} mm either side of the mid-plane, so a hip swung out 45 deg passes behind the arms and a leg "
            "swinging forward passes inside them; shoulder pitch axis "
            f"{SHOULDER_BUILT[2]:.0f} mm above the floor standing. Built standing straight with the arms in a ready pose "
            f"(upper arm down, forearm {POSE_FOREARM:.0f} deg below horizontal, hand pointing down); every joint is 0 "
            "there. Frame: +X forward, +Y left, +Z up, soles on z = 0; joint origins and axes are in this root frame in "
            "the built pose. Pitch joints about +Y (legs: knee + flexes, hip - swings forward, ankle - lifts the toe; "
            "arms: - raises the link forward); roll about +X (legs) or along the hand (wrist); yaw about +Z; gripper "
            "+ opens. Reach with the hand pointing down (grasp point between the fingertips' middles, 30 mm above the "
            f"surface): floor x = {rr['floor_squat']['x_min_mm']}..{rr['floor_squat']['x_max_mm']} mm in biped's squat "
            f"(hip -95, knee 130, ankle -35; toes at x = {rr['toe_x_mm']:.0f}); a 450 mm table "
            f"x = {rr['table_standing']['x_min_mm']}..{rr['table_standing']['x_max_mm']} mm standing. Actuators are "
            "proxy cylinders of the catalog size, cases fixed to the parent link."),
        "requirements": {
            "task": "Walk to a spot, then pick small objects from the floor in front of the feet (squatting) or from a "
                    "low table about 450 mm high (standing), one or both hands",
            "payload_kg": 0.2,
            "reach_mm": round(L_UPPER + L_FOREARM + L_HAND_GRASP),
            "height_mm": round(legs.PELVIS_TOP),
            "mass_budget_kg": 30,
            "torque_margin_target": 1.5,
        },
        "parts": entries,
        "joints": joints,
        "assets": {"cad_module": "cad/templates/biped_arms.py", "glb": "portal/public/models/biped_arms.glb"},
        "estimates": {
            "total_mass_kg": round(total, 1),
            "actuator_mass_kg": round(act_kg, 2),
            "notes": (f"Catalog actuator masses ({act_kg:.2f} kg) + printed parts ({printed_kg:.2f} kg: legs and "
                      "shoulder beam PA12-CF at ~50 % solid, arms PLA at ~30 % fill, as the biped and two-arm "
                      f"estimates) + {MISC_FRACTION:.0%} for fasteners, bearings and wiring. Payload "
                      "(requirements.payload_kg) is per hand. Standing centre of mass "
                      f"x = {com[0]:.0f} mm, y = {com[1]:.0f} mm, z = {com[2]:.0f} mm; soles span "
                      f"x = {legs.FOOT_X - legs.FOOT_L / 2:.0f}..{legs.FOOT_X + legs.FOOT_L / 2:.0f} mm."),
        },
    }


def centre_of_mass(parts, entries, cat):
    tot = 0.0
    acc = [0.0, 0.0, 0.0]
    by = {e["label"]: e for e in entries}
    for p in parts:
        e = by[p.label]
        kg = cat[e["actuator"]]["mass_kg"] if "actuator" in e else e["printed"]["grams"] / 1000 * (1 + MISC_FRACTION)
        c = p.center(bd.CenterOf.MASS)
        acc = [acc[0] + kg * c.X, acc[1] + kg * c.Y, acc[2] + kg * c.Z]
        tot += kg
    return [a / tot for a in acc]


if __name__ == "__main__":
    if "--spec" in sys.argv:
        spec = spec_dict()
        (REPO / "spec" / "examples" / "biped_arms.robot.json").write_text(json.dumps(spec, indent=2) + "\n")
        print(f"wrote spec/examples/biped_arms.robot.json: {len(spec['parts'])} parts, {len(spec['joints'])} joints, "
              f"{spec['estimates']['total_mass_kg']} kg")
    elif "--reach" in sys.argv:
        print(json.dumps(reach_report(), indent=2))
        print(json.dumps(pick_poses(), indent=2))
    else:
        biped_arms()
