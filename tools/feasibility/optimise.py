# /// script
# dependencies = ["scipy"]
# requires-python = ">=3.10"
# ///
"""Best ankle linkage per layout and shank length (differential evolution over crank, crank angle, stud x and the
motor positions). Criteria and checks: shank_and_hip.py. Output: one JSON line per case; ratio <= 1.04 passes.

    uv run tools/feasibility/optimise.py '[[275, 1], [230, 1], [275, 2]]'     # [shank mm, layout]
"""
import sys, math, itertools, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shank_and_hip as S, rsu
from scipy.optimize import differential_evolution
S.GRID = rsu.Ankle.grid(None, *S.REGION, 10)
def motors_from(v, L, layout):
    if layout == 1:   # free x and depth below knee for each motor (staggered allowed)
        xf, df_, xr, dr_ = v[6:10]
        return [(xf, L - df_), (-xr, L - dr_)]
    xf, df_, xr, dr_ = v[6:10]
    return [(xf, L - df_), (-xr, L - dr_)]
def obj(v, L, dirs, layout):
    mot = motors_from(v, L, layout)
    for ax, az in mot:
        if math.hypot(ax, L - az) < S.R_K + S.R_M + S.KNEE_GAP or S.foot_clear(ax, az) < S.FOOT_GAP: return 30
    (x0, z0), (x1, z1) = mot
    if math.hypot(x0 - x1, z0 - z1) < 2 * S.R_M + S.MOTOR_GAP: return 30
    gs = []
    for (ax, az), y, d, (c, a0, bx) in zip(mot, (S.ROD_Y, -S.ROD_Y), dirs, (v[0:3], v[3:6])):
        try: lg = S.make_leg('x', ax, az, c, d, a0, bx, y)
        except Exception: return 50
        g = S.leg_ok(lg, L)
        if not g: return 20
        gs.append(g)
    wd, wf = S.pair_worst(*gs)
    return max(wd / S.TODAY_WORST[0], wf / S.TODAY_WORST[1])
for L, layout in json.loads(sys.argv[1]):
    best = None
    leg_b = [(45, 120), (-80, 80), (S.HEEL + 6, S.TOE - 6)] * 2
    pos_b = [(0, 90), (60, 200), (0, 90), (60, 200)] if layout == 1 else [(100, 160), (-40, 60), (100, 160), (-40, 60)]
    for dirs in itertools.product((1, -1), repeat=2):
        r = differential_evolution(obj, leg_b + pos_b, args=(L, dirs, layout), seed=2, maxiter=80, popsize=12, tol=1e-3, polish=False)
        if best is None or r.fun < best[0]: best = (r.fun, dirs, list(r.x))
    f, dirs, v = best
    mot = motors_from(v, L, layout)
    m = [("a", mot[0][0], mot[0][1], v[0], dirs[0], v[1], v[2]), ("b", mot[1][0], mot[1][1], v[3], dirs[1], v[4], v[5])]
    try:
        ank = S.make_ankle(m); rep = ank.workspace_report(*S.REGION, (43, 43), 2.5); wd, wf = S.ankle_worst(ank)
        conf = dict(closes=rep['closes'], tx=rep['transmission_angle_deg'], ratio=round(max(wd/43.8, wf/49.9), 3), cap=[rep['min_roll_capacity_nm'], rep['min_pitch_capacity_nm']], rods=[round(l.rod, 1) for l in ank.legs])
    except Exception as e: conf = str(e)[:120]
    print(json.dumps(dict(L=L, layout=layout, coarse=round(f, 3), motors=[[round(a, 1), round(b, 1)] for a, b in mot], dirs=dirs, legs=[round(t, 1) for t in v[:6]], fine=conf)), flush=True)
