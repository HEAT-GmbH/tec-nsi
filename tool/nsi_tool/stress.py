"""Layer A: deterministic portfolio checks and shock scenarios. Every result is
{check, severity, items, explanation}; severity is high | medium | low | info."""
from .framework import FUNCTIONS, PORTFOLIO_GRID, GRID_ROW, LEVELS, MATURITY, SCENARIOS


def R(check, severity, items, explanation):
    return {"check": check, "severity": severity, "items": items, "explanation": explanation}


def high_functions(d):
    return [f for f, v in d["functions"].items() if v.get("priority") == "High"]


def coverage(items):
    return {f: [i["id"] for i in items if f in i.get("functions", [])] for f in FUNCTIONS}


def row_name(r):
    return " / ".join(PORTFOLIO_GRID["rows"][r])


def check_coverage(d, items=None):
    items = d["portfolio"] if items is None else items
    cov, out = coverage(items), []
    for f in high_functions(d):
        if not cov[f]:
            out.append(R("coverage", "high", [f], f"High-priority {f} ({FUNCTIONS[f][0]}) has no portfolio item."))
    orphans = [i["id"] for i in items if not i.get("functions")]
    if orphans:
        out.append(R("coverage", "medium", orphans, "These items are not mapped to any NSI function."))
    return out


def check_single_instrument(d):
    out = []
    for f in high_functions(d):
        its = [i for i in d["portfolio"] if f in i.get("functions", [])]
        rows = {GRID_ROW[i["cell"]] for i in its}
        if len(rows) == 1:
            out.append(R("single_instrument", "medium", [f] + [i["id"] for i in its],
                         f"High-priority {f} relies on a single grid row ({row_name(rows.pop())}); "
                         "add a different kind of instrument or governance model."))
    return out


def check_maturity(d):
    early = list(MATURITY["phases"])[0]
    mat = d.get("maturity") or {}
    mfs = mat.get("functions") or {}
    sys_early = mat.get("system") == early
    fn_early = [f for f in ("F1", "F3", "F4") if mfs.get(f) == early]
    if not sys_early and not fn_early:
        return []
    fs = d["functions"]
    weak = [f for f in ("F1", "F4") if max(fs[f].get("barriers") or [0]) >= 2]
    f3 = [i["id"] for i in d["portfolio"] if "F3" in i.get("functions", [])]
    f14 = [i["id"] for i in d["portfolio"] if {"F1", "F4"} & set(i.get("functions", []))]
    if weak and len(f3) > len(f14):
        scope = f"System is in '{early}'" if sys_early else f"{', '.join(fn_early)} in '{early}'"
        return [R("maturity_mismatch", "medium", weak + f3,
                  f"{scope} with barriers >=2 in {', '.join(weak)}, but the portfolio leans on "
                  f"F3 market formation ({len(f3)} items vs {len(f14)} for F1/F4). Build knowledge and "
                  "experimentation before scaling markets.")]
    return []


def check_balance(d):
    items, out = d["portfolio"], []
    if not items:
        return [R("balance", "high", [], "The portfolio is empty.")]
    missing = [lvl for lvl in LEVELS["values"] if not any(i["level"] == lvl for i in items)]
    if missing:
        out.append(R("balance_levels", "low", missing, f"No portfolio item acts at level(s): {', '.join(missing)}."))
    rows = {GRID_ROW[i["cell"]] for i in items}
    empty = [row_name(r) for r in range(3) if r not in rows]
    if empty:
        out.append(R("balance_grid_rows", "low", empty, f"No portfolio item in grid row(s): {'; '.join(empty)}."))
    return out


def hit_by(item, sid):
    s = SCENARIOS[sid]
    return sid in item.get("shocks", []) or item["element"] in s["elements"] or item["cell"] in s["cells"]


def run_scenario(d, sid):
    s = SCENARIOS[sid]
    hit = [i["id"] for i in d["portfolio"] if hit_by(i, sid)]
    survivors = [i for i in d["portfolio"] if i["id"] not in hit]
    before, after = coverage(d["portfolio"]), coverage(survivors)
    lost = [f for f in high_functions(d) if before[f] and not after[f]]
    broken = [p["id"] for p in d.get("pathways", [])
              if any(ph.get("items") and all(x in hit for x in ph["items"]) for ph in p.get("phases", []))]
    sev = "high" if lost or broken else "medium" if hit else "info"
    parts = [f"{s['name']}: {s['description']}", f"Weakened items: {', '.join(hit) or 'none'}."]
    if lost: parts.append(f"High-priority functions left uncovered: {', '.join(lost)}.")
    if broken: parts.append(f"Pathways broken (a phase loses all its items): {', '.join(broken)}.")
    return R(f"scenario:{sid}", sev, hit + lost + broken, " ".join(parts))


def run(d):
    out = check_coverage(d) + check_single_instrument(d) + check_maturity(d) + check_balance(d)
    return out + [run_scenario(d, sid) for sid in SCENARIOS]
