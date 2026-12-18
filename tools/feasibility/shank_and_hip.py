"""Phase 1 feasibility for humanoid_dynamic (docs/plans/DYNAMIC_LEGS_PLAN_v2.md, sections 6.1 and 6.2).

    python3 tools/feasibility/shank_and_hip.py            # prints the report, writes nothing

Quick 2D/3D geometry, no CAD kernel: it re-derives the few cad/templates/biped.py rules it needs (constants copied
below, the template itself is not imported or changed) and uses engine/ankle/rsu.py for the parallel-ankle loop.

Shank = knee axis -> universal-joint centre U0 (L_SHANK_PARALLEL, 331 mm today). Two X8-120 ankle motors (axes along
Y, on the leg's centre plane as today), knee actuator X12-320.

Layout 1: the two ankle motors at one height under the knee, one in front of and one behind the shank.
Layout 2: the motors raised up beside the knee (fore and aft of it), longer rods.

Each candidate (motor positions; per motor: crank length, crank direction and angle at the neutral pose, ball-stud x
on the foot; rods may be inclined) must pass:
  - RSU loop closes over +-25 roll x +-40 pitch (rsu.py), crank-rod angle within [25, 155] deg, rods >= 40 mm;
  - ball studs on the sole; crank tips clear the knee output flange (r 42 + 6 mm ball) over the whole range;
  - motor cases clear the knee case (16 mm, today's frame-box rule), each other (8 mm) and the foot (sole top, toe,
    heel, foot fork) by 5 mm over +-40 deg pitch;
  - ankle motors: worst motor torque for the 48 kg ankle demand (pitch 53.9, roll 24.9 N m, from the committed sizing
    report scaled from 44.9 kg; any sign combination) no more than 4 % above today's ankle under the same metric, in
    the pose set's ankle region and over the full range. That keeps the X8-120s >= 1.5x rated in sizing at 48 kg.
Reported for the best design: knee flexion before the thigh beam reaches a motor, rod buckling (8 mm steel rods,
Euler, pinned-pinned) vs the rod force at peak motor torque, and the motors' depth below the knee.

The designs in BEST come from `optimise.py` (differential evolution, needs scipy); this script re-checks them on a 2.5 deg grid.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine" / "ankle"))
import rsu  # noqa: E402

# ---- copied from cad/templates/biped.py (values at feat/portal-ui) and actuators/catalog.json -------------------
HIP_Y, L_THIGH, PLATE, GAP, BEAM_X = 110.0, 200.0, 8.0, 1.0, 50.0
FOOT_L, FOOT_T, FOOT_X, ANKLE_U_H = 220.0, 12.0, -25.0, 40.0
ROD_Z, ROD_R, CROSS = -10.0, 4.0, 12.0
FOOT_FORK_X = (14.0, 22.0)
HIP_ROLL_SETBACK = 8.0
SIZE = {"x8-120": (96, 76), "x10-200": (124, 63.5), "x12-320": (124, 85), "rh-25": (110, 89.5)}  # (diameter, length)
L_SHANK_TODAY = 331.0

R_M = SIZE["x8-120"][0] / 2          # ankle motor radius
R_K = SIZE["x12-320"][0] / 2         # knee case radius
KNEE_FLANGE_R = 42.0                 # X12-320 output flange PCD 72 + M5 heads (official drawing); RH-25 today: 38
BALL = 6.0                           # crank-tip ball/rod-end radius
ROD_Y = 58.75                        # rod plane |y|: kept at today's value (X12 knee allows >= 56.5, see report)
MOTOR_NM = 43.0                      # X8-120 rated
PEAK_NM = 105.0                      # X8-120 peak
# Ankle demand from engine/sizing/out/humanoid_expressive_parallel_ankle.sizing.json (44.9 kg), scaled to 48 kg
DEMAND_PITCH, DEMAND_ROLL = 50.434 * 48 / 44.9, 23.266 * 48 / 44.9
DEMAND_REGION = ((-10, 10), (-40, 15))    # the pose set's ankle angles (squat -40 .. heel strike +10) plus balance lean
# Worst motor torque for (+-roll, +-pitch) demand, any sign combination: today's ankle gives 43.8 N m in the demand
# region and 49.9 in the full region (where sizing finds 1.67x / 1.83x at 44.9 kg). A layout passes if it is no more
# than 4 % worse, which keeps the ankle motors >= 1.5x at 48 kg (1.67 / 1.5 / (48 / 44.9) = 1.04).
TODAY_WORST = (43.8, 49.9)
WORST_TOL = 1.04
TX_RANGE = (25.0, 155.0)             # crank-rod angle limits (today 31.6..152.9)
KNEE_GAP, MOTOR_GAP, FOOT_GAP = 16.0, 8.0, 5.0
SOLE_TOP = -ANKLE_U_H                # sole top face, z relative to U0
TOE, HEEL = FOOT_X + FOOT_L / 2, FOOT_X - FOOT_L / 2   # 85, -135
REGION = ((-25, 25), (-40, 40))


def ry(pitch_deg, x, z):
    """Foot point (x, z) rotated by pitch about Y (rsu.foot_rotation convention)."""
    p = math.radians(pitch_deg)
    return x * math.cos(p) + z * math.sin(p), -x * math.sin(p) + z * math.cos(p)


def seg_dist(px, pz, ax, az, bx, bz):
    vx, vz = bx - ax, bz - az
    t = max(0.0, min(1.0, ((px - ax) * vx + (pz - az) * vz) / (vx * vx + vz * vz)))
    return math.hypot(px - (ax + t * vx), pz - (az + t * vz))


def foot_clear(x, z):
    """Smallest distance from a motor axis at (x, z) to the foot outline over +-40 deg pitch, minus the motor radius."""
    worst = math.inf
    for p in range(-40, 41, 2):
        sole = [ry(p, HEEL, SOLE_TOP), ry(p, TOE, SOLE_TOP)]
        fork = [ry(p, sx, CROSS + 8) for sx in (-FOOT_FORK_X[1], FOOT_FORK_X[1])]
        d = seg_dist(x, z, *sole[0], *sole[1])
        d = min([d] + [math.hypot(x - fx, z - fz) for fx, fz in fork])
        worst = min(worst, d - R_M)
    return worst


def make_leg(name, ax, az, c, d, a0, bx, y):
    """One RSU leg: motor axis at (ax, az), crank c pointing fwd (d=+1, psi -90) or back (d=-1, psi 90) at a0 deg above
    horizontal at the neutral pose, rod end (ball stud) at (bx, ROD_Z) on the foot. Rod length from that neutral pose."""
    tip = (ax + d * c * math.cos(math.radians(a0)), az + c * math.sin(math.radians(a0)))
    rod = math.hypot(tip[0] - bx, tip[1] - ROD_Z)
    for br in (1, -1):
        lg = rsu.Leg((ax, y, az), (bx, y, ROD_Z), -90.0 if d > 0 else 90.0, c, rod, br)
        if abs(math.degrees(lg.alpha(0.0, 0.0)) - a0) < 0.5:
            return lg
    raise RuntimeError("branch")


def make_ankle(m):
    """m: two motors (name, ax, az, crank, dir, a0, stud_x)."""
    return rsu.Ankle([make_leg(*mm, y) for mm, y in zip(m, (ROD_Y, -ROD_Y))])


GRID = None


def leg_ok(lg, L):
    """Single-leg checks over the region (10 deg grid): closure, transmission, rod length, crank vs knee flange.
    Returns the leg's gradient d alpha / d(roll, pitch) at each grid point, or None."""
    global GRID
    if GRID is None:
        GRID = rsu.Ankle.grid(None, *REGION, 5)
    if lg.rod < 40 or not (HEEL + 6 <= lg.b[0] <= TOE - 6):
        return None
    grads, h = [], 1e-6
    try:
        for r, p in GRID:
            al = lg.alpha(r, p)
            tx = lg.transmission_angle(r, p)
            if not (TX_RANGE[0] <= tx <= TX_RANGE[1]):
                return None
            cx, _, cz = lg.crank_tip(al)
            if math.hypot(cx, cz - L) < KNEE_FLANGE_R + BALL + 2:
                return None
            gr = rsu._wrap(lg.alpha(r + h, p) - lg.alpha(r - h, p)) / (2 * h)
            gp = rsu._wrap(lg.alpha(r, p + h) - lg.alpha(r, p - h)) / (2 * h)
            grads.append((gr, gp))
    except ValueError:
        return None
    return grads


def in_demand(r, p):
    (r0, r1), (p0, p1) = DEMAND_REGION
    return r0 - 1e-9 <= math.degrees(r) <= r1 + 1e-9 and p0 - 1e-9 <= math.degrees(p) <= p1 + 1e-9


def pair_worst(g0, g1):
    """(worst motor torque in the demand region, in the full region) for the +-demand, any signs; inf if singular."""
    wd = wf = 0.0
    for (r, p), (a, c), (b, d) in zip(GRID, g0, g1):      # J = [[a, c], [b, d]]; motor torque = J^-T tau
        det = a * d - b * c
        if abs(det) < 1e-9:
            return math.inf, math.inf
        w = 0.0
        for tr, tp in ((DEMAND_ROLL, DEMAND_PITCH), (DEMAND_ROLL, -DEMAND_PITCH)):
            w = max(w, abs((d * tr - b * tp) / det), abs((-c * tr + a * tp) / det))
        wf = max(wf, w)
        if in_demand(r, p):
            wd = max(wd, w)
    return wd, wf


def ankle_worst(ank, step=2.5):
    wd = wf = 0.0
    for r, p in ank.grid(*REGION, step):
        w = max(abs(t) for sr in (1, -1) for sp in (1, -1)
                for t in ank.motor_torques(r, p, sr * DEMAND_ROLL, sp * DEMAND_PITCH))
        wf = max(wf, w)
        if in_demand(r, p):
            wd = max(wd, w)
    return wd, wf


def worst_ok(wd, wf):
    return wd <= TODAY_WORST[0] * WORST_TOL and wf <= TODAY_WORST[1] * WORST_TOL


def knee_flex_limit(m, L):
    """Largest knee flexion (deg) before the thigh beam (half-depth 25) comes within 2 mm of a motor case."""
    for q in range(0, 151):
        dx, dz = -math.sin(math.radians(q)), math.cos(math.radians(q))   # thigh direction in the shank frame
        for _, ax, az, *_ in m:
            if seg_dist(ax, az, 0, L, dx * L_THIGH, L + dz * L_THIGH) < R_M + BEAM_X / 2 + 2:
                return q - 1
    return 150


def rod_buckling(m, ank):
    E, d = 200e3, 2 * ROD_R                 # steel, 8 mm rod
    I = math.pi * d ** 4 / 64
    out = []
    for (name, *_), lg in zip(m, ank.legs):  # noqa
        Pcr = math.pi ** 2 * E * I / lg.rod ** 2
        # rod force at peak motor torque with the worst crank-rod angle over the region
        sin_min = min(math.sin(math.radians(lg.transmission_angle(r, p))) for r, p in ank.grid(*REGION, 5))
        F = PEAK_NM * 1000 / (lg.crank * sin_min)
        out.append({"rod": name, "length_mm": round(lg.rod, 1), "Pcr_kN": round(Pcr / 1000, 2),
                    "F_at_peak_kN": round(F / 1000, 2), "SF": round(Pcr / F, 2)})
    return out


def stacked_today_with_x12_knee():
    """Today's stacked layout with the X12-320 knee instead of the RH-25 (template formula for H_A, H_B)."""
    L = L_SHANK_TODAY - SIZE["rh-25"][0] / 2 + R_K   # keep H_A, H_B: shank grows with the knee radius
    return L


def hip_width():
    """Section 6.2: X12-320 at hip pitch (and hip roll), template formulas from geometry()."""
    out = {}
    for name, hp, hr in (("today (X10-200 pitch, RH-25 roll)", "x10-200", "rh-25"),
                         ("dynamic (X12-320 pitch, X12-320 roll)", "x12-320", "x12-320")):
        r_hp, len_hp = SIZE[hp][0] / 2, SIZE[hp][1]
        len_hr = SIZE[hr][1]
        thigh_disc = r_hp + 4
        x_roll = -(thigh_disc + 2 + HIP_ROLL_SETBACK + PLATE + GAP + len_hr / 2)
        roll_sweep = math.hypot(len_hp / 2, r_hp + PLATE)
        # inner face of the thigh yoke (plates straddle the pitch actuator along Y) from the robot's centre plane
        inner = HIP_Y - len_hp / 2 - GAP - PLATE
        # hip roll inward limit (LIMITS hip_roll -25 deg towards the other leg): the yoke corner swings about the
        # roll axis (along X at hip height); distance between the two legs' inner yoke corners at -25 deg each
        corner_y, corner_z = inner, -(r_hp + PLATE)          # lower inner corner of the yoke, relative to hip axis
        a = math.radians(25)
        y_rot = HIP_Y + (corner_y - HIP_Y) * math.cos(a) + corner_z * math.sin(a)   # both legs rolled 25 deg inward
        out[name] = {"pitch_len_mm": len_hp, "roll_sweep_r_mm": round(roll_sweep, 1), "x_hip_roll_mm": round(x_roll, 1),
                     "yaw_arm_rise_mm": round(roll_sweep + 3, 1), "yoke_inner_y_mm": round(inner, 2),
                     "gap_between_legs_mm": round(2 * inner, 1),
                     "gap_at_roll_-25_mm": round(2 * y_rot, 1)}
    return out


# Best designs from optimise.py (2026-12-18, seed 2): (shank, layout, [(name, x, z, crank, dir, angle, stud_x) x 2]).
# Layout "1s" is layout 1 with the two motors at different heights (staggered); "1" keeps them at one height.
BEST = [
    (230, "1", [("a", 52, 115.2, 47.7, -1, -2.3, 35.0), ("b", -52, 115.2, 56.5, 1, 18.5, 78.6)]),
    (275, "1", [("a", 62, 165.3, 50.2, -1, -0.6, 37.9), ("b", -62, 165.3, 63.3, 1, 9.5, 74.9)]),
    (230, "1s", [("a", 26.5, 81.6, 59.1, -1, 28.8, -116.4), ("b", -77.4, 109.3, 49.4, 1, 17.7, -34.7)]),
    (250, "1s", [("a", 33.7, 114.1, 71.0, -1, 25.4, -127.5), ("b", -86.1, 123.5, 52.4, 1, 23.7, -35.4)]),
    (275, "1s", [("a", 10.4, 109.2, 81.2, -1, 19.6, -128.3), ("b", -79.0, 164.9, 46.6, 1, 13.6, -30.5)]),
    (230, "2", [("a", 147.9, 248.9, 67.4, -1, 17.2, -101.7), ("b", -125.5, 268.6, 110.4, -1, -11.5, -114.7)]),
    (275, "2", [("a", 131.2, 306.6, 66.4, -1, 10.2, -80.0), ("b", -153.9, 234.6, 83.7, 1, 10.4, -84.7)]),
]


def report_design(L, layout, m):
    ank = make_ankle(m)
    rep = ank.workspace_report(*REGION, (MOTOR_NM, MOTOR_NM), step_deg=2.5)
    wd, wf = ankle_worst(ank)
    ratio = max(wd / TODAY_WORST[0], wf / TODAY_WORST[1])
    knee_ok = all(math.hypot(x, L - z) >= R_K + R_M + KNEE_GAP - 0.05 for _, x, z, *_ in m)
    print(f"\n{L} mm, layout {layout}: ankle-motor load {ratio:.2f}x today's ({'PASS' if ratio <= WORST_TOL else 'FAIL'}; "
          f"~{1.67 / ratio / (48 / 44.9):.2f}x rated at 48 kg); loop closes {rep['closes']}, crank-rod "
          f"{rep['transmission_angle_deg']} deg; holds roll {rep['min_roll_capacity_nm']:.0f} / pitch "
          f"{rep['min_pitch_capacity_nm']:.0f} N m anywhere (today 65 / 66); knee clear {knee_ok}")
    for (name, ax, az, c, d, a0, bx), lg in zip(m, ank.legs):
        print(f"  motor {name}: axis x {ax:+.0f}, z {az:.0f} above U0 ({L - az:.0f} below the knee); crank {c:.0f} mm "
              f"{'fwd' if d > 0 else 'back'} {a0:+.0f} deg; stud x {bx:+.0f}; rod {lg.rod:.0f} mm; foot clear {foot_clear(ax, az):.0f} mm")
    print(f"  knee flexion before the thigh beam reaches a motor: {knee_flex_limit(m, L)} deg "
          f"(LIMITS 0..135; today's sim blocks at 116.4)")
    print("  rods (8 mm steel): " + "; ".join(f"{r['rod']} {r['length_mm']:.0f} mm SF {r['SF']}" for r in rod_buckling(m, ank)))


def main():
    print("== 6.1 Shank (knee axis -> U0); today 331 mm (stacked, RH-25 knee)")
    print(f"stacked as today with the X12-320 knee: {stacked_today_with_x12_knee():.0f} mm")
    print("today's ankle through the same metric:")
    today = [("a", 0, 212.0, 75, 1, 0, 75), ("b", 0, 108.0, 75, 1, 0, 75)]
    report_design(331, "today", today)
    for L, layout, m in BEST:
        report_design(L, layout, m)
    print("\n== 6.2 Hip width (HIP_Y 110 mm)")
    for k, v in hip_width().items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
