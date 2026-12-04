"""Multi-window public TA and climate-finance application drafter (deterministic, source-cited, country-owned).

Grounded in UNFCCC TEC/CTCN, GCF Readiness/SAP, GEF-9 PIF/CBIT, Adaptation Fund AFCIA, and EU Global Gateway
official templates (verified 2026-12-05). Enforces the strict boundary between upstream drafts/concept skeletons
and downstream Accredited Entity fiduciary submissions ("Full Proposal Wall").
"""
from .framework import (
    FUNCTIONS, SECTORS, SECTOR_CLIMATE_OBJECTIVE, SECTOR_POW_AREA,
    DELIVERABLE_TEMPLATES, GENDER_OPTIONS, METHODOLOGY_BENCHMARKS,
)
from . import ctcn

ACCESSED = "2026-12-05"
DISCLAIMER = (
    "Editable working draft generated deterministically from this NSI diagnostic. "
    "NOT an official submission, NOT an endorsement, and NOT a funding commitment. "
    "Formal review, eligibility confirmation and sign-off remain strictly with the designated national authority."
)

WINDOWS = [
    {
        "id": "ctcn_response",
        "name": "CTCN Technical Assistance Request (Annex 3) & Response Plan Scoping",
        "tier": "full_editable_draft",
        "tier_label": "Tier 1: Full Editable Draft",
        "gatekeeper": "National Designated Entity (NDE)",
        "envelope": "Standard TA up to USD 150,000 (6-18 months)",
        "official_url": "https://www.ctc-n.org/technical-assistance/submit-request",
        "accessed": ACCESSED,
        "why_fit": "Native upstream output of the UNFCCC TEC NSI diagnostic: directly maps F1-F7 barriers, 3x3 portfolio levers, D1-D6 milestones and PMF 2023-2027 indicators.",
        "human_gaps": [
            "Official NDE ministerial signature and submission to ctcn@un.org",
            "Verification of no operational overlap with existing bilateral TA",
            "Named national co-implementing ministry / agency focal points",
        ],
    },
    {
        "id": "gcf_readiness",
        "name": "GCF Readiness & Preparatory Support Programme (RPSP 2024-2027) Draft",
        "tier": "full_editable_draft",
        "tier_label": "Tier 1: Full Editable Draft",
        "gatekeeper": "GCF National Designated Authority (NDA) + NDE / Delivery Partner",
        "envelope": "Multi-year programmatic readiness (up to USD 1M/yr under 2024-2027 Strategy; https://www.greenclimate.fund/readiness, accessed 2026-12-05)",
        "official_url": "https://www.greenclimate.fund/readiness",
        "accessed": ACCESSED,
        "why_fit": "Directly bridges the UNFCCC Technology Mechanism (NDE) and Financial Mechanism (NDA): maps F1/F4/F5 gaps to Readiness Objective 1 (institutional capacity) and Objective 2 (pipeline development; https://www.greenclimate.fund/readiness, accessed 2026-12-05).",
        "human_gaps": [
            "Official NDA Endorsement Letter and Delivery Partner selection via GCF Partner Portal (https://www.greenclimate.fund/readiness, accessed 2026-12-05)",
            "Granular Financial Proposal Excel budget (staffing rates, procurement plan, fiduciary fee)",
            "Country multi-year Readiness envelope balance verification with the NDA",
        ],
    },
    {
        "id": "af_afcia",
        "name": "Adaptation Fund Climate Innovation Accelerator (AFCIA, UNEP/CTCN) Concept Draft",
        "tier": "full_editable_draft",
        "tier_label": "Tier 1: Full Editable Draft (Adaptation)",
        "gatekeeper": "NDE + Eligible Local Applicant (public entity, NGO, SME or university)",
        "envelope": "Micro-grants up to USD 250,000 via UNEP/CTCN (https://www.ctc-n.org/adaptation-fund-climate-innovation-accelerator, accessed 2026-12-05)",
        "official_url": "https://www.ctc-n.org/adaptation-fund-climate-innovation-accelerator",
        "accessed": ACCESSED,
        "why_fit": "Co-managed by UNEP and CTCN using a Technology Concept Submission Form that maps 1:1 to NSI adaptation challenges, hardware/software/orgware innovation pilots and gender co-benefits (https://www.ctc-n.org/adaptation-fund-climate-innovation-accelerator, accessed 2026-12-05).",
        "human_gaps": [
            "Formal NDE endorsement and applicant legal/fiduciary verification",
            "Local community / sub-national beneficiary count and pilot site confirmation",
            "Submission during an open Adaptation Fund AFCIA call window (https://www.adaptation-fund.org/apply-funding/project-funding/project-proposal-materials/, accessed 2026-12-05)",
        ],
    },
    {
        "id": "gef_pif_cbit",
        "name": "GEF-9 (2026-2030) Project Identification Form (PIF) & CBIT Concept Skeleton",
        "tier": "concept_skeleton",
        "tier_label": "Tier 2: Concept-Note Skeleton",
        "gatekeeper": "GEF Operational Focal Point (OFP) + GEF Implementing Agency",
        "envelope": "STAR Climate Change / CBIT / LDCF / SCCF allocation (https://www.thegef.org/projects/templates, accessed 2026-12-05)",
        "official_url": "https://www.thegef.org/projects/templates",
        "accessed": ACCESSED,
        "why_fit": "Translates F1-F7 baseline barriers, alternative innovation scenarios, stakeholder mapping and F1/F7 knowledge management into GEF-9 PIF / CBIT Part I-II structure (https://www.thegef.org/projects/templates, accessed 2026-12-05).",
        "human_gaps": [
            "Country STAR / CBIT allocation check and formal GEF OFP Endorsement Letter",
            "GEF Implementing Agency selection, agency fee and GEF Portal submission (https://www.thegef.org/projects/templates, accessed 2026-12-05)",
            "Confirmed co-financing commitment letters and GEF Core Indicator targets",
        ],
    },
    {
        "id": "eu_global_gateway",
        "name": "EU Global Gateway / NDICI-Global Europe Strategic Investment Brief",
        "tier": "concept_skeleton",
        "tier_label": "Tier 2: Concept-Note Skeleton",
        "gatekeeper": "Line Ministry + EU Delegation (Team Europe)",
        "envelope": "Blended grants, guarantees and EIB/DFI co-financing (illustrative; https://international-partnerships.ec.europa.eu/policies/global-gateway_en, accessed 2026-12-05)",
        "official_url": "https://international-partnerships.ec.europa.eu/policies/global-gateway_en",
        "accessed": ACCESSED,
        "why_fit": "Natural bridge for EC JRC (CLIMTEC) pilots: packages systemic regulatory reforms (F3/F4) alongside investable demonstration pipelines for Team Europe dialogue.",
        "human_gaps": [
            "Alignment with bilateral EU Multi-annual Indicative Programme (MIP) and EU Delegation",
            "Sovereign co-financing and EIB / European DFI blending term sheets",
            "Private-sector partner commitments and formal diplomatic programming",
        ],
    },
    {
        "id": "gcf_sap_concept",
        "name": "GCF Simplified Approval Process (SAP, up to USD 25M) Concept Note Skeleton",
        "tier": "concept_skeleton",
        "tier_label": "Tier 2: Concept-Note Skeleton",
        "gatekeeper": "GCF NDA + Accredited / Direct Access Entity (AE / DAE)",
        "envelope": "Up to USD 25M for low-risk Category C / I-3 scaling projects (https://www.greenclimate.fund/projects/sap/resources, accessed 2026-12-05)",
        "official_url": "https://www.greenclimate.fund/projects/sap/resources",
        "accessed": ACCESSED,
        "why_fit": "Populates Sections A-C (Climate Rationale, F1-F7 barriers, Theory of Change, scaled portfolio components) to prepare an early briefing for an Accredited Entity (https://www.greenclimate.fund/projects/sap/resources, accessed 2026-12-05).",
        "human_gaps": [
            "Annex 1: Formal NDA No-Objection Letter and Accredited Entity sponsorship",
            "Annex 2 & 11: Bankable pre-feasibility engineering and FIRR/EIRR financial model",
            "Annex 4, 7/8 & 15: Legal due diligence, ESS Category C/I-3 screening and co-financing letters (https://www.greenclimate.fund/projects/sap/resources, accessed 2026-12-05)",
        ],
    },
    {
        "id": "gcf_full_fp",
        "name": "Full GCF Funding Proposal (FP / SAP-FP)",
        "tier": "not_recommended",
        "tier_label": "Out of Scope: Full Proposal Wall (DO NOT Auto-Generate)",
        "gatekeeper": "Accredited Entity (AE) with Board Fiduciary Mandate",
        "envelope": "Full investment package (>USD 25M or full SAP-FP; https://www.greenclimate.fund/projects/sap/resources, accessed 2026-12-05)",
        "official_url": "https://www.greenclimate.fund/projects/sap/resources",
        "accessed": ACCESSED,
        "why_fit": "NOT recommended for auto-generation from an NSI diagnostic: requires 50-100+ pages of accredited engineering feasibility, FIRR/DSCR models, ESIA/ESMS, tax/legal due diligence and term sheets. Start with GCF Readiness (RPSP) or SAP Concept Note Skeleton instead (https://www.greenclimate.fund/readiness, accessed 2026-12-05).",
        "human_gaps": [
            "Full Feasibility Study, Economic/Financial Model (FIRR/EIRR/DSCR) and Term Sheet (Annexes 2, 11, 16)",
            "Environmental and Social Impact Assessment / ESMS (Annex 6/7/8) and Tax/Legal Opinion (Annex 4/17)",
            "Accredited Entity fiduciary appraisal and signed co-financing letters (Annex 15)",
        ],
    },
]

WINDOW_BY_ID = {w["id"]: w for w in WINDOWS}
SUPPORTED_IDS = [w["id"] for w in WINDOWS if w["tier"] != "not_recommended"]


def assess_fit(d):
    """Score and rank public TA / climate-finance windows (1-10) for this case's sector, maturity and goal_profile."""
    m = d.get("meta", {})
    sector = m.get("sector", "")
    clim_obj = (d.get("ctcn_decisions") or {}).get("climate_objective") or SECTOR_CLIMATE_OBJECTIVE.get(sector, "Cross-cutting")
    is_adapt = clim_obj == "Adaptation" or sector in ("water_resilience", "ews")
    gp = d.get("goal_profile", "balanced")
    mat = (d.get("maturity") or {}).get("system") or "emergence"
    portfolio = d.get("portfolio", [])
    has_f1_f4 = any((d.get("functions", {}).get(f) or {}).get("priority") == "High" for f in ("F1", "F4", "F7"))
    has_f3_f5 = any((d.get("functions", {}).get(f) or {}).get("priority") == "High" for f in ("F3", "F5"))

    rows = []
    for w in WINDOWS:
        wid = w["id"]
        if wid == "ctcn_response":
            score = 9.6 if gp == "ctcn_ta" else 9.3
        elif wid == "gcf_readiness":
            score = 9.2 if (gp in ("ctcn_ta", "basin_governance") or has_f1_f4) else 8.8
        elif wid == "af_afcia":
            score = 9.1 if is_adapt else 5.8
        elif wid == "gef_pif_cbit":
            score = 8.6 if (has_f1_f4 or sector in ("industry", "energy_storage", "urban_mobility_sump")) else 8.1
        elif wid == "eu_global_gateway":
            score = 8.7 if (m.get("country") in ("Chile", "Montenegro") or gp == "ndc_investment") else 8.0
        elif wid == "gcf_sap_concept":
            score = 8.4 if (gp == "ndc_investment" or mat != "emergence" or has_f3_f5 or len(portfolio) >= 4) else 7.4
        else:
            score = 2.5
        rows.append({**w, "fit_score": round(score, 1), "generatable": w["tier"] != "not_recommended"})
    rows.sort(key=lambda r: (-r["fit_score"], r["id"]))
    return rows


def _diag_summary(d):
    m = d["meta"]
    sector_name = SECTORS.get(m["sector"], (m["sector"], ""))[0]
    fs = d.get("functions", {})
    highs = [f for f in FUNCTIONS if fs.get(f, {}).get("priority") == "High"]
    severe = [f for f in FUNCTIONS if any(isinstance(b, (int, float)) and b >= 2 for b in fs.get(f, {}).get("barriers", []))]
    chosen = d.get("ctcn_decisions") or {}
    sel_ids = set(chosen.get("portfolio_ids") or [])
    items = [p for p in d.get("portfolio", []) if not sel_ids or p.get("id") in sel_ids]
    if not items:
        items = d.get("portfolio", [])
    bm = METHODOLOGY_BENCHMARKS.get(m["sector"])
    bm_scores = d.get("benchmark_scores") or {}
    bm_gaps = []
    if bm:
        for c in bm["criteria"]:
            if bm_scores.get(c["id"]) in ("not_started", "early"):
                bm_gaps.append(f"{c['id']} ({c['name']}): {bm_scores[c['id']]}")
    evidence = [e for e in d.get("evidence", []) if e.get("title") != "Local context"]
    attachments = [a for a in d.get("attachments", []) if isinstance(a, dict) and a.get("filename")]
    return {
        "country": m["country"],
        "geo": d.get("geo_name") or "National",
        "geo_level": d.get("geo_level", "national"),
        "sector_code": m["sector"],
        "sector_name": sector_name,
        "climate_objective": chosen.get("climate_objective") or SECTOR_CLIMATE_OBJECTIVE.get(m["sector"], "Cross-cutting (Mitigation and Adaptation)"),
        "pow_area": chosen.get("pow_area") or SECTOR_POW_AREA.get(m["sector"], "National Systems of Innovation"),
        "objective": (chosen.get("objective") or "").strip() or f"Strengthen {m['country']}'s National System of Innovation for {sector_name} by resolving priority bottlenecks ({', '.join(highs) or 'F1-F7'}).",
        "highs": highs,
        "severe": severe,
        "items": items,
        "pathways": d.get("pathways", []),
        "regime": (d.get("multilevel") or {}).get("regime", []),
        "niche": (d.get("multilevel") or {}).get("niche", []),
        "bm_gaps": bm_gaps,
        "evidence": evidence,
        "attachments": attachments,
        "deliverables": chosen.get("deliverables") or DELIVERABLE_TEMPLATES[:5],
        "gender": chosen.get("gender_measures") or GENDER_OPTIONS[:3],
        "timeframe": chosen.get("timeframe") or "12 months (standard TA)",
    }


def generate(d, window_id):
    """Return structured sections + Markdown draft for one supported public application window."""
    if window_id not in WINDOW_BY_ID or window_id not in SUPPORTED_IDS:
        raise ValueError(f"Unsupported or out-of-scope application window: {window_id}")
    w = WINDOW_BY_ID[window_id]
    s = _diag_summary(d)
    fn_lines = [
        f"- **{f} {FUNCTIONS[f][0]}** (Priority: {d['functions'][f]['priority']}, barriers: {d['functions'][f].get('barriers', [])}): {d['functions'][f].get('notes') or 'Notes pending'}"
        for f in (s["highs"] + [x for x in s["severe"] if x not in s["highs"]])
    ] or ["- F1-F7 barrier diagnostic pending completion in Stage 1."]
    item_lines = [
        f"- **{p['id']} {p.get('name') or p.get('element')}** [{p.get('cell')}, {p.get('level')}, {p.get('status')}] -> Functions: {', '.join(p.get('functions') or [])}; Owner: {p.get('owner') or 'TBD'}"
        for p in s["items"]
    ] or ["- Stage 2 portfolio items pending selection."]
    pw_lines = [
        f"- **{pw['id']} {pw.get('name', '')}**: " + " -> ".join(f"{ph.get('name', 'Phase')} ({', '.join(ph.get('items') or [])})" for ph in pw.get("phases", []))
        for pw in s["pathways"]
    ] or ["- Stage 3 transition pathway phases pending."]
    ev_lines = [f"- **{e['id']} ({e['type']})**: {e.get('title', '')} ({e.get('url') or 'URL pending'}; accessed {e.get('accessed') or 'date pending'})" for e in s["evidence"]]
    for idx, att in enumerate(s["attachments"], 1):
        ev_lines.append(f"- **Attachment A{idx} ({att.get('category', 'Supporting file')})**: {att['filename']} (linked: {', '.join(att.get('linked_functions') or []) or 'general'})")
    if not ev_lines:
        ev_lines = ["- Attach NDC, BTR, TNA/TAP or national sector plan in Stage 0."]
    stake_lines = [f"- **{r.get('actor', 'Actor')}** ({r.get('stance', 'neutral')}): {r.get('role', '')}" for r in s["regime"]] or ["- Confirm institutional actors in Stage 1 Multilevel map."]

    sections = []
    if window_id == "ctcn_response":
        form = ctcn.generate(d)
        sections = [
            ("1. Request Header & Strategic Alignment", f"Country: {s['country']} ({s['geo_level']}: {s['geo']})\nSector: {s['sector_name']}\nClimate objective: {s['climate_objective']}\nCTCN PoW 2023-2027 alignment: {form['fields']['pow_contribution']}\nTimeframe: {s['timeframe']}"),
            ("2. Problem Statement & F1-F7 Structural Barriers", "\n".join(fn_lines) + ("\n\nGlobal Benchmark 0-1 Gaps:\n" + "\n".join("- " + g for g in s["bm_gaps"]) if s["bm_gaps"] else "")),
            ("3. Response Plan Scope: Objective, Activities & Deliverables (D1-D6)", f"Objective: {s['objective']}\n\nSelected Portfolio Activities:\n" + "\n".join(item_lines) + "\n\nEnvisaged Deliverables:\n" + "\n".join("- " + x for x in s["deliverables"])),
            ("4. Sequenced Transition Pathway & Monitoring (CTCN PMF)", "\n".join(pw_lines) + "\n\nPMF Indicators:\n" + form["fields"]["monitoring_impact"]),
            ("5. Gender, Stakeholders & Supporting Evidence", "Gender Commitments:\n" + "\n".join("- " + g for g in s["gender"]) + "\n\nStakeholders:\n" + "\n".join(stake_lines) + "\n\nEvidence & Attached Files:\n" + "\n".join(ev_lines)),
        ]
    elif window_id == "gcf_readiness":
        sections = [
            ("1. Readiness Overview & Technology-Finance Linkage", f"Country: {s['country']} | Sector: {s['sector_name']} | Climate Objective: {s['climate_objective']}\nMandate Bridge: Joint NDE-NDA readiness draft aligned with the GCF Readiness Strategy 2024-2027 (https://www.greenclimate.fund/readiness, accessed {ACCESSED}).\nOverall Readiness Objective: {s['objective']}"),
            ("2. Institutional Capacity & Systemic Gaps (Readiness Objective 1)", "Derived directly from TEC SPM 2023 F1-F7 diagnostic:\n" + "\n".join(fn_lines) + ("\n\nMethodology Benchmark Gaps:\n" + "\n".join("- " + g for g in s["bm_gaps"]) if s["bm_gaps"] else "")),
            ("3. Pipeline & Concept Note Development (Readiness Objective 2)", "Priority NSI levers to advance from diagnostic to bankable concept notes:\n" + "\n".join(item_lines)),
            ("4. Multi-Year Workplan & Country Outcome Logframe", "Phased Readiness Roadmap:\n" + "\n".join(pw_lines) + "\n\nKey Deliverables:\n" + "\n".join("- " + x for x in s["deliverables"])),
            ("5. Stakeholders, Gender & Evidence Base", "Stakeholders:\n" + "\n".join(stake_lines) + "\n\nGender:\n" + "\n".join("- " + g for g in s["gender"]) + "\n\nSources & Attached Files:\n" + "\n".join(ev_lines)),
        ]
    elif window_id == "af_afcia":
        niche_lines = [f"- **{n.get('initiative', 'Pilot')}** (Function: {n.get('function', 'F2')})" for n in s["niche"]] or ["- Identify local niche innovation pilot in Stage 1."]
        sections = [
            ("1. AFCIA Technology Concept Header (UNEP/CTCN Window)", f"Country: {s['country']} ({s['geo']}) | Sector: {s['sector_name']} | Objective: {s['climate_objective']}\nOfficial Window: Adaptation Fund Climate Innovation Accelerator (AFCIA, up to USD 250,000; https://www.ctc-n.org/adaptation-fund-climate-innovation-accelerator, accessed {ACCESSED}).\nConcept Objective: {s['objective']}"),
            ("2. Adaptation Vulnerability & Barrier Challenge", "\n".join(fn_lines)),
            ("3. Proposed Adaptation Innovation (Hardware / Software / Orgware)", "Existing Niche Innovations:\n" + "\n".join(niche_lines) + "\n\nProposed Innovation Portfolio Levers:\n" + "\n".join(item_lines)),
            ("4. Expected Adaptation Impacts, Gender & Scaling Pathway", "Scaling Pathway:\n" + "\n".join(pw_lines) + "\n\nGender & Community Co-benefits:\n" + "\n".join("- " + g for g in s["gender"])),
            ("5. Alignment with National NAP/NDC & Attached Evidence", "\n".join(ev_lines)),
        ]
    elif window_id == "gef_pif_cbit":
        sections = [
            ("1. GEF-9 / CBIT Concept Skeleton Header", f"Country: {s['country']} | Sector: {s['sector_name']} | Focus: {s['climate_objective']}\nOfficial Templates: https://www.thegef.org/projects/templates (accessed {ACCESSED}).\nConcept Objective: {s['objective']}"),
            ("2. Part II: Baseline Scenario & Structural Barriers (F1-F7)", "\n".join(fn_lines)),
            ("3. Proposed Alternative Innovation Scenario & Components", "\n".join(item_lines) + "\n\nPhased Implementation:\n" + "\n".join(pw_lines)),
            ("4. Stakeholder Engagement, Gender & Knowledge Management (F1/F7)", "Stakeholders:\n" + "\n".join(stake_lines) + "\n\nGender:\n" + "\n".join("- " + g for g in s["gender"])),
            ("5. Alignment with NDC/BTR/TNA & Supporting Files", "\n".join(ev_lines)),
        ]
    elif window_id == "eu_global_gateway":
        sections = [
            ("1. Global Gateway / Team Europe Strategic Brief", f"Partner Country: {s['country']} ({s['geo']}) | Sector: {s['sector_name']}\nReference Framework: EU Global Gateway / NDICI-Global Europe (https://international-partnerships.ec.europa.eu/policies/global-gateway_en, accessed {ACCESSED}). Illustrative discussion brief only; not an EU funding commitment.\nStrategic Objective: {s['objective']}"),
            ("2. Systemic Bottlenecks & Enabling Environment Reforms (F3/F4)", "\n".join(fn_lines)),
            ("3. Investable Portfolio & Demonstration Pipeline (JRC 3x3 Grid)", "\n".join(item_lines)),
            ("4. Transition Pathway & Blended-Finance Sequencing", "\n".join(pw_lines)),
            ("5. Institutional Partners & Verified Evidence Base", "\n".join(stake_lines) + "\n\nEvidence & Attached Files:\n" + "\n".join(ev_lines)),
        ]
    elif window_id == "gcf_sap_concept":
        sections = [
            ("1. Section A: SAP Concept Note Skeleton (Up to USD 25M)", f"Country: {s['country']} ({s['geo']}) | Sector: {s['sector_name']} | Objective: {s['climate_objective']}\nOfficial Resource: GCF Simplified Approval Process (https://www.greenclimate.fund/projects/sap/resources, accessed {ACCESSED}). Upstream Concept Skeleton ONLY; requires Accredited Entity ownership before submission.\nConcept Objective: {s['objective']}"),
            ("2. Section B: Climate Rationale & NSI Barrier Tree", "\n".join(fn_lines)),
            ("3. Section C: Proposed Components & Scaling Theory of Change", "\n".join(item_lines) + "\n\nPhased Scaling Pathway:\n" + "\n".join(pw_lines)),
            ("4. Country Ownership, Stakeholders & Gender Co-benefits", "\n".join(stake_lines) + "\n\nGender:\n" + "\n".join("- " + g for g in s["gender"])),
            ("5. Supporting National Documents & Evidence", "\n".join(ev_lines)),
        ]

    md_lines = [
        f"# {w['name']}: {s['country']} ({s['sector_name']})",
        "",
        f"> **Disclaimer:** {DISCLAIMER}",
        f"> **Tier:** {w['tier_label']} | **National Gatekeeper:** {w['gatekeeper']} | **Official Template Reference:** {w['official_url']} (accessed {ACCESSED})",
        "",
    ]
    for title, body in sections:
        md_lines.extend([f"## {title}", "", body, ""])
    md_lines.extend([
        "## Mandatory Human, Institutional & Fiduciary Gaps (Required Before Any Submission)",
        "",
        *[f"- [ ] {g}" for g in w["human_gaps"]],
        "",
    ])
    return {
        "window_id": window_id,
        "name": w["name"],
        "tier": w["tier"],
        "tier_label": w["tier_label"],
        "gatekeeper": w["gatekeeper"],
        "official_url": w["official_url"],
        "accessed": ACCESSED,
        "disclaimer": DISCLAIMER,
        "sections": [{"title": t, "body": b} for t, b in sections],
        "human_gaps": w["human_gaps"],
        "markdown": "\n".join(md_lines),
    }


def markdown(d, window_id):
    return generate(d, window_id)["markdown"]


def bundle(d):
    """Full fit matrix + pre-generated drafts for all 6 supported windows."""
    fit = assess_fit(d)
    drafts = {wid: generate(d, wid) for wid in SUPPORTED_IDS}
    return {
        "disclaimer": DISCLAIMER,
        "accessed": ACCESSED,
        "fit_matrix": fit,
        "drafts": drafts,
    }
