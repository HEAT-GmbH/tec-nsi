"""v2 project schema: one JSON document per country and sector. Legacy v1 (flat CLI input) still validates."""
import copy, datetime, re
from .framework import (FUNCTIONS, PORTFOLIO, SECTORS, MAX_HIGH, SCHEMA_VERSION, PRIORITIES, STATUSES,
                        STAKEHOLDER_GROUPS, GRID_CELLS, LEVELS, STANCES, ITEM_STATUSES, MATURITY, SCENARIOS,
                        EVIDENCE_TYPES)
from . import assess

DRAFT_STATUSES = ["pending", "accepted", "rejected"]
SNAPSHOT_FIELDS = ["functions", "multilevel", "maturity", "portfolio", "pathways", "foresight"]


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def slug(s):
    res = re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")
    return res or "project"


def project_id(country, sector):
    return f"{slug(country)}-{sector}"


def new_project(country, sector, illustrative=False):
    return {"schema_version": SCHEMA_VERSION,
            "meta": {"country": country, "sector": sector, "version": 1, "status": "draft",
                     "illustrative": illustrative},
            "functions": {f: {"priority": "Medium", "barriers": [], "evidence": [], "notes": "",
                              "group_scores": {}} for f in FUNCTIONS},
            "multilevel": {"landscape": [], "regime": [], "niche": []},
            "maturity": {"system": None, "functions": {}},
            "portfolio": [], "pathways": [], "foresight": [], "evidence": [],
            "workshops": {"ws1": None, "ws2": None, "log": []},
            "stress_results": [], "ai_drafts": [], "audit": []}


def is_legacy(d):
    return isinstance(d, dict) and "meta" not in d and "priorities" in d


def migrate(legacy):
    """v1 flat CLI input -> v2 project document."""
    d = new_project(legacy["country"], legacy["sector"])
    for f in FUNCTIONS:
        d["functions"][f]["priority"] = legacy["priorities"][f]
        d["functions"][f]["barriers"] = list(legacy.get("barriers", {}).get(f, []))
    if legacy.get("context"):
        d["evidence"].append({"id": "E1", "type": "other", "title": "Local context", "excerpt": legacy["context"]})
    return d


def to_legacy(d):
    """v2 -> v1 shape, so assess.validate / assess.plan_md can be reused unchanged."""
    fs = d.get("functions", {})
    ctx = " ".join(e.get("excerpt", "") for e in d.get("evidence", []) if e.get("title") == "Local context")
    return {"country": d.get("meta", {}).get("country", ""), "sector": d.get("meta", {}).get("sector"),
            "priorities": {f: v.get("priority") for f, v in fs.items()},
            "barriers": {f: v.get("barriers", []) for f, v in fs.items() if v.get("barriers")},
            "context": ctx}


def _barrier_errs(where, f, scores):
    if not isinstance(scores, list) or any(type(s) is not int for s in scores):
        return [f"{where}: barriers must be a list of integers"]
    if len(scores) > len(FUNCTIONS[f][1]):
        return [f"{where}: at most {len(FUNCTIONS[f][1])} barrier scores"]
    return []


def validate(d):
    """Return a list of error strings (empty = valid). Accepts legacy v1 and v2 documents."""
    if not isinstance(d, dict):
        return ["document must be a JSON object"]
    if is_legacy(d):
        return assess.validate(d)
    errs = []
    meta = d.get("meta") if isinstance(d.get("meta"), dict) else {}
    if not str(meta.get("country", "")).strip(): errs.append("meta.country is required")
    if meta.get("status") not in STATUSES: errs.append(f"meta.status must be one of {STATUSES}")
    fs = d.get("functions")
    if not isinstance(fs, dict) or set(fs) != set(FUNCTIONS) or any(not isinstance(v, dict) for v in fs.values()):
        return errs + ["functions must cover exactly F1-F7"]
    shape_errs, errs = errs, []
    for f, v in fs.items():
        if v.get("priority") not in PRIORITIES: errs.append(f"{f}: priority must be one of {PRIORITIES}")
        errs += _barrier_errs(f, f, v.get("barriers", []))
        if not isinstance(v.get("evidence", []), list): errs.append(f"{f}: evidence must be a list")
        gs_map = v.get("group_scores") or {}
        if not isinstance(gs_map, dict):
            errs.append(f"{f}: group_scores must be an object")
            continue
        for g, gs in gs_map.items():
            if not re.fullmatch(r"[a-z][a-z0-9_]*", str(g)): errs.append(f"{f}: bad stakeholder group key {g!r}")
            if not isinstance(gs, dict) or gs.get("priority") not in PRIORITIES + [None]:
                errs.append(f"{f}.{g}: bad priority")
            else:
                errs += _barrier_errs(f"{f}.{g}", f, gs.get("barriers", []))
    if errs: return shape_errs + errs  # malformed scores: skip checks that would trip over them
    # Reuse the v1 checks for sector, max High and barrier range.
    errs = shape_errs + assess.validate(to_legacy(d))
    groups = {g for v in fs.values() for g in (v.get("group_scores") or {})}
    for g in groups:
        if sum((fs[f].get("group_scores") or {}).get(g, {}).get("priority") == "High" for f in fs) > MAX_HIGH:
            errs.append(f"group {g}: at most {MAX_HIGH} High priorities")
    ev_list = d.get("evidence", [])
    if not isinstance(ev_list, list) or any(not isinstance(e, dict) for e in ev_list):
        return errs + ["evidence must be a list of objects"]
    ev_ids = [e.get("id") for e in ev_list]
    if len(set(ev_ids)) != len(ev_ids) or not all(isinstance(x, str) and x.strip() for x in ev_ids):
        errs.append("evidence ids must be unique and non-empty")
    for e in ev_list:
        if e.get("type") not in EVIDENCE_TYPES: errs.append(f"evidence {e.get('id')}: type must be one of {EVIDENCE_TYPES}")
    for f, v in fs.items():
        for e in v.get("evidence", []):
            if e not in ev_ids: errs.append(f"{f}: unknown evidence id {e}")
    ml = d.get("multilevel") if isinstance(d.get("multilevel"), dict) else {}
    for lvl in LEVELS["values"]:
        if not isinstance(ml.get(lvl, []), list) or any(not isinstance(x, dict) for x in ml.get(lvl, [])):
            errs.append(f"multilevel.{lvl} must be a list of objects")
    for r in ml.get("regime", []) if isinstance(ml.get("regime", []), list) else []:
        if isinstance(r, dict) and r.get("stance") not in STANCES:
            errs.append(f"regime actor {r.get('actor')!r}: stance must be one of {STANCES}")
    for n in ml.get("niche", []) if isinstance(ml.get("niche", []), list) else []:
        if isinstance(n, dict) and n.get("function") and n["function"] not in FUNCTIONS:
            errs.append(f"niche {n.get('initiative')!r}: unknown function")
    mat = d.get("maturity") if isinstance(d.get("maturity"), dict) else {}
    phases = list(MATURITY["phases"])
    if mat.get("system") not in phases + [None]: errs.append(f"maturity.system must be one of {phases}")
    mat_fs = mat.get("functions") if isinstance(mat.get("functions"), dict) else {}
    for f, p in mat_fs.items():
        if f not in FUNCTIONS or p not in phases + [None]: errs.append(f"maturity.functions.{f}: bad phase")
    port = d.get("portfolio", [])
    if not isinstance(port, list) or any(not isinstance(i, dict) for i in port):
        return errs + ["portfolio must be a list of objects"]
    ids = [i.get("id") for i in port]
    if len(set(ids)) != len(ids) or not all(isinstance(x, str) and x.strip() for x in ids):
        errs.append("portfolio ids must be unique and non-empty")
    for i in port:
        w = f"portfolio {i.get('id')}"
        if i.get("element") not in PORTFOLIO: errs.append(f"{w}: unknown element {i.get('element')!r}")
        if i.get("cell") not in GRID_CELLS: errs.append(f"{w}: unknown grid cell {i.get('cell')!r}")
        if i.get("level") not in LEVELS["values"]: errs.append(f"{w}: level must be one of {list(LEVELS['values'])}")
        if i.get("status") not in ITEM_STATUSES: errs.append(f"{w}: status must be one of {ITEM_STATUSES}")
        fns, shks = i.get("functions", []), i.get("shocks", [])
        if not isinstance(fns, list) or any(f not in FUNCTIONS for f in fns): errs.append(f"{w}: unknown function")
        if not isinstance(shks, list) or any(s not in SCENARIOS for s in shks): errs.append(f"{w}: unknown shock scenario")
    pws = d.get("pathways", [])
    if not isinstance(pws, list) or any(not isinstance(p, dict) for p in pws):
        return errs + ["pathways must be a list of objects"]
    pw_ids = [p.get("id") for p in pws]
    if len(set(pw_ids)) != len(pw_ids) or not all(isinstance(x, str) and x.strip() for x in pw_ids):
        errs.append("pathway ids must be unique and non-empty")
    for p in pws:
        phs = p.get("phases", [])
        if not isinstance(phs, list) or any(not isinstance(ph, dict) for ph in phs):
            errs.append(f"pathway {p.get('id')}: phases must be a list of objects")
            continue
        for ph in phs:
            ph_items = ph.get("items", [])
            if not isinstance(ph_items, list):
                errs.append(f"pathway {p.get('id')}: phase items must be a list")
                continue
            for ref in ph_items:
                if ref not in ids: errs.append(f"pathway {p.get('id')}: unknown portfolio id {ref}")
    fs_list = d.get("foresight", [])
    if not isinstance(fs_list, list) or any(not isinstance(x, dict) for x in fs_list):
        errs.append("foresight must be a list of objects")
    drafts = d.get("ai_drafts", [])
    if not isinstance(drafts, list) or any(not isinstance(a, dict) for a in drafts):
        errs.append("ai_drafts must be a list of objects")
    else:
        for a in drafts:
            if a.get("status") not in DRAFT_STATUSES: errs.append(f"ai draft {a.get('id')}: bad status")
    return errs


def snapshot(d, name, note=""):
    """Freeze ws1/ws2 in place. ws2 requires ws1; frozen snapshots are never overwritten."""
    ws = d["workshops"]
    if name not in ("ws1", "ws2"): raise ValueError("snapshot must be ws1 or ws2")
    if ws.get(name): raise ValueError(f"{name} is already frozen")
    if name == "ws2" and not ws.get("ws1"): raise ValueError("freeze ws1 first")
    ws[name] = {"frozen_at": now(), "note": note, "data": copy.deepcopy({k: d[k] for k in SNAPSHOT_FIELDS})}
    d["meta"]["status"] = name
    d["audit"].append({"at": now(), "action": f"freeze {name}", "note": note})
    return ws[name]


def diff(a, b):
    """Changes from snapshot data a to b (the WS1->WS2 'impact and learning' evidence)."""
    out = {"functions": [], "maturity": [], "portfolio": {"added": [], "removed": [], "changed": []},
           "pathways": {"added": [], "removed": [], "changed": []}, "multilevel": [], "foresight": False}
    for f in FUNCTIONS:
        fa, fb = a["functions"][f], b["functions"][f]
        for k in ("priority", "barriers"):
            if fa.get(k) != fb.get(k): out["functions"].append({"function": f, "field": k, "from": fa.get(k), "to": fb.get(k)})
    ma, mb = a.get("maturity", {}), b.get("maturity", {})
    if ma.get("system") != mb.get("system"): out["maturity"].append({"scope": "system", "from": ma.get("system"), "to": mb.get("system")})
    for f in FUNCTIONS:
        x, y = ma.get("functions", {}).get(f), mb.get("functions", {}).get(f)
        if x != y: out["maturity"].append({"scope": f, "from": x, "to": y})
    for key in ("portfolio", "pathways"):
        ia, ib = {i["id"]: i for i in a.get(key, [])}, {i["id"]: i for i in b.get(key, [])}
        out[key]["added"] = [k for k in ib if k not in ia]
        out[key]["removed"] = [k for k in ia if k not in ib]
        out[key]["changed"] = [k for k in ib if k in ia and ia[k] != ib[k]]
    mla, mlb = a.get("multilevel", {}), b.get("multilevel", {})
    for lvl in LEVELS["values"]:
        if mla.get(lvl, []) != mlb.get(lvl, []):
            out["multilevel"].append({"level": lvl, "from_count": len(mla.get(lvl, [])), "to_count": len(mlb.get(lvl, []))})
    out["foresight"] = a.get("foresight", []) != b.get("foresight", [])
    return out


def divergence(d):
    """Per function: each stakeholder group's priority and mean barrier, plus the spread between groups."""
    rows = []
    for f, v in d["functions"].items():
        gs = v.get("group_scores") or {}
        means = {g: round(sum(s["barriers"]) / len(s["barriers"]), 2) for g, s in gs.items() if s.get("barriers")}
        prios = {g: s.get("priority") for g, s in gs.items() if s.get("priority")}
        spread = round(max(means.values()) - min(means.values()), 2) if len(means) > 1 else 0
        rows.append({"function": f, "name": FUNCTIONS[f][0], "priorities": prios, "barrier_means": means,
                     "spread": spread, "priority_disagreement": len(set(prios.values())) > 1,
                     "flag": spread >= 1.5 or len(set(prios.values())) > 1})
    return rows


def groups(d):
    found = {g for v in d["functions"].values() for g in (v.get("group_scores") or {})}
    return STAKEHOLDER_GROUPS + sorted(found - set(STAKEHOLDER_GROUPS))
