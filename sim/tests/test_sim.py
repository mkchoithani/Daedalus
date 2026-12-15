"""pytest over the generated models: uv run --with pytest --with mujoco --with numpy python -m pytest sim/tests -q

Build first (uv run sim/build.py all). A robot whose files are not built is skipped.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import checks  # noqa: E402

BUILT = [r for r in checks.ROBOTS if (checks.SIM / r / "scene.xml").exists()]


@pytest.fixture(scope="module", params=BUILT)
def robot(request):
    return request.param


def test_loads(robot):
    r = checks.check_load(robot)
    assert r["ok"] and r["nu"] > 0


def test_sweep_no_nan(robot):
    r = checks.check_sweep(robot)
    assert r["kinematic_ok"], "NaN in a kinematic sweep"
    assert r["dynamic_ok"], "NaN while ramping an actuator"
    assert not r["warnings"], r["warnings"]


def test_mass_matches_build(robot):
    assert checks.check_mass(robot)["ok"]


def test_holds_or_stands(robot):
    if checks.check_load(robot)["floating_base"]:
        r = checks.check_stand(robot)
        assert r["ok"], r["at_generated_gains"]
    else:
        r = checks.check_hold(robot)
        assert r["ok"], r["drift"]


def test_matches_spec(robot):
    """The generated model is the spec on this branch: every moving joint at its spec origin and axis in the
    built pose, every spec part present. Catches a sim/ left stale after a spec change."""
    import json

    import mujoco
    import numpy as np

    s = json.loads((checks.REPO / "spec" / "examples" / f"{robot}.robot.json").read_text())
    m = checks.load(robot, scene=False)
    d = mujoco.MjData(m)
    mujoco.mj_resetDataKeyframe(m, d, 0)
    mujoco.mj_forward(m, d)
    for j in s["joints"]:
        if j["type"] == "fixed":
            continue
        jid = m.joint(j["name"]).id
        assert np.allclose(d.xanchor[jid] * 1000, j["origin_mm"], atol=0.01), j["name"]
        a = np.array(j["axis"], float)
        assert np.allclose(d.xaxis[jid], a / np.linalg.norm(a), atol=1e-6), j["name"]
    geoms = {m.geom(g).name for g in range(m.ngeom)}
    assert {f"{p['label']}_visual" for p in s["parts"]} <= geoms
