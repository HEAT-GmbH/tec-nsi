"""Layer A deterministic Stage 1 -> Stage 2 -> Stage 3 progression QA checks.

Runs completely offline with zero AI and zero hallucination. Checks logical
coherence across workshop stages and blocks premature sign-off on unvalidated
pre-filled suggestions.
"""
from .framework import FUNCTIONS, MATURITY, GOAL_PROFILES, GRID_ROW, PORTFOLIO_GRID
from . import model, stress
import copy


def _check(cid, transition, title, severity, status, items, explanation, fix_hint):
    return {
        "id": cid,
        "transition": transition,
        "title": title,
        "severity": severity,
        "status": status,  # pass | warn | fail
        "items": items,
        "explanation": explanation,
        "fix_hint": fix_hint,
    }


def _unvalidated_items(d):
    found = []
    for lvl in ("landscape", "regime", "niche"):
        for idx, e in enumerate(d.get("multilevel", {}).get(lvl, []), 1):
            if isinstance(e, dict) and e.get("validation_status") == "suggested":
                found.append(f"multilevel.{lvl}.{idx}")
    for idx, e in enumerate(d.get("foresight", []), 1):
        if isinstance(e, dict) and e.get("validation_status") == "suggested":
            found.append(f"foresight.{idx}")
    for p in d.get("portfolio", []):
        if isinstance(p, dict) and p.get("validation_status") == "suggested":
            found.append(f"portfolio.{p.get('id', '?')}")
    for pw in d.get("pathways", []):
        if isinstance(pw, dict) and pw.get("validation_status") == "suggested":
            found.append(f"pathways.{pw.get('id', '?')}")
    return found


def run(d):
    """Run all 8 deterministic Stage 1 -> Stage 2 -> Stage 3 progression checks."""
    checks = []
    fs = d.get("functions", {})
    portfolio = d.get("portfolio", [])
    pathways = d.get("pathways", [])
    ml = d.get("multilevel", {})
    foresight = d.get("foresight", [])
    log = (d.get("workshops") or {}).get("log") or []

    # QA-01: Stage 1 -> 2 Unresolved stakeholder divergence
    div_rows = model.divergence(d)
    flagged_div = [r["function"] for r in div_rows if r.get("flag")]
    unexplained_div = [
        f for f in flagged_div
        if not (fs.get(f, {}).get("notes") or "").strip()
        and not any(
            f in p.get("functions", []) and p.get("element") in ("Intermediation", "Collective agency", "Coordination")
            for p in portfolio
        )
    ]
    if unexplained_div:
        checks.append(_check(
            "QA-01", "Stage 1 -> Stage 2", "Unresolved stakeholder divergence", "high", "fail",
            unexplained_div,
            f"Stakeholder groups strongly disagree on {', '.join(unexplained_div)}, but neither agreed consensus notes nor a Stage 2 intermediation/collective-agency lever addresses the conflict.",
            "Record workshop consensus notes in Stage 1 or add an Intermediation / Collective agency item in Stage 2.",
        ))
    else:
        checks.append(_check(
            "QA-01", "Stage 1 -> Stage 2", "Stakeholder divergence addressed", "info", "pass",
            flagged_div,
            f"All {len(flagged_div)} flagged divergence function(s) have consensus notes or dialogue levers." if flagged_div else "No unresolved divergence flags detected.",
            "",
        ))

    # QA-02: Stage 1 -> 2 Severe barrier (>=2) or High-priority function coverage
    severe_or_high = [
        f for f in FUNCTIONS
        if fs.get(f, {}).get("priority") == "High"
        or any(isinstance(b, (int, float)) and b >= 2 for b in fs.get(f, {}).get("barriers", []))
    ]
    uncovered = [f for f in severe_or_high if not any(f in p.get("functions", []) for p in portfolio)]
    if uncovered:
        checks.append(_check(
            "QA-02", "Stage 1 -> Stage 2", "Severe barrier coverage gap", "high", "fail",
            uncovered,
            f"Stage 1 scored High priority or severe barriers (>=2) in {', '.join(uncovered)}, with zero mapped Stage 2 portfolio levers.",
            "Map at least one existing or proposed Stage 2 portfolio item to each uncovered function.",
        ))
    else:
        checks.append(_check(
            "QA-02", "Stage 1 -> Stage 2", "Severe barriers covered in Stage 2", "info", "pass",
            severe_or_high,
            f"All {len(severe_or_high)} High-priority or severe-barrier function(s) have Stage 2 portfolio coverage.",
            "",
        ))

    # QA-03: Stage 1 -> 2 Regime resistance vs mere niche support (Kivimaa & Kern 2016)
    resistant = [r.get("actor") or "unnamed regime actor" for r in ml.get("regime", []) if isinstance(r, dict) and r.get("stance") == "resistant"]
    has_regime_lever = any(
        p.get("level") == "regime" or "F6" in p.get("functions", []) or p.get("element") == "Coordination"
        for p in portfolio
    )
    if resistant and not has_regime_lever:
        checks.append(_check(
            "QA-03", "Stage 1 -> Stage 2", "Resistant regime actors unaddressed", "medium", "warn",
            resistant,
            f"Stage 1 maps resistant regime actor(s) ({', '.join(resistant)}), but Stage 2 relies only on niche support without regime-level coordination or F6 legitimation levers.",
            "Add a regime-level Instrument, Strategy or F6 Legitimation process in Stage 2.",
        ))
    else:
        checks.append(_check(
            "QA-03", "Stage 1 -> Stage 2", "Regime alignment check", "info", "pass",
            resistant,
            "Resistant regime actors are paired with regime/F6 levers in Stage 2." if resistant else "No resistant regime actors flagged without levers.",
            "",
        ))

    # QA-04: Stage 1 -> 2 Foresight / STEEP drivers linked to portfolio resilience
    has_foresight_link = any(p.get("shocks") or p.get("level") == "landscape" for p in portfolio)
    if foresight and not has_foresight_link:
        checks.append(_check(
            "QA-04", "Stage 1 -> Stage 2", "Foresight drivers unlinked to portfolio shocks", "low", "warn",
            [f.get("driver", "driver") for f in foresight[:4]],
            f"Stage 1 defines {len(foresight)} foresight driver(s), but no Stage 2 portfolio item tags shock exposure or landscape alignment.",
            "Tag exposed Stage 2 items with shock scenarios or add a landscape-aligned action.",
        ))
    else:
        checks.append(_check(
            "QA-04", "Stage 1 -> Stage 2", "Foresight-to-portfolio linkage", "info", "pass",
            [],
            "Stage 1 foresight drivers connect to Stage 2 shock tags or landscape levers." if foresight else "Add Stage 1 foresight drivers (or pull JRC STEEP factors) to test future resilience.",
            "",
        ))

    # QA-05: Stage 2 -> 3 High-severity stress-test findings tracked in Stage 3 learning log
    stress_now = stress.run(d)
    high_stress = [r["check"] for r in stress_now if r.get("severity") == "high"]
    if high_stress and not log:
        checks.append(_check(
            "QA-05", "Stage 2 -> Stage 3", "High stress-test risks not logged in Workshop 2", "high", "fail",
            high_stress,
            f"Stage 2 stress test reports {len(high_stress)} high-severity finding(s) ({', '.join(high_stress)}), and the Stage 3 learning log is still empty.",
            "Resolve the high-severity stress findings in the portfolio or record the room's mitigation rationale in the Stage 3 learning log.",
        ))
    else:
        checks.append(_check(
            "QA-05", "Stage 2 -> Stage 3", "Stress-test risks tracked", "info", "pass",
            high_stress,
            "High stress-test findings are accompanied by Stage 3 learning-log decisions." if high_stress else "Zero high-severity stress-test failures.",
            "",
        ))

    # QA-06: Stage 2 -> 3 High-priority portfolio items scheduled into Stage 3 pathways
    high_fns = {f for f, v in fs.items() if v.get("priority") == "High"}
    high_items = [p["id"] for p in portfolio if set(p.get("functions", [])) & high_fns]
    in_pathways = {pid for pw in pathways for ph in pw.get("phases", []) for pid in ph.get("items", [])}
    unscheduled = [pid for pid in high_items if pid not in in_pathways]
    if high_items and unscheduled:
        checks.append(_check(
            "QA-06", "Stage 2 -> Stage 3", "High-priority portfolio items missing from pathways", "medium", "warn",
            unscheduled,
            f"Stage 2 item(s) {', '.join(unscheduled)} address High-priority functions but are not scheduled into any Stage 3 transition pathway phase.",
            "Place these items into a Stage 3 pathway phase or document why they are deferred in the learning log.",
        ))
    else:
        checks.append(_check(
            "QA-06", "Stage 2 -> Stage 3", "High-priority items sequenced in pathways", "info", "pass",
            high_items,
            f"All {len(high_items)} High-priority portfolio item(s) appear in Stage 3 transition pathways." if high_items else "No High-priority portfolio items yet.",
            "",
        ))

    # QA-07: Stage 2 -> 3 Maturity-aware pathway sequencing (F1/F2 before F3 scaling)
    early = list(MATURITY["phases"])[0]
    mat = d.get("maturity") or {}
    weak_f12 = [f for f in ("F1", "F2") if max(fs.get(f, {}).get("barriers") or [0]) >= 2]
    is_early = mat.get("system") == early or any((mat.get("functions") or {}).get(f) == early for f in ("F1", "F2", "F3"))
    by_id = {p["id"]: p for p in portfolio if "id" in p}
    bad_pws = []
    if weak_f12 or is_early:
        for pw in pathways:
            phases = pw.get("phases") or []
            if not phases:
                continue
            p1_items = [by_id[i] for i in phases[0].get("items", []) if i in by_id]
            has_f3 = any("F3" in it.get("functions", []) for it in p1_items)
            has_f12 = any({"F1", "F2"} & set(it.get("functions", [])) for it in p1_items)
            if has_f3 and not has_f12:
                bad_pws.append(pw.get("id", "PW"))
    if bad_pws:
        checks.append(_check(
            "QA-07", "Stage 2 -> Stage 3", "Premature F3 market scaling in Phase 1", "medium", "warn",
            bad_pws,
            f"Pathway(s) {', '.join(bad_pws)} schedule F3 market formation in Phase 1 without prerequisite F1/F2 knowledge or pilot items despite F1/F2 barriers >=2 or early maturity.",
            "Add foundational F1/F2 pilot items to Phase 1 or move F3 market scaling to Phase 2.",
        ))
    else:
        checks.append(_check(
            "QA-07", "Stage 2 -> Stage 3", "Pathway maturity sequencing coherent", "info", "pass",
            [],
            "Phase 1 sequencing respects F1/F2 capability foundations before F3 scaling.",
            "",
        ))

    # QA-08: Stages 1-3 Unvalidated pre-filled suggestion gate
    unval = _unvalidated_items(d)
    if unval:
        checks.append(_check(
            "QA-08", "Stages 1 -> 3", "Unvalidated pre-filled suggestions pending", "high", "fail",
            unval,
            f"{len(unval)} imported good-practice suggestion(s) ({', '.join(unval[:6])}) are still marked 'suggested' and have not been validated or adapted by workshop participants.",
            "Click Validate, Adapt, or Reject on every suggested item before Stage 4 review.",
        ))
    else:
        checks.append(_check(
            "QA-08", "Stages 1 -> 3", "All items workshop-validated (zero pending suggestions)", "info", "pass",
            [],
            "No unvalidated pre-filled dropdown suggestions remain.",
            "",
        ))

    fails = sum(1 for c in checks if c["status"] == "fail")
    warns = sum(1 for c in checks if c["status"] == "warn")
    passes = sum(1 for c in checks if c["status"] == "pass")
    s12_fails = sum(1 for c in checks if c["transition"] == "Stage 1 -> Stage 2" and c["status"] == "fail")
    s23_fails = sum(1 for c in checks if c["transition"] == "Stage 2 -> Stage 3" and c["status"] == "fail")
    overall = "action_required" if fails else ("review_warnings" if warns else "coherent")
    portfolio_scores = score_portfolio_items(d)
    guidance = goal_guidance(d, checks, portfolio_scores)
    ctcn_rubric = ctcn_readiness(d, checks)
    return {
        "goal_profile": d.get("goal_profile") if d.get("goal_profile") in GOAL_PROFILES else "balanced",
        "summary": {
            "overall": overall,
            "passed": passes,
            "warnings": warns,
            "failures": fails,
            "total": len(checks),
            "stage1_to_2_ready": s12_fails == 0,
            "stage2_to_3_ready": s23_fails == 0,
            "unvalidated_suggestions": len(unval),
            "readiness_score": guidance["readiness_score"],
            "ctcn_readiness_score": ctcn_rubric["score"],
        },
        "checks": checks,
        "goal_guidance": guidance,
        "portfolio_scores": portfolio_scores,
        "ctcn_readiness": ctcn_rubric,
    }


def score_portfolio_items(d):
    """Score Stage 2 portfolio items (1.0-10.0) weighted by the project's Stage 0 goal_profile."""
    fs = d.get("functions", {})
    high_fns = {f for f, v in fs.items() if v.get("priority") == "High"}
    severe_fns = {f for f, v in fs.items() if any(isinstance(b, (int, float)) and b >= 2 for b in v.get("barriers", []))}
    gp_key = d.get("goal_profile") if d.get("goal_profile") in GOAL_PROFILES else "balanced"
    profile = GOAL_PROFILES[gp_key]
    w = profile["weights"]
    boost_fns = set(profile.get("boost_functions") or [])
    from .framework import SCENARIOS
    rows = []
    for it in d.get("portfolio", []):
        if not isinstance(it, dict) or not it.get("id"):
            continue
        fns = set(it.get("functions") or [])
        # 1. Barrier impact (normalized to profile weight w['barrier'])
        b_raw = 1.0 if (fns & high_fns) else (0.75 if (fns & severe_fns) else (0.4 if fns else 0.1))
        b_score = w["barrier"] * b_raw
        # 2. Shock resilience (normalized to w['resilience'])
        hits = [sid for sid in SCENARIOS if stress.hit_by(it, sid)]
        sh_raw = max(0.2, 1.0 - 0.22 * len(hits))
        sh_score = w["resilience"] * sh_raw
        # 3. Multi-function & goal-mandate leverage (normalized to w['leverage'])
        lev_raw = min(1.0, 0.32 * len(fns) + (0.25 if (fns & boost_fns) else 0.0))
        lev_score = w["leverage"] * lev_raw
        # 4. Readiness & source backing (normalized to w['readiness'])
        rd_raw = 0.35 if it.get("status") == "existing" else (0.35 if gp_key == "ctcn_ta" else 0.2)
        if (it.get("owner") or "").strip():
            rd_raw += 0.25
        if (it.get("source") or "").strip():
            rd_raw += 0.25
        if it.get("validation_status") != "suggested":
            rd_raw += 0.15
        rd_score = w["readiness"] * min(1.0, rd_raw)
        total = round(max(1.0, min(10.0, b_score + sh_score + lev_score + rd_score)), 1)
        if {"F1", "F2"} & fns:
            rec_phase = "Phase 1: Foundation (0-18 mo)"
        elif {"F3", "F5"} & fns:
            rec_phase = "Phase 2: Scaling & Finance (18-36 mo)"
        else:
            rec_phase = "Cross-phase Governance / Legitimation"
        ctcn_fit = bool((fns & (high_fns | severe_fns)) and it.get("status") == "proposed")
        rows.append({
            "id": it["id"],
            "name": it.get("name") or "(unnamed item)",
            "selection_score": total,
            "breakdown": {
                "barrier_impact": round(b_score, 1),
                "shock_resilience": round(sh_score, 1),
                "leverage": round(lev_score, 1),
                "readiness": round(rd_score, 1),
            },
            "shock_count": len(hits),
            "recommended_phase": rec_phase,
            "ctcn_candidate": ctcn_fit,
            "validation_status": it.get("validation_status") or "validated",
        })
    rows.sort(key=lambda r: (-r["selection_score"], r["id"]))
    return rows


def ctcn_readiness(d, checks=None):
    """Deterministic 0-100 CTCN Annex 3 completeness & bankability rubric (never NDE sign-off)."""
    if checks is None:
        checks = []
    fs = d.get("functions", {})
    ev = d.get("evidence", [])
    dec = d.get("ctcn_decisions") or {}
    portfolio = d.get("portfolio", [])
    pathways = d.get("pathways", [])
    ws = d.get("workshops") or {}

    # 1. Problem-to-Barrier Traceability (0-20)
    dated_ev = sum(1 for e in ev if str(e.get("url") or "").startswith("http") and (e.get("accessed") or e.get("date")))
    scored_fns = sum(1 for f in FUNCTIONS if fs.get(f, {}).get("barriers"))
    c1 = min(20, round(10 * (scored_fns / 7.0)) + min(10, 3 * dated_ev))

    # 2. Prioritized Objective & Scope (0-20)
    has_obj = len((dec.get("objective") or "").strip()) >= 20
    sel_ids = set(dec.get("portfolio_ids") or [])
    c2 = (10 if has_obj else (4 if (dec.get("objective") or "").strip() else 0)) + min(10, 5 * len(sel_ids))

    # 3. Institutional Owner & Governance Named (0-20)
    target_items = [p for p in portfolio if p.get("id") in sel_ids] if sel_ids else portfolio
    owned = sum(1 for p in target_items if (p.get("owner") or "").strip())
    owner_ratio = (owned / len(target_items)) if target_items else 0.0
    has_regime = any(p.get("level") == "regime" or "F6" in (p.get("functions") or []) for p in target_items)
    c3 = min(20, round(14 * owner_ratio) + (6 if has_regime else 0))

    # 4. Sequenced Timeline & Shock Resilience (0-20)
    in_pw = {pid for pw in pathways for ph in pw.get("phases", []) for pid in ph.get("items", [])}
    c4 = (8 if in_pw else 0) + (6 if d.get("stress_results") else 0) + (6 if (ws.get("log") or []) else 0)

    # 5. Validation & NDE Ownership Safeguards (0-20)
    unval = _unvalidated_items(d)
    c5 = (7 if ws.get("ws1") else 0) + (7 if ws.get("ws2") else 0) + (6 if not unval else 0)

    total = min(100, c1 + c2 + c3 + c4 + c5)
    grade = "Submission-ready draft (awaiting NDE review)" if total >= 80 else ("Strong working draft" if total >= 60 else "Early scoping draft")
    criteria = [
        {"name": "Problem-to-barrier traceability", "score": c1, "max": 20, "status": "pass" if c1 >= 16 else "warn",
         "hint": "Cite dated public URLs in Stage 0 and complete F1-F7 barrier scoring." if c1 < 16 else "Traced to dated public sources."},
        {"name": "Prioritized TA objective & selected actions", "score": c2, "max": 20, "status": "pass" if c2 >= 15 else "warn",
         "hint": "Draft a clear TA objective (>=20 chars) and select 2+ portfolio actions on the CTCN tab." if c2 < 15 else "Objective and actions selected."},
        {"name": "National institutional owners & governance", "score": c3, "max": 20, "status": "pass" if c3 >= 16 else "warn",
         "hint": "Assign a national owner/ministry to every selected item and include a regime/F6 lever." if c3 < 16 else "Owners and governance covered."},
        {"name": "Sequenced pathway & stress-test backing", "score": c4, "max": 20, "status": "pass" if c4 >= 14 else "warn",
         "hint": "Schedule items into Stage 3 phases, run stress test, and log Workshop 2 mitigation decisions." if c4 < 14 else "Backed by pathway and stress test."},
        {"name": "Workshop validation & NDE safeguards", "score": c5, "max": 20, "status": "pass" if c5 >= 14 else "warn",
         "hint": "Freeze WS1/WS2 and validate or reject all pre-filled suggestions before NDE handover." if c5 < 14 else "Validated; NDE signature kept blank."},
    ]
    return {
        "score": total,
        "grade": grade,
        "criteria": criteria,
        "advisory_note": "Deterministic readiness rubric for workshop quality assurance; never constitutes NDE sign-off or CTCN eligibility approval.",
    }


def preview_delta(d, candidate):
    """Compute lightweight What-If outcome delta if a Stage 2 candidate is added and validated."""
    fs = d.get("functions", {})
    portfolio = d.get("portfolio", [])
    high_fns = {f for f, v in fs.items() if v.get("priority") == "High"}
    severe_or_high = {
        f for f in FUNCTIONS
        if fs.get(f, {}).get("priority") == "High"
        or any(isinstance(b, (int, float)) and b >= 2 for b in fs.get(f, {}).get("barriers", []))
    }
    covered_before = {f for p in portfolio for f in (p.get("functions") or [])}
    cand_fns = set(candidate.get("functions") or [])
    newly_covered = sorted((severe_or_high - covered_before) & cand_fns)
    covers_high = sorted(high_fns & cand_fns)

    used_rows = {GRID_ROW[p["cell"]] for p in portfolio if p.get("cell") in GRID_ROW}
    cand_row = GRID_ROW.get(candidate.get("cell"))
    fills_row = cand_row is not None and cand_row not in used_rows
    row_label = " / ".join(PORTFOLIO_GRID["rows"][cand_row]) if fills_row else ""

    resistant = [r for r in (d.get("multilevel") or {}).get("regime", []) if isinstance(r, dict) and r.get("stance") == "resistant"]
    had_regime_lever = any(p.get("level") == "regime" or "F6" in (p.get("functions") or []) or p.get("element") == "Coordination" for p in portfolio)
    closes_regime = bool(resistant and not had_regime_lever and (candidate.get("level") == "regime" or "F6" in cand_fns or candidate.get("element") == "Coordination"))

    had_foresight_link = any(p.get("shocks") or p.get("level") == "landscape" for p in portfolio)
    closes_foresight = bool((d.get("foresight") or []) and not had_foresight_link and (candidate.get("shocks") or candidate.get("level") == "landscape"))

    qa_resolved = []
    if newly_covered and not (severe_or_high - (covered_before | cand_fns)):
        qa_resolved.append("QA-02")
    if closes_regime:
        qa_resolved.append("QA-03")
    if closes_foresight:
        qa_resolved.append("QA-04")

    # Estimate readiness point gain (exact match to goal_guidance Pillar 2 rules)
    p2_gain = 0
    if len(portfolio) < 5:
        p2_gain += min(3, 15 - 3 * len(portfolio))
    if "QA-02" in qa_resolved:
        p2_gain += 7
    if "QA-03" in qa_resolved:
        p2_gain += 5

    parts = []
    if p2_gain > 0:
        parts.append(f"+{p2_gain} Readiness pts")
    if qa_resolved:
        parts.append("Closes " + ", ".join(qa_resolved))
    if newly_covered:
        parts.append("Closes severe gap: " + ", ".join(newly_covered))
    elif covers_high:
        parts.append("Reinforces High: " + ", ".join(covers_high))
    if fills_row:
        parts.append("Fills empty grid row (" + row_label + ")")
    if not parts:
        parts.append("Broadens portfolio diversity (" + (", ".join(sorted(cand_fns)) or "cross-cutting") + ")")

    return {
        "readiness_delta": p2_gain,
        "qa_resolved": qa_resolved,
        "newly_covered": newly_covered,
        "covers_high": covers_high,
        "fills_empty_row": fills_row,
        "summary": " | ".join(parts),
    }


def goal_guidance(d, checks, portfolio_scores):
    """Compute goal-seeking readiness (0-100) and top 3 highest-impact next actions."""
    fs = d.get("functions", {})
    ws = d.get("workshops") or {}
    portfolio = d.get("portfolio", [])
    pathways = d.get("pathways", [])
    dec = d.get("ctcn_decisions") or {}

    # Pillar 1: Diagnosis readiness (0-30)
    scored_fns = sum(1 for f in FUNCTIONS if fs.get(f, {}).get("barriers"))
    p1 = round(14 * (scored_fns / 7.0))
    if any(len(v.get("group_scores") or {}) >= 2 for v in fs.values()):
        p1 += 6
    if any((d.get("multilevel") or {}).get(k) for k in ("landscape", "regime", "niche")):
        p1 += 5
    if ws.get("ws1"):
        p1 += 5

    # Pillar 2: Portfolio & Resilience readiness (0-35)
    p2 = 0
    if portfolio:
        p2 += min(15, 3 * len(portfolio))
    if d.get("stress_results"):
        p2 += 8
    qa_by_id = {c["id"]: c for c in checks}
    if qa_by_id.get("QA-02", {}).get("status") == "pass":
        p2 += 7
    if qa_by_id.get("QA-03", {}).get("status") == "pass":
        p2 += 5

    # Pillar 3: Actionable Pathway & CTCN readiness (0-35)
    p3 = 0
    if pathways and any(ph.get("items") for pw in pathways for ph in pw.get("phases", [])):
        p3 += 12
    if qa_by_id.get("QA-06", {}).get("status") == "pass" and qa_by_id.get("QA-07", {}).get("status") == "pass":
        p3 += 8
    if qa_by_id.get("QA-08", {}).get("status") == "pass":
        p3 += 5
    if ws.get("ws2"):
        p3 += 5
    if (dec.get("objective") or "").strip() or dec.get("portfolio_ids"):
        p3 += 5

    readiness = min(100, p1 + p2 + p3)

    # Build prioritized goal-seeking action queue (1-10 impact score)
    actions = []
    stage_map = {"QA-01": 1, "QA-02": 2, "QA-03": 2, "QA-04": 2, "QA-05": 3, "QA-06": 3, "QA-07": 3, "QA-08": 2}
    for c in checks:
        if c["status"] == "pass":
            continue
        impact = 9.5 if c["severity"] == "high" else (8.4 if c["severity"] == "medium" else 7.2)
        actions.append({
            "id": c["id"],
            "impact_score": impact,
            "target_stage": stage_map.get(c["id"], 2),
            "title": c["title"],
            "why": c["explanation"],
            "next_step": c["fix_hint"],
        })
    if not ws.get("ws1"):
        actions.append({
            "id": "GOAL-WS1", "impact_score": 8.8, "target_stage": 1,
            "title": "Freeze Workshop 1 baseline snapshot",
            "why": "Locks the agreed diagnosis so Stage 3 can measure WS1 -> WS2 learning.",
            "next_step": "Review Stage 1 scores and press Freeze WS1.",
        })
    if portfolio and not d.get("stress_results"):
        actions.append({
            "id": "GOAL-STRESS", "impact_score": 8.7, "target_stage": 2,
            "title": "Run deterministic Stage 2 stress test",
            "why": "Surfaces single-instrument traps, maturity mismatches and shock vulnerabilities before Workshop 2.",
            "next_step": "Open Stage 2 and press Run stress test.",
        })
    if not pathways:
        actions.append({
            "id": "GOAL-PW", "impact_score": 8.6, "target_stage": 3,
            "title": "Sequence top-scored items into a Stage 3 pathway",
            "why": "Turns a static list of interventions into an actionable 12-36 month national transition roadmap.",
            "next_step": "Open Stage 3 and insert a maturity-sequenced pathway template or place top-scored items.",
        })
    if not ((dec.get("objective") or "").strip() and dec.get("portfolio_ids")):
        top_cand = [r["id"] for r in portfolio_scores if r["ctcn_candidate"]][:2]
        cand_hint = f" Top candidates: {', '.join(top_cand)}." if top_cand else ""
        actions.append({
            "id": "GOAL-CTCN", "impact_score": 8.3, "target_stage": 6,
            "title": "Select priority levers for the editable CTCN Annex 3 request",
            "why": "Links validated national priorities straight to international technical assistance while keeping NDE sign-off separate.",
            "next_step": f"Open CTCN request tab and select priority portfolio items.{cand_hint}",
        })
    actions.sort(key=lambda a: (-a["impact_score"], a["id"]))
    return {
        "readiness_score": readiness,
        "pillars": {
            "diagnosis": {"score": p1, "max": 30, "label": "Stage 1 Diagnosis"},
            "portfolio": {"score": p2, "max": 35, "label": "Stage 2 Portfolio & Stress"},
            "pathway_ctcn": {"score": p3, "max": 35, "label": "Stage 3-4 Pathway & CTCN"},
        },
        "top_actions": actions[:4],
        "advisory_note": "Goal-seeking guidance and 1-10 selection scores are transparent deterministic workshop aids; final selection and sign-off remain strictly with the NDE and national stakeholders.",
    }
