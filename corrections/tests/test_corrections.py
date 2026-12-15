"""uv run --with pytest --with jsonschema --with mujoco --with numpy python -m pytest corrections/tests -q"""
import json
import shutil
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

import apply as applymod
import check as checkmod
import report as reportmod
from common import REPO, merge, ptr_get, ptr_set, snake
from checks.licence import classify

FIX = Path(__file__).resolve().parents[1] / "fixtures"
SCHEMA = json.loads((REPO / "spec" / "corrections.schema.json").read_text())


@pytest.fixture()
def broken(tmp_path):
    d = tmp_path / "broken_arm"
    shutil.copytree(FIX / "broken_arm", d)
    (d / "corrections.json").unlink(missing_ok=True)
    return d / "broken_arm.imported.robot.json"


def run(spec, **kw):
    kw.setdefault("skip", ("interference",))
    return checkmod.check(spec, verbose=False, **kw)["doc"]


def ids(doc):
    return {c["id"] for c in doc["corrections"]}


def test_broken_arm_finds_every_kind(broken):
    doc = run(broken)
    assert not list(Draft202012Validator(SCHEMA).iter_errors(doc))
    got = ids(doc)
    for want in ["sizing-shoulder_pitch", "sizing-shoulder_pitch-body", "kinematics-limits-reversed-base_yaw",
                 "kinematics-axis-unit-wrist_pitch", "mass-missing-link_upper", "mass-implausible-link_forearm",
                 "mass-actuator-vs-catalog-actuator_elbow_pitch", "mass-estimate-actuators", "naming-side-finger_left",
                 "licence-compat-wrong", "licence-not-pinned", "bom-extra-led_ring", "bom-missing-shoulder_bracket",
                 "bom-qty-finger", "assets-missing-cad_module"]:
        assert want in got, want
    assert any(i.startswith("validate-parts-10-label") for i in got)
    by = {c["id"]: c for c in doc["corrections"]}
    assert by["kinematics-limits-reversed-base_yaw"]["after"] == [-170, 170]
    assert by["mass-implausible-link_forearm"]["after"] == pytest.approx(0.036)
    assert by["licence-compat-wrong"]["after"] == "copyleft_local_only"
    assert by["sizing-shoulder_pitch"]["before"] == "servo-6kgcm"
    assert by["sizing-shoulder_pitch"]["after"] and by["sizing-shoulder_pitch"]["after"] != "servo-6kgcm"
    assert by["bom-qty-finger"]["evidence"]["value"] == 3 and by["bom-qty-finger"]["evidence"]["limit"] == 2
    for c in doc["corrections"]:                     # every finding is explained and has evidence
        assert len(c["reason"]) > 30 and c["evidence"]["check"]


def test_rerun_is_stable_and_keeps_decisions(broken):
    doc = run(broken)
    out = broken.with_name("corrections.json")
    for c in doc["corrections"]:
        if c["id"] == "kinematics-limits-reversed-base_yaw":
            c.update(status="accepted", decided_by="tester", decided_at="2026-12-14T00:00:00Z")
        if c["id"] == "naming-side-finger_left":
            c.update(status="rejected", note="label is wrong, not side")
    out.write_text(json.dumps(doc))
    doc2 = run(broken)
    assert [c["id"] for c in doc2["corrections"]] == [c["id"] for c in doc["corrections"]]
    by = {c["id"]: c for c in doc2["corrections"]}
    assert by["kinematics-limits-reversed-base_yaw"]["status"] == "accepted"
    assert by["kinematics-limits-reversed-base_yaw"]["decided_by"] == "tester"
    assert by["naming-side-finger_left"]["status"] == "rejected"
    # Skipping a check keeps its entries untouched.
    doc3 = run(broken, skip=("interference", "sizing"))
    assert "sizing-shoulder_pitch" in ids(doc3)


def test_merge_reopens_when_fix_changes():
    old = [{"id": "a", "severity": "error", "category": "mass", "target": {"kind": "part", "ref": "x"},
            "before": 1, "after": 2, "reason": "r", "evidence": {"check": "mass"}, "status": "accepted"},
           {"id": "gone", "severity": "error", "category": "mass", "target": {"kind": "part", "ref": "y"},
            "reason": "r", "evidence": {"check": "mass"}, "status": "proposed"},
           {"id": "kept", "severity": "error", "category": "mass", "target": {"kind": "part", "ref": "z"},
            "reason": "r", "evidence": {"check": "mass"}, "status": "rejected"}]
    new = [dict(old[0], after=3, status="proposed")]
    out = {c["id"]: c for c in merge(new, old, {"mass"}, "2026-12-14T00:00:00Z")}
    assert out["a"]["status"] == "proposed" and "Re-opened" in out["a"]["note"]
    assert "gone" not in out
    assert out["kept"]["status"] == "rejected" and "Not found" in out["kept"]["note"]


def test_apply_accepted_only_and_validates(broken, tmp_path):
    doc = run(broken)
    accept = {"kinematics-limits-reversed-base_yaw", "kinematics-axis-unit-wrist_pitch", "mass-implausible-link_forearm",
              "licence-compat-wrong", "sizing-shoulder_pitch", "sizing-shoulder_pitch-body"}
    accept |= {c["id"] for c in doc["corrections"] if c["id"].startswith("validate-") and "after" in c}
    for c in doc["corrections"]:
        if c["id"] in accept:
            c["status"] = "accepted"
    original = broken.read_text()
    spec = json.loads(original)
    new, applied, skipped = applymod.apply(spec, doc["corrections"])
    assert set(applied) == accept and not skipped
    assert broken.read_text() == original
    assert new["joints"][0]["limits_deg"] == [-170, 170]
    assert new["provenance"]["license_compat"] == "copyleft_local_only"
    assert all(p["label"] != "Gripper_Palm" for p in new["parts"])
    assert not applymod.consistency(new)
    out = tmp_path / "out.robot.json"
    out.write_text(json.dumps(new))
    from checks.validate import run_validator
    code, errs = run_validator(out)
    assert code == 0 and not errs, errs


def test_apply_skips_when_before_changed(broken):
    doc = run(broken)
    c = next(c for c in doc["corrections"] if c["id"] == "kinematics-limits-reversed-base_yaw")
    c["status"] = "accepted"
    spec = json.loads(broken.read_text())
    spec["joints"][0]["limits_deg"] = [-90, 90]
    _, applied, skipped = applymod.apply(spec, [c])
    assert not applied and "re-run" in skipped[0]


def test_report_credits_source(broken):
    doc = run(broken)
    doc["corrections"][0]["status"] = "rejected"
    spec = json.loads(broken.read_text())
    md = reportmod.render(doc, spec)
    assert "https://example.org/broken-arm" in md and "GPL-3.0-only" in md
    assert "## Must fix" in md and "Proposed fix" in md
    tag = f"id `{doc['corrections'][0]['id']}`"
    assert tag not in md
    assert tag in reportmod.render(doc, spec, include_rejected=True)


def test_sim_on_pendulum(tmp_path):
    d = tmp_path / "pendulum"
    shutil.copytree(FIX / "pendulum", d)
    (d / "pendulum.corrections.json").unlink(missing_ok=True)
    pytest.importorskip("mujoco")
    doc = run(d / "pendulum.robot.json", only=("sim",))
    by = {c["id"]: c for c in doc["corrections"]}
    assert by["sim-hold"]["evidence"]["value"] > 5
    lim = by["sim-limit-swing"]
    assert lim["before"] == [-150, 150] and lim["after"][0] == -150 and 20 < lim["after"][1] < 50


def test_example_arm_sizing():
    tmp = REPO / "corrections" / "out" / "_test_arm.corrections.json"
    try:
        doc = checkmod.check(REPO / "spec/examples/arm.robot.json", tmp, only=("sizing",), verbose=False)["doc"]
    finally:
        tmp.unlink(missing_ok=True)
    assert {"sizing-shoulder_pitch", "sizing-elbow_pitch"} <= ids(doc)


def test_helpers():
    assert snake("Upper-Arm Left") == "upper_arm_left" and snake("Gripper_Palm") == "gripper_palm"
    d = {"a": [{"b/c": 1}]}
    assert ptr_get(d, "/a/0/b~1c") == 1
    ptr_set(d, "/a/0/new", 2)
    assert d["a"][0]["new"] == 2
    assert classify("BSD-3-Clause") == "compatible" and classify("GPL-3.0-only") == "copyleft_local_only"
    assert classify("CC-BY-NC-4.0") == "incompatible" and classify("") == "unknown"
    assert classify("MIT OR GPL-3.0-only") == "compatible"
