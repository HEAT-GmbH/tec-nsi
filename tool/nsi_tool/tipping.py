"""Technologies and their tipping points, linked to the seven NSI functions.

A technology tips when uptake starts to drive itself: each new user makes the next one more likely.
Two things are shown and never mixed:
- observed uptake, a sourced national share per year (data/tipping/adoption.json);
- conditions for tipping, scored 0 (missing) to 3 (in place). Until a workshop scores a condition, its value
  is derived from the barrier scores of the linked functions: 3 minus the mean barrier.
The link between conditions and functions is a proposal for JRC and TEC review, so it is provisional."""
import json
from pathlib import Path

from .framework import FUNCTIONS, SECTORS

DATA = Path(__file__).resolve().parent / "data" / "tipping"
CONDITIONS = {
    "price": {"name": "Price", "question": "Is it as cheap to buy and run as what people use today?", "functions": ["F3", "F5"]},
    "performance": {"name": "Performance", "question": "Does it work at least as well under local conditions?", "functions": ["F1", "F2"]},
    "access": {"name": "Access", "question": "Can people get it, install it and have it repaired here?", "functions": ["F5", "F7"]},
    "acceptance": {"name": "Acceptance", "question": "Do users, communities and incumbents want it?", "functions": ["F6"]},
    "information": {"name": "Information", "question": "Do buyers and planners see results from others?", "functions": ["F1", "F7"]},
    "complements": {"name": "Fit with rules and networks", "question": "Are the rules, grids and services it depends on ready?", "functions": ["F3", "F4"]},
}
# Reading aids for the share. They describe uptake, they do not prove tipping.
STAGES = [(1, "not_started", "Not started"), (5, "early", "Early use"), (16, "take_off", "Take-off"), (50, "growth", "Fast growth"), (101, "mainstream", "Mainstream")]
REFERENCES = [
    {"title": "Lenton et al. (2022), Operationalising positive tipping points towards global sustainability, Global Sustainability",
     "url": "https://www.cambridge.org/core/journals/global-sustainability/article/operationalising-positive-tipping-points-towards-global-sustainability/8E318C85A8E462AEC26913EC43FE60B1",
     "use": "Source of the six conditions", "checked": "search extract only, open before quoting"},
    {"title": "Global Tipping Points Report 2025, section 3", "url": "https://global-tipping-points.org/resources/",
     "use": "Definition: reinforcing feedbacks outweigh balancing ones", "checked": "search extract only, open before quoting"},
]


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


_CATALOGUE = _load("technologies.json")
TECHNOLOGIES = {t["id"]: t for t in _CATALOGUE["technologies"]}
VEHICLES = _CATALOGUE["vehicles"]
VALUES = set(VEHICLES["bus"]["values"])  # inputs of the bank calculation, see web/tipping-check.js


def stage(share):
    if share is None:
        return None
    return next(key for limit, key, _ in STAGES if share < limit)


def _adoption():
    """Observed series of all technologies. Each technology keeps its own source line."""
    power, cars = _load("adoption.json"), _load("cars.json")
    line = lambda d: {k: d[k] for k in ("source", "url", "licence", "accessed", "unit")}
    return {**power, "series": {**power["series"], "electric_cars": cars["series"]},
            "sources": {**{t: line(power) for t in power["series"]}, "electric_cars": {**line(cars), "by_country": cars["by_country"]}},
            "pace": {"electric_cars": cars["pace"]}}


def catalogue():
    """Everything the page needs: technologies, conditions, stages and the observed series."""
    return {"technologies": list(TECHNOLOGIES.values()), "conditions": CONDITIONS, "conditions_provisional": True,
            "stages": [{"below": limit, "id": key, "name": name} for limit, key, name in STAGES],
            "adoption": _adoption(), "vehicles": VEHICLES, "vehicles_note": _CATALOGUE["vehicles_note"], "lessons": _CATALOGUE["lessons"],
            "references": REFERENCES}


def for_sector(sector):
    return [t["id"] for t in TECHNOLOGIES.values() if sector in t["sectors"]]


def readiness(d, tech):
    """Condition -> {score, derived, functions, actions}. score is None while nothing is scored."""
    own = ((d.get("tipping") or {}).get("conditions") or {}).get(tech, {})
    means = {f: sum(v["barriers"]) / len(v["barriers"]) for f, v in d["functions"].items() if v.get("barriers")}
    out = {}
    for key, c in CONDITIONS.items():
        found = [means[f] for f in c["functions"] if f in means]
        derived = round(3 - sum(found) / len(found), 1) if found else None
        out[key] = {"score": own.get(key, derived), "derived": key not in own, "functions": c["functions"],
                    "actions": [i["id"] for i in d.get("portfolio", []) if set(i.get("functions", [])) & set(c["functions"])]}
    return out


def validate(d):
    t = d.get("tipping")
    if t is None:
        return []
    if not isinstance(t, dict):
        return ["tipping must be an object"]
    errs = []
    techs = t.get("technologies", [])
    if not isinstance(techs, list) or any(not isinstance(x, str) or x not in TECHNOLOGIES for x in techs):
        errs.append("tipping.technologies must list known technology ids")
    conds = t.get("conditions", {})
    if not isinstance(conds, dict):
        return errs + ["tipping.conditions must be an object"]
    for tech, scores in conds.items():
        if tech not in TECHNOLOGIES:
            errs.append(f"tipping.conditions: unknown technology {tech}")
        elif not isinstance(scores, dict) or any(k not in CONDITIONS or type(v) is not int or not 0 <= v <= 3 for k, v in scores.items()):
            errs.append(f"tipping.conditions.{tech}: scores must be whole numbers from 0 to 3 for known conditions")
    money = t.get("finance", {})
    if not isinstance(money, dict):
        return errs + ["tipping.finance must be an object"]
    for tech, case in money.items():
        presets = TECHNOLOGIES.get(tech, {}).get("finance", [])
        values = case.get("values") if isinstance(case, dict) else None
        if not isinstance(values, dict) or case.get("preset") not in presets:
            errs.append(f"tipping.finance.{tech}: needs a known vehicle and its values")
        elif set(values) != VALUES or any(type(v) not in (int, float) or not 0 <= v <= 1e9 for v in values.values()):
            errs.append(f"tipping.finance.{tech}: every value must be a number of 0 or more")
    return errs


assert all(s in SECTORS for t in TECHNOLOGIES.values() for s in t["sectors"])
assert all(f in FUNCTIONS for c in CONDITIONS.values() for f in c["functions"])
