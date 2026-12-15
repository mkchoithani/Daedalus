"""Missing and implausible masses: per part, actuator bodies against the catalog, and the spec's estimates."""
from __future__ import annotations

from common import finding
from checks import Context

CHECKS = ("mass",)
MASSLESS_OK = {"fasteners", "skin"}          # layers where a missing mass is expected
ACTUATOR_TOL = 0.15                           # part mass vs catalog mass
PRINTED_TOL = 0.25                            # mass_kg vs printed.grams
ESTIMATE_TOL = 0.05                           # estimates.actuator_mass_kg vs catalog sum
HEAVY_PART_KG = 20.0                          # a single printed or structural part heavier than this is suspicious


def part_mass(p: dict, catalog: dict) -> tuple[float | None, str]:
    """The mass the sizing engine would use, and where it comes from (same precedence as engine/sizing)."""
    if isinstance(p.get("mass_kg"), (int, float)):
        return float(p["mass_kg"]), "mass_kg"
    a = catalog.get(p.get("actuator"))
    if a and isinstance(a.get("mass_kg"), (int, float)):
        return float(a["mass_kg"]), "catalog"
    g = (p.get("printed") or {}).get("grams")
    if isinstance(g, (int, float)):
        return g / 1000.0, "printed.grams"
    return None, "none"


def run(ctx: Context) -> list[dict]:
    s, cat = ctx.spec, ctx.catalog
    parts = s.get("parts", [])
    out = []
    masses = []
    for i, p in enumerate(parts):
        lab = p.get("label", f"#{i}")
        m, src = part_mass(p, cat)
        if m is not None:
            masses.append(m)
        if m is None and p.get("layer") not in MASSLESS_OK:
            out.append(finding(f"mass-missing-{lab}", "warning", "mass", "part", lab,
                               f"Part '{lab}' has no weight. The torque check counts it as weightless, so the motors "
                               f"that carry it may be sized too small.", "mass", field=f"/parts/{i}/mass_kg",
                               details="no mass_kg, no catalog actuator, no printed.grams"))
            continue
        if src == "mass_kg" and m == 0 and p.get("layer") not in MASSLESS_OK:
            out.append(finding(f"mass-zero-{lab}", "warning", "mass", "part", lab,
                               f"Part '{lab}' is listed as weighing exactly 0 kg, which no real part does.", "mass",
                               field=f"/parts/{i}/mass_kg", before=0.0))
        a = cat.get(p.get("actuator"))
        if src == "mass_kg" and a and isinstance(a.get("mass_kg"), (int, float)) and a["mass_kg"] > 0:
            ratio = m / a["mass_kg"]
            if abs(ratio - 1) > ACTUATOR_TOL:
                out.append(finding(f"mass-actuator-vs-catalog-{lab}", "warning", "mass", "part", lab,
                                   f"Motor part '{lab}' is listed at {m:g} kg but the {a.get('vendor', '')} "
                                   f"{a.get('model', a['id'])} weighs {a['mass_kg']:g} kg according to its datasheet.",
                                   "mass", field=f"/parts/{i}/mass_kg", before=p["mass_kg"], after=a["mass_kg"],
                                   value=m, limit=a["mass_kg"], unit="kg",
                                   details=f"catalog {a['id']} mass_kg; tolerance ±{ACTUATOR_TOL:.0%}"))
        g = (p.get("printed") or {}).get("grams")
        if src == "mass_kg" and isinstance(g, (int, float)) and g > 0 and m > 0:
            if abs(m / (g / 1000) - 1) > PRINTED_TOL:
                out.append(finding(f"mass-printed-vs-mass-{lab}", "info", "mass", "part", lab,
                                   f"Part '{lab}' gives two different weights: {m:g} kg and {g:g} g of print. The "
                                   f"listed {m:g} kg is used; if it includes inserts or hardware that is fine.", "mass",
                                   value=m, limit=g / 1000, unit="kg"))
        if src == "mass_kg" and m >= HEAVY_PART_KG and not a:
            guess = round(m / 1000, 6)
            out.append(finding(f"mass-implausible-{lab}", "error", "mass", "part", lab,
                               f"Part '{lab}' is listed at {m:g} kg, heavier than a whole small robot. This looks like "
                               f"grams typed as kilograms; {guess:g} kg is more likely.", "mass",
                               field=f"/parts/{i}/mass_kg", before=p["mass_kg"], after=guess, value=m,
                               limit=HEAVY_PART_KG, unit="kg", details="likely unit mix-up (g entered as kg)"))

    est = s.get("estimates", {}) or {}
    act_sum = 0.0
    n_act = 0
    for p in parts:
        a = cat.get(p.get("actuator"))
        if a and isinstance(a.get("mass_kg"), (int, float)):
            act_sum += a["mass_kg"]
            n_act += 1
    if "actuator_mass_kg" in est and n_act:
        e = est["actuator_mass_kg"]
        if e > 0 and abs(act_sum / e - 1) > ESTIMATE_TOL:
            out.append(finding("mass-estimate-actuators", "warning", "mass", "spec", "/estimates/actuator_mass_kg",
                               f"The design says its motors weigh {e:g} kg in total, but the {n_act} motors in it weigh "
                               f"{act_sum:.2f} kg according to their datasheets.", "mass",
                               field="/estimates/actuator_mass_kg", before=e, after=round(act_sum, 3), value=e,
                               limit=round(act_sum, 3), unit="kg", details="sum of catalog mass_kg over actuator parts"))
    total_parts = sum(masses)
    if "total_mass_kg" in est and total_parts > 0:
        e = est["total_mass_kg"]
        if e < total_parts * 0.98:
            out.append(finding("mass-estimate-total-low", "warning", "mass", "spec", "/estimates/total_mass_kg",
                               f"The design says the robot weighs {e:g} kg, but its listed parts alone add up to "
                               f"{total_parts:.2f} kg. The total can't be less than its parts.", "mass",
                               field="/estimates/total_mass_kg", before=e, value=e, limit=round(total_parts, 3), unit="kg"))
    budget = s.get("requirements", {}).get("mass_budget_kg")
    total = max(est.get("total_mass_kg", 0) or 0, total_parts)
    if budget and total > budget:
        out.append(finding("mass-over-budget", "warning", "mass", "spec", "/requirements/mass_budget_kg",
                           f"The robot weighs about {total:.1f} kg, over its {budget:g} kg weight budget.", "mass",
                           value=total, limit=budget, unit="kg"))
    return out
