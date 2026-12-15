"""Tests on small synthetic fixtures written for these tests (importer/tests/fixtures/).

    uv run --with pytest --with jsonschema --with numpy --with openpyxl --with mujoco==4.1.0 \
        --python 3.12 python -m pytest importer/tests -q
"""
from __future__ import annotations

import importlib.util
import io
import json
import shutil
import sys
import tarfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"
IMPORTER = HERE.parent
sys.path.insert(0, str(IMPORTER))

from core import bom, licence, step  # noqa: E402
from core.fetch import NeedsApproval, classify, fetch, hash_tree  # noqa: E402

spec = importlib.util.spec_from_file_location("daedalus_import", IMPORTER / "import.py")
imp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(imp)


def run(tmp_path, fixture, rid, *extra):
    code = imp.main([str(FIX / fixture), "--id", rid, "--out", str(tmp_path), *extra])
    return code


def load(p: Path):
    return json.loads(p.read_text())


# ------------------------------------------------------------------ licence

@pytest.mark.parametrize("text,spdx,compat", [
    ("GNU GENERAL PUBLIC LICENSE Version 3, 29 June 2007", "GPL-3.0-only", "copyleft_local_only"),
    ("GNU LESSER GENERAL PUBLIC LICENSE Version 2.1", "LGPL-2.1-only", "copyleft_local_only"),
    ("Permission is hereby granted, free of charge, to any person", "MIT", "compatible"),
    ("Redistribution and use in source and binary forms ... Neither the name of", "BSD-3-Clause", "compatible"),
    ("Apache License Version 2.0, January 2004", "Apache-2.0", "compatible"),
    ("Creative Commons Attribution-ShareAlike 4.0 International", "CC-BY-SA-4.0", "copyleft_local_only"),
    ("Creative Commons Attribution 4.0 International", "CC-BY-4.0", "compatible"),
    ("Creative Commons Attribution-NonCommercial 4.0 International", "CC-BY-NC-4.0", "incompatible"),
    ("CERN Open Hardware Licence Version 2 - Strongly Reciprocal", "CERN-OHL-S-2.0", "copyleft_local_only"),
])
def test_licence_text(text, spdx, compat):
    s = licence.spdx_from_text(text)
    assert s == spdx
    assert licence.COMPAT[s] == compat


def test_licence_metadata_and_most_restrictive_wins(tmp_path):
    (tmp_path / "LICENSE").write_text("Permission is hereby granted, free of charge, to any person")
    (tmp_path / "debian").mkdir()
    (tmp_path / "debian" / "copyright").write_text("Files: *\nLicense: GPL-3.0\n")
    r = licence.detect(tmp_path)
    assert r.spdx == "GPL-3.0-only" and r.compat == "copyleft_local_only"
    assert any("most restrictive" in n for n in r.notes)


def test_licence_unrecognised_text_is_unknown(tmp_path):
    (tmp_path / "LICENSE").write_text("All rights reserved. Ask us.")
    assert licence.detect(tmp_path).compat == "unknown"


def test_unknown_licence_stops_and_writes_nothing(tmp_path, capsys):
    assert run(tmp_path, "nolicence", "nolic") == imp.EXIT_LICENCE
    assert not (tmp_path / "nolic" / "nolic.imported.robot.json").exists()
    assert not (tmp_path / "nolic" / "import_report.json").exists()
    assert "STOP" in capsys.readouterr().err


def test_user_confirmed_licence(tmp_path):
    assert run(tmp_path, "nolicence", "nolic", "--license", "MIT") == 0
    s = load(tmp_path / "nolic" / "nolic.imported.robot.json")
    assert s["provenance"]["license"] == "MIT"


# ------------------------------------------------------------------ fetch / hash

def test_hashes_and_kinds():
    files = {f["path"]: f for f in hash_tree(FIX / "tiny_arm")}
    assert files["tiny_arm.urdf"]["kind"] == "urdf"
    assert files["meshes/forearm.stl"]["kind"] == "mesh"
    assert files["bom.csv"]["kind"] == "bom"
    assert all(len(f["sha256"]) == 64 for f in files.values())


def test_classify_and_download_needs_approval(tmp_path):
    assert classify("https://github.com/owner/repo") == "git"
    assert classify("https://example.com/design.zip") == "archive"
    assert classify(str(FIX / "tiny_arm")) == "local"
    with pytest.raises(NeedsApproval) as e:
        fetch("https://example.invalid/design.zip", tmp_path / "x", approved=False)
    assert "approval" in str(e.value)


def test_archive_is_pinned_by_hash(tmp_path):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        t.add(FIX / "tiny_arm", arcname="tiny_arm-main")
    arc = tmp_path / "tiny_arm.tar.gz"
    arc.write_bytes(buf.getvalue())
    got = fetch(str(arc), tmp_path / "src")
    assert got.commit.startswith("sha256:") and (got.root / "tiny_arm.urdf").exists()


# ------------------------------------------------------------------ URDF

@pytest.fixture
def arm(tmp_path):
    assert run(tmp_path, "tiny_arm", "tiny_arm") == 0
    d = tmp_path / "tiny_arm"
    return load(d / "tiny_arm.imported.robot.json"), load(d / "import_report.json")


def test_urdf_spec_valid_with_provenance(arm):
    s, r = arm
    assert r["validation"] == {"valid": True, "errors": []}
    assert s["provenance"]["license"] == "MIT" and s["provenance"]["license_compat"] == "compatible"
    assert {f["path"] for f in s["provenance"]["files"]} >= {"tiny_arm.urdf", "bom.csv", "meshes/forearm.stl"}
    assert s["parts"][1]["source"] == {"file": "tiny_arm.urdf", "original_label": "upperArm"}
    assert s["parts"][1]["label"] == "upper_arm"


def test_urdf_joints_in_root_frame(arm):
    s, _ = arm
    j = {x["name"]: x for x in s["joints"]}
    assert j["shoulder_yaw"]["origin_mm"] == [0.0, 0.0, 100.0]
    assert j["shoulder_yaw"]["limits_deg"] == [-90.0, 90.0]
    # elbow frame is rolled +90° about X: its local Z axis is world -Y
    assert j["elbow"]["origin_mm"] == [0.0, 0.0, 300.0]
    assert j["elbow"]["axis"] == [0.0, -1.0, 0.0]
    # wrist sits 150 mm along the elbow frame's Y, which is world Z
    assert j["wrist"]["origin_mm"] == [0.0, 0.0, 450.0]
    assert j["wrist"]["type"] == "revolute" and "limits_deg" not in j["wrist"]  # continuous: no limits invented
    assert j["finger_left_joint"]["limits_mm"] == [0.0, 20.0]


def test_urdf_mimic_and_world_dropped(arm):
    s, r = arm
    j = {x["name"]: x for x in s["joints"]}
    assert j["finger_right_joint"]["mimic"] == {"joint": "finger_left_joint", "ratio": 1.0, "offset": 1.0}
    assert "world" not in {p["label"] for p in s["parts"]}
    assert r["floating_base"]["value"] is False


def test_urdf_mass_height_layers(arm):
    s, r = arm
    assert s["estimates"]["total_mass_kg"] == pytest.approx(1.94)
    assert s["requirements"]["height_mm"] == pytest.approx(450.0)  # forearm mesh top
    layers = {p["label"]: p["layer"] for p in s["parts"]}
    assert layers["base_link"] == "structure" and layers["finger_left"] == "gripper"
    assert all("layer_confidence" in p for p in r["parts"])
    assert r["parts"][1]["inertia_kg_m2"][0] == pytest.approx(0.002)


def test_actuator_matching(arm):
    s, r = arm
    j = {x["name"]: x for x in s["joints"]}
    assert j["shoulder_yaw"]["actuator"] == "myactuator-x8-120"  # by the transmission's product name
    assert "actuator" not in j["elbow"]  # 7 N·m: nothing in the catalog within 10 %
    um = {u["joint"]: u for u in r["actuators"]["unmatched"]}
    assert um["elbow"]["candidates"]
    assert "finger_right_joint" not in um  # mimic joints have no actuator
    mentions = {m["actuator"] for m in r["actuators"]["bom_mentions"]}
    assert mentions == {"myactuator-x8-120", "feetech-sts3250"}


def test_compatible_commit_source_writes_attribution(tmp_path):
    assert run(tmp_path, "tiny_arm", "tiny_arm", "--commit-source") == 0
    src = tmp_path / "tiny_arm" / "source"
    assert (src / "tiny_arm.urdf").exists() and "MIT" in (src / "ATTRIBUTION.md").read_text()


# ------------------------------------------------------------------ MJCF

@pytest.fixture
def biped(tmp_path):
    assert run(tmp_path, "tiny_biped", "tiny_biped") == 0
    d = tmp_path / "tiny_biped" / "_local"  # GPL: outputs stay local
    assert not (tmp_path / "tiny_biped" / "tiny_biped.imported.robot.json").exists()
    return load(d / "tiny_biped.imported.robot.json"), load(d / "import_report.json")


def test_mjcf_copyleft_local_and_valid(biped):
    s, r = biped
    assert s["provenance"]["license_compat"] == "copyleft_local_only"
    assert r["validation"]["valid"], r["validation"]["errors"]
    assert s["morphology"] == "biped" and r["floating_base"]["value"] is True


def test_mjcf_frames_limits_and_defaults(biped):
    s, r = biped
    j = {x["name"]: x for x in s["joints"]}
    assert j["left_knee"]["origin_mm"] == [0.0, 80.0, -250.0]
    assert j["right_hip_roll"]["origin_mm"] == [0.0, -80.0, -50.0]
    assert j["left_knee"]["limits_deg"] == pytest.approx([0.0, 143.239], abs=1e-3)
    assert j["left_ankle_pitch"]["limits_deg"] == pytest.approx([-57.296, 57.296], abs=1e-3)  # from the default class
    # two joints in one body: a virtual link between them, reported
    assert j["left_hip_roll"]["child"] == "left_thigh_v1" and j["left_hip_pitch"]["parent"] == "left_thigh_v1"
    assert any("virtual" in n for n in r["notes"])


def test_mjcf_mass_height_actuators(biped):
    s, r = biped
    assert s["estimates"]["total_mass_kg"] == pytest.approx(7.2)
    assert s["requirements"]["height_mm"] == pytest.approx(530.0)
    j = {x["name"]: x for x in s["joints"]}
    assert j["left_hip_pitch"]["actuator"] == "myactuator-x6-60"  # forcerange 60 N·m, matched by specs
    m = {x["joint"]: x for x in r["actuators"]["matched"]}
    assert m["left_hip_pitch"]["by"] == "specs" and m["left_hip_pitch"]["confidence"] == "medium"
    um = {x["joint"]: x for x in r["actuators"]["unmatched"]}
    assert um["left_knee"]["source_effort"] == pytest.approx(120.0)  # motor ctrlrange x gear
    assert any("no torque" in g for g in r["gaps"])


# ------------------------------------------------------------------ BOM, KiCad, STEP

def test_bom_csv():
    r = bom.read_table(FIX / "tiny_arm" / "bom.csv")
    assert r["read"] and r["unmapped_columns"] == ["Notes"]
    it = {i["item"]: i for i in r["items"]}
    assert it["Shoulder actuator"] == {"line": 2, "item": "Shoulder actuator", "qty": 1, "part_number": "RMD-X8-P20-120-E",
                                       "link": "https://example.com/x8", "unit_price": 389.0, "currency": "USD"}
    assert it["M3x8 screw"]["qty"] == 12
    assert "line 5: no quantity" in r["problems"]


def test_bom_xlsx(tmp_path):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.append(["My robot parts"])
    ws.append(["Description", "Quantity", "MPN", "Price", "URL"])
    ws.append(["Bearing 608", 4, "608-2RS", 1.2, "https://example.com/608"])
    p = tmp_path / "parts.xlsx"
    wb.save(p)
    r = bom.read_table(p)
    assert r["read"] and r["header_row"] == 2
    assert r["items"][0]["qty"] == 4 and r["items"][0]["part_number"] == "608-2RS"


def test_kicad_bom_fields():
    r = bom.read_kicad(FIX / "pcb" / "board.kicad_sch")
    assert r["read"] and r["excluded_from_bom"] == 1
    (item,) = r["items"]  # power symbols skipped, R1+R2 grouped
    assert item["qty"] == 2 and item["references"] == ["R1", "R2"] and item["part_number"] == "C25804"
    assert not bom.read_kicad(FIX / "pcb" / "board.kicad_pcb")["read"]


def test_step_scan_and_step_only_spec(tmp_path):
    r = step.scan(FIX / "pcb" / "assembly.step")
    assert r["assemblies"] == ["Gripper Assembly"]
    assert {p["name"]: p["instances"] for p in r["parts"]} == {"Finger": 2, "Servo Horn": 1}
    assert run(tmp_path, "pcb", "pcb_demo") == 0
    s = load(tmp_path / "pcb_demo" / "pcb_demo.imported.robot.json")
    rep = load(tmp_path / "pcb_demo" / "import_report.json")
    assert [p["label"] for p in s["parts"]] == ["finger", "servo_horn"] and s["joints"] == []
    assert rep["validation"]["valid"] and rep["kicad_bom"][0]["qty"] == 2
    assert any("STEP carries no kinematics" in g for g in rep["gaps"])


def test_xacro_reported_not_guessed(tmp_path):
    src = tmp_path / "x"
    shutil.copytree(FIX / "nolicence", src)
    (src / "robot.urdf").write_text('<robot xmlns:xacro="http://ros.org/wiki/xacro" name="r"><xacro:macro name="m"/></robot>')
    assert imp.main([str(src), "--id", "xac", "--out", str(tmp_path / "o"), "--license", "MIT"]) == imp.EXIT_NOTHING
    rep = load(tmp_path / "o" / "xac" / "import_report.json")
    assert "xacro" in " ".join(rep["readers"]["robot.urdf"]["unread"])
