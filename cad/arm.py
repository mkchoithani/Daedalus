"""Daedalus reference arm: a simple 4-DOF tabletop arm (base yaw, shoulder, elbow, wrist) with a 2-finger gripper.

Every part carries a label so the web portal can group parts into layers (structure, links, motors, gripper).
The arm is built in a fixed demo pose; link lengths and angles are the tunable parameters below.
Units: millimetres, +Z up. Export for the portal:

    cad model export <id> ../portal/public/models/arm.glb
"""
import math

import build123d as bd
from cad import model

# Link lengths (mm)
L_UPPER = 160.0      # shoulder -> elbow
L_FOREARM = 140.0    # elbow -> wrist
L_WRIST = 50.0       # wrist -> gripper palm

# Demo pose: absolute pitch of each link above horizontal (degrees)
PITCH_UPPER = 65.0
PITCH_FOREARM = -15.0
PITCH_WRIST = -75.0

SHOULDER_Z = 90.0    # shoulder axis height above the table

C_STRUCT = "#1C2429"
C_LINK = "#DCE6EA"
C_MOTOR = "#2BA9BF"
C_GRIP = "#A8EDE4"


def _tag(shape, label, color):
    shape.label = label
    shape.color = color
    return shape


def _along(start, pitch_deg, length):
    """End point of a segment from `start`, pitched `pitch_deg` above +X in the XZ plane."""
    a = math.radians(pitch_deg)
    return (start[0] + length * math.cos(a), start[1], start[2] + length * math.sin(a))


def _link(start, pitch_deg, length, width, thick, label):
    """A box link whose long axis runs from `start` along the pitch direction."""
    a = math.radians(pitch_deg)
    mid = (start[0] + length / 2 * math.cos(a), start[1], start[2] + length / 2 * math.sin(a))
    box = bd.Box(length, width, thick)
    return _tag(bd.Pos(*mid) * bd.Rot(0, -pitch_deg, 0) * box, label, C_LINK)


def _motor(at, radius, length, label):
    """A servo body as a cylinder whose axis is the joint axis (+Y)."""
    cyl = bd.Cylinder(radius, length)
    return _tag(bd.Pos(*at) * bd.Rot(90, 0, 0) * cyl, label, C_MOTOR)


def arm_parts():
    parts = [
        _tag(bd.Pos(0, 0, 10) * bd.Cylinder(60, 20), "base_plate", C_STRUCT),
        _tag(bd.Pos(0, 0, 35) * bd.Cylinder(45, 30), "turntable", C_STRUCT),
        _tag(bd.Pos(0, 0, 50) * bd.Cylinder(26, 12), "actuator_base_yaw", C_MOTOR),
        _tag(bd.Pos(0, 0, 75) * bd.Box(56, 70, 50), "shoulder_bracket", C_STRUCT),
    ]
    shoulder = (0.0, 0.0, SHOULDER_Z)
    elbow = _along(shoulder, PITCH_UPPER, L_UPPER)
    wrist = _along(elbow, PITCH_FOREARM, L_FOREARM)
    palm = _along(wrist, PITCH_WRIST, L_WRIST)

    parts += [
        _motor(shoulder, 22, 80, "actuator_shoulder_pitch"),
        _link(shoulder, PITCH_UPPER, L_UPPER, 40, 24, "link_upper"),
        _motor(elbow, 18, 60, "actuator_elbow_pitch"),
        _link(elbow, PITCH_FOREARM, L_FOREARM, 34, 20, "link_forearm"),
        _motor(wrist, 14, 48, "actuator_wrist_pitch"),
        _link(wrist, PITCH_WRIST, L_WRIST, 28, 18, "link_wrist"),
    ]

    # Gripper, built along +X from its own origin, then turned to the wrist direction.
    place = bd.Pos(*palm) * bd.Rot(0, -PITCH_WRIST, 0)
    parts += [
        _tag(place * bd.Pos(6, 0, 0) * bd.Box(12, 52, 30), "gripper_palm", C_GRIP),
        _tag(place * bd.Pos(30, 18, 0) * bd.Box(40, 8, 14), "finger_left", C_GRIP),
        _tag(place * bd.Pos(30, -18, 0) * bd.Box(40, 8, 14), "finger_right", C_GRIP),
    ]
    return parts


@model
def arm():
    parts = arm_parts()
    bb = bd.Compound(children=parts).bounding_box()
    assert bb.min.Z >= -0.01, "arm must sit on the table"
    return bd.Compound(children=parts, label="daedalus_arm")


if __name__ == "__main__":
    arm()
