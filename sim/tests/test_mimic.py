"""Contract joint.mimic -> generator drives, and the MuJoCo equality convention the generator writes."""
import math
import sys
from pathlib import Path

import mujoco
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build  # noqa: E402

CAT = {"servo-6kgcm": {"id": "servo-6kgcm", "peak_torque_nm": 0.52, "mass_kg": 0.018, "rated_speed_rpm": 103,
                       "gear_ratio": 288.4, "size_mm": {"diameter": 26, "length": 34}}}


def J(name, typ, parent, child, **kw):
    return {"name": name, "type": typ, "parent": parent, "child": child, "axis": [0, 1, 0], "origin_mm": [0, 0, 0], **kw}


SPEC = {"joints": [
    J("finger_a", "revolute", "palm", "a", limits_deg=[0, 90], actuator="servo-6kgcm"),
    J("finger_b", "revolute", "a", "b", limits_deg=[0, 90], actuator="servo-6kgcm",   # actuator is dropped
      mimic={"joint": "finger_a", "ratio": 0.5, "offset": 10}),
    J("slide_l", "prismatic", "palm", "l", limits_mm=[0, 15], actuator="servo-6kgcm"),
    J("slide_r", "prismatic", "palm", "r", limits_mm=[0, 15]),                         # inferred 1:1
    J("slide_x", "prismatic", "palm", "x", limits_mm=[0, 10], mimic={"joint": "finger_a", "ratio": 0.2}),
]}


def test_spec_mimic_units_and_no_actuator():
    d = build.make_drives(SPEC, CAT, "peak")
    b = d["finger_b"]
    assert b.mimic_of == "finger_a" and b.mimic_source == "spec" and b.actuator is None
    assert math.isclose(b.mimic_ratio, 0.5) and math.isclose(b.mimic_offset, math.radians(10))
    x = d["slide_x"]                                   # 0.2 mm per deg -> m per rad
    assert math.isclose(x.mimic_ratio, 0.2 * 0.001 / (math.pi / 180))


def test_inferred_finger_follower():
    r = build.make_drives(SPEC, CAT, "peak")["slide_r"]
    assert r.mimic_of == "slide_l" and r.mimic_source == "inferred" and r.mimic_ratio == 1.0


def test_mujoco_polycoef_is_offset_then_ratio():
    xml = """<mujoco><worldbody><body><joint name="lead" axis="0 1 0"/><geom size=".1"/>
      <body><joint name="foll" axis="0 1 0"/><geom size=".1"/></body></body></worldbody>
      <equality><joint joint1="foll" joint2="lead" polycoef="0.2 0.5 0 0 0"/></equality>
      <actuator><position joint="lead" kp="50"/></actuator></mujoco>"""
    m = mujoco.MjModel.from_xml_string(xml)
    m.opt.gravity[:] = 0
    dd = mujoco.MjData(m)
    dd.ctrl[0] = 0.3          # the two readings differ here: 0.35 vs 0.56
    for _ in range(3000):
        mujoco.mj_step(m, dd)
    lead, foll = dd.qpos[0], dd.qpos[1]
    # follower = offset + ratio * leader (equality constraints are soft, so ~1 cm-rad of slack)
    assert abs(foll - (0.2 + 0.5 * lead)) < 0.01
    assert abs(foll - (0.5 + 0.2 * lead)) > 0.05         # not the reversed reading
