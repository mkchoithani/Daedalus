"""Daedalus bimanual template: two mirrored 5-joint arms with 2-finger grippers on a printed torso mount.

Each arm: shoulder yaw, shoulder pitch, elbow pitch, wrist pitch, wrist roll, then a 2-finger gripper.
The robot faces +X; its left arm is on +Y. Built in a fixed demo pose; the numbers below are the
parameters. Units: millimetres, degrees, +Z up. Part labels follow docs/architecture.md and equal the
GLB node names and the labels in spec/examples/bimanual.robot.json.

Actuators are proxies: cylinders of the catalog diameter and length (actuators/catalog.json) on the
joint axis. Links stop 0.5 mm short of the actuator bodies at their ends, so nothing shares volume.

    cad run cad/templates/bimanual.py
    cad model export <id> portal/public/models/bimanual.glb
    cad run cad/templates/bimanual.py --spec    # prints the parts and joints for the robot spec
"""
import json
import math
import sys

import build123d as bd
from cad import model

# --- Torso mount -------------------------------------------------------------------------------
BASE_X, BASE_Y, BASE_T = 200.0, 260.0, 12.0     # foot plate the robot stands on
TORSO_X, TORSO_Y, TORSO_H = 100.0, 120.0, 200.0  # torso block above the plate
TORSO_WALL = 4.0                                 # printed shell, open at the bottom (room for electronics)
BEAM_X, BEAM_T = 60.0, 20.0                      # shoulder beam across the top of the torso
ARM_SPACING = 300.0                              # distance between the two shoulder yaw axes

# --- Arm links (mm) ----------------------------------------------------------------------------
L_UPPER = 140.0      # shoulder pitch -> elbow (160 failed shoulder sizing)
L_FOREARM = 140.0    # elbow -> wrist pitch
L_WRIST = 40.0       # wrist pitch -> wrist roll actuator
UPPER_W, UPPER_T = 40.0, 24.0
FOREARM_W, FOREARM_T = 34.0, 20.0
WRIST_W, WRIST_T = 28.0, 18.0
PITCH_CLEAR = 45.0   # shoulder pitch axis height above the bracket base

# --- Demo pose (degrees) -----------------------------------------------------------------------
YAW_IN = 10.0          # each arm turned inward by this much
PITCH_UPPER = -35.0    # absolute pitch of each link above horizontal
PITCH_FOREARM = -10.0
PITCH_WRIST = -60.0
ROLL = 0.0             # wrist roll
FINGER_OPEN = 0.0      # extra finger opening, mm per finger

# --- Actuators: catalog ids and proxy sizes (diameter, length) from actuators/catalog.json -----
# Sizes and the STS3250 entry are from the catalog on wave1/actuators (workstream C, 2026-12-14).
# Servo choice follows C's sizing (rated torque, margin target 1.5): the shoulder pitch needs the
# STS3250 and the elbow the 12 V STS3215, together with the 140 mm upper arm.
ACT = {
    "shoulder_yaw": ("servo-30kgcm", 35.0, 45.2),       # STS3215 12 V; no gravity load
    "shoulder_pitch": ("feetech-sts3250", 35.0, 45.2),  # STS3250, 1.57 N·m rated
    "elbow_pitch": ("servo-30kgcm", 35.0, 45.2),        # STS3215 12 V, 0.98 N·m rated
    "wrist_pitch": ("servo-6kgcm", 26.0, 34.0),         # XL330-M288
    "wrist_roll": ("servo-6kgcm", 26.0, 34.0),
    "gripper": ("servo-6kgcm", 26.0, 34.0),
}
LIMITS = {
    "shoulder_yaw": (-90, 90),
    "shoulder_pitch": (-50, 120),   # the upper link meets the bracket base near -55 (swept)
    "elbow_pitch": (-135, 135),
    "wrist_pitch": (-120, 120),
    "wrist_roll": (-180, 180),
    "finger": (0, 15),              # mm
}

C_STRUCT = "#1C2429"
C_LINK = "#DCE6EA"
C_MOTOR = "#2BA9BF"
C_GRIP = "#A8EDE4"

GAP = 0.5            # clearance between a link end and the actuator body at its joint
SIDES = (("left", 1.0), ("right", -1.0))

# Derived heights
Z_BEAM_TOP = BASE_T + TORSO_H + BEAM_T
Z_YAW_TOP = Z_BEAM_TOP + ACT["shoulder_yaw"][2]
BR_BASE_T = 10.0
Z_SHOULDER = Z_YAW_TOP + BR_BASE_T + PITCH_CLEAR


def _tag(shape, label, color):
    shape.label = label
    shape.color = color
    return shape


# --- Pose math (pure Python, shared by the CAD and the spec) -----------------------------------
def _rz(v, deg):
    a = math.radians(deg)
    return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a), v[2])


def _ry(v, deg):
    a = math.radians(deg)
    return (v[0] * math.cos(a) + v[2] * math.sin(a), v[1], -v[0] * math.sin(a) + v[2] * math.cos(a))


def _rx(v, deg):
    a = math.radians(deg)
    return (v[0], v[1] * math.cos(a) - v[2] * math.sin(a), v[1] * math.sin(a) + v[2] * math.cos(a))


def _add(a, b, k=1.0):
    return (a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2])


def _dir(pitch):
    a = math.radians(pitch)
    return (math.cos(a), 0.0, math.sin(a))


def arm_frames():
    """Joint centres of one arm in its local frame (yaw axis at x = y = 0, before yaw)."""
    shoulder = (0.0, 0.0, Z_SHOULDER)
    elbow = _add(shoulder, _dir(PITCH_UPPER), L_UPPER)
    wrist = _add(elbow, _dir(PITCH_FOREARM), L_FOREARM)
    roll = _add(wrist, _dir(PITCH_WRIST), L_WRIST)           # start of the wrist roll actuator
    palm = _add(roll, _dir(PITCH_WRIST), ACT["wrist_roll"][2])  # back face of the palm
    return dict(shoulder=shoulder, elbow=elbow, wrist=wrist, roll=roll, palm=palm)


def yaw_of(s):
    return -s * YAW_IN   # inward: the left arm (+Y) turns toward -Y


def to_world(p, s):
    q = _rz(p, yaw_of(s))
    return (q[0], q[1] + s * ARM_SPACING / 2, q[2])


def axis_world(v, s):
    return _rz(v, yaw_of(s))


def gripper_axis(v):
    """A vector in the gripper's own frame (X along the wrist, Y across the fingers) in the arm frame."""
    return _ry(_rx(v, ROLL), -PITCH_WRIST)


# --- Geometry ----------------------------------------------------------------------------------
def _link(a, b, pitch, ra, rb, width, thick):
    """Box link between joint centres a and b, trimmed to clear actuator radii ra and rb."""
    length = math.dist(a, b) - (ra + GAP) - (rb + GAP)
    start = _add(a, _dir(pitch), ra + GAP)
    mid = _add(start, _dir(pitch), length / 2)
    return bd.Pos(*mid) * bd.Rot(0, -pitch, 0) * bd.Box(length, width, thick)


def _y_cyl(at, d, length):
    return bd.Pos(*at) * bd.Rot(90, 0, 0) * bd.Cylinder(d / 2, length)


def _bracket():
    """U bracket on top of the yaw actuator: a base plate and two cheeks either side of the pitch servo."""
    d, length = ACT["shoulder_pitch"][1:]
    inner = length / 2 + GAP
    cheek_t = 6.0
    base = bd.Pos(0, 0, Z_YAW_TOP + BR_BASE_T / 2) * bd.Box(40, 2 * (inner + cheek_t), BR_BASE_T)
    cheek_h = PITCH_CLEAR + d / 2
    cz = Z_YAW_TOP + BR_BASE_T + cheek_h / 2
    cheeks = [bd.Pos(0, sgn * (inner + cheek_t / 2), cz) * bd.Box(40, cheek_t, cheek_h) for sgn in (1, -1)]
    return base + cheeks[0] + cheeks[1]


def arm_local(side):
    """Parts of one arm that move with shoulder yaw, in the arm's local frame."""
    f = arm_frames()
    r = {k: v[1] / 2 for k, v in ACT.items()}
    parts = [
        _tag(_bracket(), f"shoulder_bracket_{side}", C_STRUCT),
        _tag(_y_cyl(f["shoulder"], *ACT["shoulder_pitch"][1:]), f"actuator_shoulder_pitch_{side}", C_MOTOR),
        _tag(_link(f["shoulder"], f["elbow"], PITCH_UPPER, r["shoulder_pitch"], r["elbow_pitch"], UPPER_W, UPPER_T),
             f"link_upper_{side}", C_LINK),
        _tag(_y_cyl(f["elbow"], *ACT["elbow_pitch"][1:]), f"actuator_elbow_pitch_{side}", C_MOTOR),
        _tag(_link(f["elbow"], f["wrist"], PITCH_FOREARM, r["elbow_pitch"], r["wrist_pitch"], FOREARM_W, FOREARM_T),
             f"link_forearm_{side}", C_LINK),
        _tag(_y_cyl(f["wrist"], *ACT["wrist_pitch"][1:]), f"actuator_wrist_pitch_{side}", C_MOTOR),
        _tag(_link(f["wrist"], f["roll"], PITCH_WRIST, r["wrist_pitch"], -GAP, WRIST_W, WRIST_T),
             f"link_wrist_{side}", C_LINK),
    ]
    # Wrist roll actuator: coaxial with the wrist link, between the link and the palm.
    rd, rl = ACT["wrist_roll"][1:]
    wrist_place = bd.Pos(*f["roll"]) * bd.Rot(0, -PITCH_WRIST, 0)
    parts.append(_tag(wrist_place * bd.Pos(rl / 2, 0, 0) * bd.Rot(0, 90, 0) * bd.Cylinder(rd / 2, rl),
                      f"actuator_wrist_roll_{side}", C_MOTOR))
    # Gripper, built along +X from the palm's back face, turned by the wrist roll.
    grip = bd.Pos(*f["palm"]) * bd.Rot(0, -PITCH_WRIST, 0) * bd.Rot(ROLL, 0, 0)
    fy = 18.0 + FINGER_OPEN
    parts += [
        _tag(grip * bd.Pos(6, 0, 0) * bd.Box(12, 52, 30), f"gripper_palm_{side}", C_GRIP),
        _tag(grip * bd.Pos(32, fy, 0) * bd.Box(40, 8, 14), f"finger_left_{side}", C_GRIP),
        _tag(grip * bd.Pos(32, -fy, 0) * bd.Box(40, 8, 14), f"finger_right_{side}", C_GRIP),
    ]
    return parts


def bimanual_parts():
    half = ARM_SPACING / 2
    parts = [
        _tag(bd.Pos(0, 0, BASE_T / 2) * bd.Box(BASE_X, BASE_Y, BASE_T), "torso_base", C_STRUCT),
        _tag(bd.Pos(0, 0, BASE_T + TORSO_H / 2) * bd.Box(TORSO_X, TORSO_Y, TORSO_H)
             - bd.Pos(0, 0, BASE_T + (TORSO_H - TORSO_WALL) / 2)
             * bd.Box(TORSO_X - 2 * TORSO_WALL, TORSO_Y - 2 * TORSO_WALL, TORSO_H - TORSO_WALL),
             "torso_block", C_STRUCT),
        _tag(bd.Pos(0, 0, BASE_T + TORSO_H + BEAM_T / 2) * bd.Box(BEAM_X, ARM_SPACING + BEAM_X, BEAM_T),
             "shoulder_beam", C_STRUCT),
    ]
    for side, s in SIDES:
        d, length = ACT["shoulder_yaw"][1:]
        parts.append(_tag(bd.Pos(0, s * half, Z_BEAM_TOP + length / 2) * bd.Cylinder(d / 2, length),
                          f"actuator_shoulder_yaw_{side}", C_MOTOR))
        place = bd.Pos(0, s * half, 0) * bd.Rot(0, 0, yaw_of(s))
        for p in arm_local(side):
            moved = place * p
            moved.label, moved.color = p.label, p.color
            parts.append(moved)
    return parts


@model
def bimanual():
    parts = bimanual_parts()
    labels = [p.label for p in parts]
    assert len(labels) == len(set(labels)), "part labels must be unique"
    bb = bd.Compound(children=parts).bounding_box()
    assert bb.min.Z >= -0.01, "the robot must sit on the table"
    return bd.Compound(children=parts, label="daedalus_bimanual")


# --- Spec fragment -----------------------------------------------------------------------------
def _r(v, nd=1):
    return [round(x, nd) + 0.0 for x in v]


TORSO_EXPLODE = {"torso_base": (0, 0, -1), "torso_block": (0, 0, -1), "shoulder_beam": (0, 0, 1)}


def explode_dir(part, side):
    """Unit vector for the portal's exploded view.

    Torso parts move straight down or up, and so does each shoulder stack (yaw servo, bracket,
    pitch servo). Every other arm part moves from its shoulder pitch axis out through its own
    centre, so the parts of an arm follow the arm's curve: further along the chain, further along
    the arm's direction there.
    """
    if side == "center":
        return list(TORSO_EXPLODE[part.label])
    role = part.label[: -len(side) - 1]
    if role in ("actuator_shoulder_yaw", "shoulder_bracket", "actuator_shoulder_pitch"):
        return [0, 0, 1]
    root = to_world(arm_frames()["shoulder"], dict(SIDES)[side])
    c = part.center()
    v = (c.X - root[0], c.Y - root[1], c.Z - root[2])
    n = math.sqrt(sum(x * x for x in v))
    return [round(x / n, 4) + 0.0 for x in v]


def spec_fragment():
    """Parts (with printed mass estimates) and joints, in the demo pose, for the robot spec."""
    names = {
        "torso_base": "Torso foot plate", "torso_block": "Torso block", "shoulder_beam": "Shoulder beam",
        "shoulder_bracket": "Shoulder bracket", "link_upper": "Upper arm", "link_forearm": "Forearm",
        "link_wrist": "Wrist link", "gripper_palm": "Gripper palm",
        "finger_left": "Left finger", "finger_right": "Right finger",
    }
    parts = []
    for p in bimanual_parts():
        side = next((sd for sd, _ in SIDES if p.label.endswith("_" + sd)), "center")
        role = p.label[: -len(side) - 1] if side != "center" else p.label
        entry = {"label": p.label, "side": side}
        if role.startswith("actuator_"):
            joint = role[len("actuator_"):]
            entry["name"] = f"{joint.replace('_', ' ').capitalize()} servo ({side})"
            entry["layer"] = "actuators"
            entry["actuator"] = ACT[joint][0]
            entry["cad_fidelity"] = "proxy"
        else:
            entry["name"] = names[role] + ("" if side == "center" else f" ({side})")
            entry["layer"] = ("links" if role.startswith("link_") else
                              "gripper" if role.startswith(("gripper_", "finger_")) else "structure")
            cm3 = p.volume / 1000.0
            grams = round(cm3 * 0.42, 0)          # PLA, ~30 % effective fill, as cad/arm.py's estimates
            entry["printed"] = {"material": "PLA", "grams": grams, "hours": round(grams / 23.0, 1)}
        entry["explode_dir"] = explode_dir(p, side)
        parts.append({k: entry[k] for k in ("label", "name", "layer", "side", "actuator", "cad_fidelity", "printed",
                                            "explode_dir")
                      if k in entry})

    f = arm_frames()
    half = ARM_SPACING / 2
    joints = [
        dict(name="torso_mount", type="fixed", parent="torso_base", child="torso_block",
             axis=[0, 0, 1], origin_mm=[0, 0, BASE_T]),
        dict(name="shoulder_beam_mount", type="fixed", parent="torso_block", child="shoulder_beam",
             axis=[0, 0, 1], origin_mm=[0, 0, BASE_T + TORSO_H]),
    ]
    for side, s in SIDES:
        W = lambda key: _r(to_world(f[key], s))
        pitch_axis = _r(axis_world((0, -1, 0), s), 4)   # positive angle raises the arm
        wdir = _dir(PITCH_WRIST)
        yaw_origin = [0.0, s * half, Z_BEAM_TOP]
        joints += [
            dict(name=f"shoulder_yaw_mount_{side}", type="fixed", parent="shoulder_beam",
                 child=f"actuator_shoulder_yaw_{side}", axis=[0, 0, 1], origin_mm=yaw_origin),
            dict(name=f"shoulder_yaw_{side}", type="revolute", parent="shoulder_beam",
                 child=f"shoulder_bracket_{side}", axis=[0, 0, 1], origin_mm=[0.0, s * half, Z_YAW_TOP],
                 limits_deg=list(LIMITS["shoulder_yaw"]), actuator=ACT["shoulder_yaw"][0]),
            dict(name=f"shoulder_pitch_mount_{side}", type="fixed", parent=f"shoulder_bracket_{side}",
                 child=f"actuator_shoulder_pitch_{side}", axis=pitch_axis, origin_mm=W("shoulder")),
            dict(name=f"shoulder_pitch_{side}", type="revolute", parent=f"shoulder_bracket_{side}",
                 child=f"link_upper_{side}", axis=pitch_axis, origin_mm=W("shoulder"),
                 limits_deg=list(LIMITS["shoulder_pitch"]), actuator=ACT["shoulder_pitch"][0]),
            dict(name=f"elbow_pitch_mount_{side}", type="fixed", parent=f"link_upper_{side}",
                 child=f"actuator_elbow_pitch_{side}", axis=pitch_axis, origin_mm=W("elbow")),
            dict(name=f"elbow_pitch_{side}", type="revolute", parent=f"link_upper_{side}",
                 child=f"link_forearm_{side}", axis=pitch_axis, origin_mm=W("elbow"),
                 limits_deg=list(LIMITS["elbow_pitch"]), actuator=ACT["elbow_pitch"][0]),
            dict(name=f"wrist_pitch_mount_{side}", type="fixed", parent=f"link_forearm_{side}",
                 child=f"actuator_wrist_pitch_{side}", axis=pitch_axis, origin_mm=W("wrist")),
            dict(name=f"wrist_pitch_{side}", type="revolute", parent=f"link_forearm_{side}",
                 child=f"link_wrist_{side}", axis=pitch_axis, origin_mm=W("wrist"),
                 limits_deg=list(LIMITS["wrist_pitch"]), actuator=ACT["wrist_pitch"][0]),
            dict(name=f"wrist_roll_mount_{side}", type="fixed", parent=f"link_wrist_{side}",
                 child=f"actuator_wrist_roll_{side}", axis=_r(axis_world(wdir, s), 4), origin_mm=W("roll")),
            dict(name=f"wrist_roll_{side}", type="revolute", parent=f"link_wrist_{side}",
                 child=f"gripper_palm_{side}", axis=_r(axis_world(wdir, s), 4), origin_mm=W("palm"),
                 limits_deg=list(LIMITS["wrist_roll"]), actuator=ACT["wrist_roll"][0]),
        ]
        for finger, sgn in (("left", 1), ("right", -1)):
            across = gripper_axis((0, sgn, 0))
            at = to_world(_add(f["palm"], gripper_axis((12, sgn * 18.0, 0))), s)
            j = dict(name=f"finger_{finger}_slide_{side}", type="prismatic", parent=f"gripper_palm_{side}",
                     child=f"finger_{finger}_{side}", axis=_r(axis_world(across, s), 4), origin_mm=_r(at),
                     limits_deg=list(LIMITS["finger"]))
            if finger == "left":
                j["actuator"] = ACT["gripper"][0]   # one gripper servo drives both fingers (no CAD body yet)
            joints.append(j)
    return {"parts": parts, "joints": joints}


if __name__ == "__main__":
    if "--spec" in sys.argv:
        print(json.dumps(spec_fragment(), indent=2))
    else:
        bimanual()
