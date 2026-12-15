#!/usr/bin/env python3
"""Portal fixture: a simple expressive head (boxes and spheres) so the portal's mechanical-face controls
can be built and tested before the real module (wave3/expressive-head) lands.

Writes:
  portal/public/fixtures/expressive_head_fixture.glb
  portal/src/fixtures/robots/expressive_head.robot.json

CAD frame: mm, +X forward, +Z up (the same as every Daedalus GLB: the root node turns it to +Y up).
Not a design: proportions are rough. Run: python3 portal/scripts/make_head_fixture.py
"""
import json, math, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GLB_OUT = ROOT / "public/fixtures/expressive_head_fixture.glb"
SPEC_OUT = ROOT / "src/fixtures/robots/expressive_head.robot.json"

COLORS = {
    "structure": (0.11, 0.14, 0.16), "links": (0.86, 0.90, 0.92), "actuators": (0.17, 0.66, 0.75),
    "sensors": (0.95, 0.96, 0.97), "skin": (0.91, 0.79, 0.72), "iris": (0.05, 0.08, 0.09),
}

# label, layer, shape, centre (mm), size (box: dx,dy,dz; sphere: radius), name
PARTS = [
    ("neck_mount", "structure", "box", (-10, 0, 15), (60, 60, 30), "Neck mount"),
    ("skull", "structure", "box", (-5, 0, 120), (130, 140, 160), "Skull frame"),
    ("eye_left", "sensors", "sphere", (62, 32, 135), 15, "Left eye (camera)"),
    ("eye_right", "sensors", "sphere", (62, -32, 135), 15, "Right eye"),
    ("pupil_left", "iris", "sphere", (74, 32, 135), 6.5, "Left pupil (camera lens)"),
    ("pupil_right", "iris", "sphere", (74, -32, 135), 6.5, "Right pupil (camera lens)"),
    ("eyelid_left", "links", "box", (70, 32, 151), (12, 36, 9), "Left upper eyelid"),
    ("eyelid_right", "links", "box", (70, -32, 151), (12, 36, 9), "Right upper eyelid"),
    ("brow_carrier_left", "structure", "box", (60, 34, 170), (4, 10, 4), "Left brow carrier"),
    ("brow_carrier_right", "structure", "box", (60, -34, 170), (4, 10, 4), "Right brow carrier"),
    ("brow_left", "links", "box", (66, 34, 170), (8, 42, 7), "Left brow"),
    ("brow_right", "links", "box", (66, -34, 170), (8, 42, 7), "Right brow"),
    ("nose", "skin", "box", (70, 0, 110), (16, 16, 24), "Nose"),
    ("cheek_left", "skin", "box", (63, 50, 106), (6, 22, 26), "Left cheek pad"),
    ("cheek_right", "skin", "box", (63, -50, 106), (6, 22, 26), "Right cheek pad"),
    ("upper_lip", "skin", "box", (65, 0, 84), (10, 52, 7), "Upper lip"),
    ("lip_corner_left", "skin", "box", (65, 31, 80), (9, 12, 6), "Left lip corner"),
    ("lip_corner_right", "skin", "box", (65, -31, 80), (9, 12, 6), "Right lip corner"),
    ("jaw", "links", "box", (40, 0, 54), (50, 92, 20), "Jaw"),
]
ACTUATED = [  # joint, actuator part centre
    ("jaw_pitch", (0, 0, 70)), ("eye_yaw_left", (25, 22, 140)), ("eyelid_left", (25, 40, 158)), ("eyelid_right", (25, -40, 158)),
    ("brow_raise_left", (25, 34, 178)), ("brow_raise_right", (25, -34, 178)), ("brow_tilt_left", (40, 34, 182)), ("brow_tilt_right", (40, -34, 182)),
    ("lip_corner_left", (30, 30, 90)), ("lip_corner_right", (30, -30, 90)),
]
for joint, c in ACTUATED:
    PARTS.append((f"actuator_{joint}", "actuators", "box", c, (14, 12, 22), f"{joint.replace('_', ' ').capitalize()} servo"))

# name, type, parent, child, axis, origin, limits
JOINTS = [
    ("neck_skull", "fixed", "neck_mount", "skull", (0, 0, 1), (-5, 0, 40), None),
    ("eye_yaw_left", "revolute", "skull", "eye_left", (0, 0, 1), (62, 32, 135), (-30, 30)),
    ("eye_yaw_right", "revolute", "skull", "eye_right", (0, 0, 1), (62, -32, 135), (-30, 30)),
    ("pupil_mount_left", "fixed", "eye_left", "pupil_left", (0, 0, 1), (62, 32, 135), None),
    ("pupil_mount_right", "fixed", "eye_right", "pupil_right", (0, 0, 1), (62, -32, 135), None),
    ("eyelid_left", "revolute", "skull", "eyelid_left", (0, 1, 0), (62, 32, 135), (-30, 60)),
    ("eyelid_right", "revolute", "skull", "eyelid_right", (0, 1, 0), (62, -32, 135), (-30, 60)),
    ("brow_raise_left", "prismatic", "skull", "brow_carrier_left", (0, 0, 1), (60, 34, 170), (-8, 10)),
    ("brow_raise_right", "prismatic", "skull", "brow_carrier_right", (0, 0, 1), (60, -34, 170), (-8, 10)),
    ("brow_tilt_left", "revolute", "brow_carrier_left", "brow_left", (1, 0, 0), (66, 34, 170), (-25, 25)),
    ("brow_tilt_right", "revolute", "brow_carrier_right", "brow_right", (1, 0, 0), (66, -34, 170), (-25, 25)),
    ("jaw_pitch", "revolute", "skull", "jaw", (0, 1, 0), (5, 0, 60), (0, 25)),
    ("lip_corner_left", "prismatic", "skull", "lip_corner_left", (0, 0, 1), (65, 31, 80), (-9, 10)),
    ("lip_corner_right", "prismatic", "skull", "lip_corner_right", (0, 0, 1), (65, -31, 80), (-9, 10)),
    ("nose_mount", "fixed", "skull", "nose", (0, 0, 1), (62, 0, 110), None),
    ("cheek_mount_left", "fixed", "skull", "cheek_left", (0, 0, 1), (60, 50, 106), None),
    ("cheek_mount_right", "fixed", "skull", "cheek_right", (0, 0, 1), (60, -50, 106), None),
    ("upper_lip_mount", "fixed", "skull", "upper_lip", (0, 0, 1), (60, 0, 84), None),
]
for joint, c in ACTUATED:
    JOINTS.append((f"actuator_{joint}_mount", "fixed", "skull", f"actuator_{joint}", (0, 0, 1), c, None))

# FACS action units (Ekman): joint position at full intensity (deg or mm).
AUS = [
    (1, "Inner brow raiser", {"brow_raise_left": 5, "brow_raise_right": 5, "brow_tilt_left": -14, "brow_tilt_right": 14}),
    (2, "Outer brow raiser", {"brow_raise_left": 4, "brow_raise_right": 4, "brow_tilt_left": 9, "brow_tilt_right": -9}),
    (4, "Brow lowerer", {"brow_raise_left": -6, "brow_raise_right": -6, "brow_tilt_left": 18, "brow_tilt_right": -18}),
    (5, "Upper lid raiser", {"eyelid_left": -24, "eyelid_right": -24}),
    (6, "Cheek raiser", {"eyelid_left": 14, "eyelid_right": 14}),
    (7, "Lid tightener", {"eyelid_left": 22, "eyelid_right": 22}),
    (12, "Lip corner puller", {"lip_corner_left": 8, "lip_corner_right": 8}),
    (15, "Lip corner depressor", {"lip_corner_left": -7, "lip_corner_right": -7}),
    (26, "Jaw drop", {"jaw_pitch": 20}),
    (43, "Eyes closed", {"eyelid_left": 58, "eyelid_right": 58}),
    (61, "Eyes turn left", {"eye_yaw_left": 25}),
]
EMOTIONS = {
    "neutral": {},
    "happy": {"6": 0.6, "12": 1.0, "26": 0.25},
    "sad": {"1": 0.9, "4": 0.35, "15": 1.0, "43": 0.25},
    "surprised": {"1": 1.0, "2": 1.0, "5": 1.0, "26": 0.9},
    "angry": {"4": 1.0, "7": 0.8, "15": 0.4},
    "thinking": {"4": 0.3, "61": 0.8, "15": 0.15},
    "sleepy": {"43": 0.75, "26": 0.15},
}


def box(sx, sy, sz):
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    faces = [((1, 0, 0), [(hx, -hy, -hz), (hx, hy, -hz), (hx, hy, hz), (hx, -hy, hz)]),
             ((-1, 0, 0), [(-hx, hy, -hz), (-hx, -hy, -hz), (-hx, -hy, hz), (-hx, hy, hz)]),
             ((0, 1, 0), [(hx, hy, -hz), (-hx, hy, -hz), (-hx, hy, hz), (hx, hy, hz)]),
             ((0, -1, 0), [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, -hy, hz), (-hx, -hy, hz)]),
             ((0, 0, 1), [(-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]),
             ((0, 0, -1), [(-hx, hy, -hz), (hx, hy, -hz), (hx, -hy, -hz), (-hx, -hy, -hz)])]
    pos, nor, idx = [], [], []
    for n, quad in faces:
        b = len(pos)
        pos += quad; nor += [n] * 4; idx += [b, b + 1, b + 2, b, b + 2, b + 3]
    return pos, nor, idx


def sphere(r, seg=20, rings=14):
    pos, nor, idx = [], [], []
    for i in range(rings + 1):
        th = math.pi * i / rings
        for j in range(seg + 1):
            ph = 2 * math.pi * j / seg
            n = (math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th))
            pos.append(tuple(r * c for c in n)); nor.append(n)
    for i in range(rings):
        for j in range(seg):
            a, b = i * (seg + 1) + j, (i + 1) * (seg + 1) + j
            idx += [a, b, a + 1, b, b + 1, a + 1]
    return pos, nor, idx


def main():
    buf = bytearray()
    views, accessors, meshes, materials, nodes = [], [], [], [], []
    mat_index = {}

    def material(key):
        if key not in mat_index:
            r, g, b = COLORS[key]
            mat_index[key] = len(materials)
            materials.append({"name": key, "pbrMetallicRoughness": {"baseColorFactor": [r, g, b, 1], "metallicFactor": 0.05, "roughnessFactor": 0.55}})
        return mat_index[key]

    def add(data: bytes, target):
        while len(buf) % 4:
            buf.append(0)
        views.append({"buffer": 0, "byteOffset": len(buf), "byteLength": len(data), "target": target})
        buf.extend(data)
        return len(views) - 1

    for label, layer, shape, c, size, _ in PARTS:
        pos, nor, idx = box(*size) if shape == "box" else sphere(size)
        pv = add(struct.pack(f"<{len(pos) * 3}f", *[v for p in pos for v in p]), 34962)
        nv = add(struct.pack(f"<{len(nor) * 3}f", *[v for n in nor for v in n]), 34962)
        iv = add(struct.pack(f"<{len(idx)}H", *idx), 34963)
        xs, ys, zs = zip(*pos)
        accessors += [
            {"bufferView": pv, "componentType": 5126, "count": len(pos), "type": "VEC3", "min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]},
            {"bufferView": nv, "componentType": 5126, "count": len(nor), "type": "VEC3"},
            {"bufferView": iv, "componentType": 5123, "count": len(idx), "type": "SCALAR"},
        ]
        a = len(accessors) - 3
        meshes.append({"name": label, "primitives": [{"attributes": {"POSITION": a, "NORMAL": a + 1}, "indices": a + 2, "material": material(layer)}]})
        nodes.append({"name": label, "mesh": len(meshes) - 1, "translation": list(map(float, c))})

    root = {"name": "daedalus_expressive_head", "rotation": [-0.7071067811865476, 0, 0, 0.7071067811865476], "children": list(range(1, len(nodes) + 1))}
    gltf = {
        "asset": {"version": "2.0", "generator": "Daedalus portal fixture (make_head_fixture.py)"},
        "scene": 0, "scenes": [{"name": "daedalus_expressive_head", "nodes": [0]}],
        "nodes": [root] + nodes, "meshes": meshes, "materials": materials,
        "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(buf)}],
    }
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    while len(buf) % 4:
        buf.append(0)
    glb = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
    glb += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(buf), 0x004E4942) + bytes(buf)
    GLB_OUT.parent.mkdir(parents=True, exist_ok=True)
    GLB_OUT.write_bytes(glb)

    parts = []
    for label, layer, shape, c, size, name in PARTS:
        p = {"label": label, "name": name, "layer": "sensors" if layer == "iris" else layer, "side": "left" if label.endswith("_left") else "right" if label.endswith("_right") else "center"}
        if layer == "actuators":
            p.update({"actuator": "servo-6kgcm", "drives": label.removeprefix("actuator_"), "cad_fidelity": "proxy"})
        parts.append(p)
    joints = []
    for name, typ, parent, child, axis, origin, limits in JOINTS:
        j = {"name": name, "type": typ, "parent": parent, "child": child, "axis": list(axis), "origin_mm": list(map(float, origin))}
        if limits:
            j["limits_mm" if typ == "prismatic" else "limits_deg"] = list(limits)
        if any(name == a for a, _ in ACTUATED):
            j["actuator"] = "servo-6kgcm"
        if name == "eye_yaw_right":
            j["mimic"] = {"joint": "eye_yaw_left", "ratio": 1.0}
        joints.append(j)
    spec = {
        "spec_version": "0.2", "id": "expressive_head_fixture", "name": "Expressive head (sample)", "morphology": "head",
        "summary": "A sample expressive head: eyes, lids, brows, jaw and lip corners driven by facial action units.",
        "description": "Portal fixture from portal/scripts/make_head_fixture.py, standing in for wave3/expressive-head. Not a design.",
        "requirements": {"height_mm": 200, "task": "Show emotions with a mechanical face"},
        "parts": parts, "joints": joints,
        "assets": {"cad_module": "portal/scripts/make_head_fixture.py", "glb": "portal/public/fixtures/expressive_head_fixture.glb"},
        "expressions": {
            "action_units": [{"au": au, "name": n, "drives": [{"joint": j, "at_full": v} for j, v in d.items()]} for au, n, d in AUS],
            "emotions": EMOTIONS,
        },
    }
    SPEC_OUT.parent.mkdir(parents=True, exist_ok=True)
    SPEC_OUT.write_text(json.dumps(spec, indent=2) + "\n")
    print(f"wrote {GLB_OUT.relative_to(ROOT)} ({len(glb)} bytes) and {SPEC_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
