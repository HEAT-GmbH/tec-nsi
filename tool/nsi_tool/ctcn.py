"""Deterministic Annex 3 draft and field-level provenance; no provider calls."""
from .framework import (
    FUNCTIONS, SECTORS, SECTOR_CLIMATE_OBJECTIVE, SECTOR_POW_AREA,
    CTCN_ENABLERS, DELIVERABLE_TEMPLATES, GENDER_OPTIONS, NDA_STATUSES,
)
from . import references, context, decisions

MANUAL_URL = "https://www.ctc-n.org/sites/default/files/2026-03/AB_2026_27_18.2_CTCN%20Operating%20Manual%20for%20National%20Designated%20Entities%20%28NDEs%29.pdf"
BANNER = "Draft only; NDE must review and sign; not an official submission."
# Nested form fields are represented by dotted keys so every editable value has its own audit entry.
FIELDS = {
    "requesting_country": "Requesting country or countries",
    "request_title": "Request title",
    **{"nde." + k: "NDE: " + label for k, label in [("organization", "organisation"), ("name", "name"), ("position", "position"), ("email", "email"), ("address", "address")]},
    **{"applicant." + k: "Request applicant: " + label for k, label in [("organization", "organisation"), ("name", "contact person"), ("position", "position"), ("email", "email"), ("address", "address")]},
    "climate_objective": "Climate objective",
    "geographical_scope": "Geographical scope",
    "problem_statement": "Problem statement",
    "past_ongoing_efforts": "Past and on-going efforts",
    "technology_barriers": "Specific technology barriers",
    "pow_contribution": "Contribution to PoW 2023-2027",
    "sectors": "Sectors",
    "assistance.objective": "Requested assistance: overall objective",
    "assistance.activities": "Requested assistance: activities",
    "assistance.deliverables": "Requested assistance: deliverables",
    "timeframe": "Expected timeframe",
    "gender_cobenefits": "Anticipated gender and other co-benefits",
    "follow_up": "Anticipated follow-up activities",
    "stakeholders": "Key stakeholders and roles",
    "national_priority_alignment": "Alignment with national priorities",
    "development_process": "Request-development process",
    "background_documents": "Background documents",
    "incubator_support": "CTCN Request Incubator support",
    "gcf_readiness": "Optional readiness linkages and NDA engagement",
    "monitoring_impact": "Monitoring and impact of the assistance",
    "nde_signature.name": "NDE signature: name",
    "nde_signature.date": "NDE signature: date",
    "nde_signature.signature": "NDE signature",
}
PLACEHOLDER = "[Example data: placeholder; NDE to complete]"


def validate_overrides(values):
    if not isinstance(values, dict): return ["ctcn must be an object"]
    errors = []
    for k, v in values.items():
        if k not in FIELDS or not isinstance(v, str):
            errors.append("ctcn: unknown field or non-text value: " + str(k))
        elif (k.startswith("nde.") or k.startswith("applicant.")) and v != PLACEHOLDER:
            errors.append("ctcn: contact fields must remain Example data placeholders")
        elif k.startswith("nde_signature.") and v:
            errors.append("ctcn: NDE signature block must remain empty")
        elif k == "request_title" and len(v) > 200:
            errors.append("ctcn: request title must not exceed 200 characters")
    return errors


def generate(d):
    fields = {k: PLACEHOLDER for k in FIELDS}
    sources = {k: [] for k in FIELDS}
    def setfield(k, value, refs):
        fields[k], sources[k] = value, refs
    m = d["meta"]
    sector = SECTORS[m["sector"]][0]
    setfield("requesting_country", m["country"], ["meta.country"])
    setfield("request_title", ("Strengthening innovation capacity for " + sector)[:200], ["meta.sector"])
    setfield("sectors", sector, ["meta.sector"])
    level = d.get("geo_level", "national")
    scope = "National: " + m["country"] if level == "national" else "Sub-national (" + level + "): " + d.get("geo_name", "") + ", " + m["country"]
    if d.get("parent_project_id"): scope += "; parent assessment: " + d["parent_project_id"]
    setfield("geographical_scope", scope, ["geo_level", "geo_name", "meta.country", "parent_project_id"])
    highs = [f for f, v in d["functions"].items() if v["priority"] == "High"]
    setfield("problem_statement", "Draft diagnostic priorities: " + ("; ".join(f + " " + FUNCTIONS[f][0] for f in highs) or "not yet selected"), ["functions." + f for f in highs])
    barriers = [f + " " + FUNCTIONS[f][0] + ": " + v.get("notes", "") + " (scores: " + str(v.get("barriers", [])) + ")" for f, v in d["functions"].items() if v.get("barriers")]
    setfield("technology_barriers", "\n".join(barriers) or "[Assess technology barriers]", ["functions." + f for f, v in d["functions"].items() if v.get("barriers")])
    existing = [i for i in d["portfolio"] if i["status"] == "existing"]
    proposed = [i for i in d["portfolio"] if i["status"] == "proposed"]
    describe = lambda items: "\n".join(i["id"] + " (" + (i.get("name") or i["element"]) + ")" for i in items)
    setfield("past_ongoing_efforts", describe(existing) or "[Confirm existing efforts and avoid duplication]", ["portfolio." + i["id"] for i in existing])
    setfield("assistance.activities", describe(proposed) or "[Select assistance activities]", ["portfolio." + i["id"] for i in proposed])
    setfield("stakeholders", "\n".join(i.get("actor", "") + ": " + i.get("role", "") for i in d["multilevel"]["regime"]) or "[Confirm stakeholders and roles]", ["multilevel.regime"])
    evidence = [e for e in d.get("evidence", []) if e.get("title") != "Local context"]
    attachments = [a for a in d.get("attachments", []) if isinstance(a, dict) and a.get("filename")]
    bg_parts = [f"{e['id']} ({e['type']}: {e.get('title', '')}): {e.get('excerpt', '')}\nSource: {e.get('url', '[URL required]')}; accessed {e.get('accessed', '[date required]')}" for e in evidence]
    for idx, att in enumerate(attachments, 1):
        fns_str = ", ".join(att.get("linked_functions") or []) or "general"
        bg_parts.append(f"Attachment A{idx} [{att.get('category', 'Supporting file')}]: {att['filename']} (linked: {fns_str}). {att.get('summary') or att.get('excerpt', '')[:240]}")
    setfield("background_documents", "\n".join(bg_parts) or "[Attach background documents]", [e["id"] for e in evidence] + [f"attachments.A{i}" for i in range(1, len(attachments) + 1)])
    national = [e for e in evidence if e["type"] in ("NDC", "LT-LEDS", "TNA", "BTR", "NAP")]
    setfield("national_priority_alignment", "\n".join(e["id"] + ": " + e.get("excerpt", "") for e in national) or "[NDE to verify NDC/TNA/national-priority alignment; no national target inferred]", [e["id"] for e in national])
    paths = d.get("pathways", [])
    setfield("follow_up", "\n".join(p["id"] + " " + p.get("name", "") + ": " + " → ".join(ph.get("name", "") for ph in p["phases"]) for p in paths) or "[Agree ownership, monitoring, financing and next steps]", ["pathways." + p["id"] for p in paths])
    decision = decisions.skeleton(d)
    chosen = d.get("ctcn_decisions", {})
    clim_obj = (chosen.get("climate_objective") or "").strip() or SECTOR_CLIMATE_OBJECTIVE.get(m["sector"], "Cross-cutting (Mitigation and Adaptation)")
    setfield("climate_objective", clim_obj + " (pre-filled from sector; NDE to confirm)", ["ctcn_decisions.climate_objective"] if chosen.get("climate_objective") else ["meta.sector"])
    pow_area = (chosen.get("pow_area") or "").strip() or SECTOR_POW_AREA.get(m["sector"], "National Systems of Innovation")
    enablers = chosen.get("enablers") or [CTCN_ENABLERS[0]]
    if m["sector"] == "urban_mobility_sump" and not chosen.get("pow_area"):
        setfield("sectors", "Transport; Infrastructure and Urban planning", ["meta.sector"])
        setfield("pow_contribution", "Sustainable Mobility transformation area; National Systems of Innovation enabler. Proposed link: municipal learning, coordination and implementation capacity; NDE to validate.", ["meta.sector", "functions"])
    else:
        setfield("pow_contribution", f"{pow_area} transformation area; Enabler(s): {', '.join(enablers)}. Linked to TEC SPM 2023 functions ({', '.join(highs) or 'F1-F7'}); NDE to validate.", ["ctcn_decisions.pow_area"] if chosen.get("pow_area") else ["meta.sector", "functions"])
    setfield("assistance.objective", chosen.get("objective", "").strip() or "[Decision required: agree the technical-assistance objective]", decision["field_links"].get("assistance.objective", []))
    selected = [i for i in d["portfolio"] if i["id"] in chosen.get("portfolio_ids", [])]
    ta_mods = chosen.get("ta_modalities") or []
    act_lines = []
    if ta_mods:
        act_lines.append("Assistance modalities: " + "; ".join(ta_mods))
    if selected:
        act_lines.append(describe(selected))
    setfield("assistance.activities", "\n".join(act_lines) or "[Decision required: select Catalyst actions for this request]", decision["field_links"].get("assistance.activities", []))
    delivs = chosen.get("deliverables") or DELIVERABLE_TEMPLATES[:4]
    setfield("assistance.deliverables", "\n".join(delivs), ["ctcn_decisions.deliverables"] if chosen.get("deliverables") else ["pathways"])
    tf = (chosen.get("timeframe") or "").strip() or "12 months (standard TA)"
    setfield("timeframe", tf, ["ctcn_decisions.timeframe"] if chosen.get("timeframe") else ["pathways"])
    genders = chosen.get("gender_measures") or GENDER_OPTIONS[:2]
    setfield("gender_cobenefits", "Gender and inclusiveness commitments (NDE to confirm):\n" + "\n".join("- " + g for g in genders), ["ctcn_decisions.gender_measures"] if chosen.get("gender_measures") else ["multilevel.regime"])
    ws = d.get("workshops") or {}
    groups_scored = sorted({g for v in d["functions"].values() for g in (v.get("group_scores") or {})})
    dev_parts = [f"Prepared via UNFCCC TEC SPM 2023 & EC JRC NSI Accelerator diagnostic ({m['country']}, {sector})."]
    if groups_scored:
        dev_parts.append(f"Stakeholder groups scored: {', '.join(groups_scored)}.")
    if ws.get("ws1"):
        dev_parts.append(f"Workshop 1 snapshot frozen: {ws['ws1'].get('frozen_at', 'recorded')}.")
    if ws.get("ws2"):
        dev_parts.append(f"Workshop 2 snapshot frozen: {ws['ws2'].get('frozen_at', 'recorded')}.")
    setfield("development_process", " ".join(dev_parts), ["workshops", "functions"])
    inc_need = chosen.get("incubator_needed")
    if inc_need is None:
        inc_need = (d.get("maturity") or {}).get("system") == "emergence"
    setfield("incubator_support", "Requested: CTCN Request Incubator scoping support recommended for early-stage design (NDE to confirm)." if inc_need else "Not requested at this stage (diagnostic and prioritized levers already drafted; NDE to confirm).", ["ctcn_decisions.incubator_needed"] if "incubator_needed" in chosen else ["maturity.system"])
    nda_status = (chosen.get("nda_coordination") or "").strip() or NDA_STATUSES[1]
    setfield("gcf_readiness", f"Readiness and NDA coordination status: {nda_status}. See Readiness Programme overview: https://www.greenclimate.fund/readiness (accessed 2026-12-05). No funding commitment implied.", ["ctcn_decisions.nda_coordination"] if chosen.get("nda_coordination") else ["meta.country"])
    pmf_lines = [
        f"- Output 1 (CTCN PMF): Policies, roadmaps or regulatory frameworks supported for {', '.join(highs) or 'priority functions'}.",
        f"- Output 2 (CTCN PMF): {len(selected or proposed)} innovation portfolio lever(s) advanced across NSI functions.",
        "- Output 3 (CTCN PMF): National stakeholders trained (gender-disaggregated: female / male).",
        f"- Outcome (CTCN PMF): Anticipated {'climate resilience beneficiaries' if clim_obj == 'Adaptation' else 'GHG reduction (tCO2e/yr) and climate finance unlocked'} (to be quantified during Response Plan).",
    ]
    setfield("monitoring_impact", "\n".join(pmf_lines), ["functions", "portfolio"])
    audit = []
    overrides = d.get("ctcn", {})
    for k in FIELDS:
        origin = "diagnostic" if sources[k] else "placeholder"
        if k in overrides:
            fields[k], sources[k], origin = overrides[k], ["ctcn." + k], "manual edit; not independently verified"
        if k.startswith("nde_signature."):
            fields[k], sources[k], origin = "", [], "intentionally empty"
        if k in ("problem_statement", "technology_barriers") and d.get("sump_gaps"):
            fields[k] += ("\nSUMP coverage gaps" if m["sector"] == "urban_mobility_sump" else "\nIndustry coverage gaps") + " (Example data / editable assumptions):\n" + "\n".join(x["text"] + " [" + ", ".join(x["functions"]) + "]" for x in d["sump_gaps"])
            sources[k] = sources[k] + ["sump_gaps"]
        if k in ("problem_statement", "technology_barriers") and chosen.get("gap_indexes"):
            selected_gaps = [d["sump_gaps"][i]["text"] for i in chosen["gap_indexes"]]
            fields[k] = "Decision focus (draft):\n" + "\n".join(selected_gaps) + "\n\nDiagnostic context:\n" + fields[k]
            sources[k] += decision["field_links"][k]
        if k == "background_documents":
            fields[k] += "\nMethodological references (not country evidence):\n" + references.method_text()
            sources[k] = sources[k] + [r["id"] for r in references.METHODS]
        audit.append({"field": k, "sources": sources[k], "origin": origin, "decision_sources": decision["field_links"].get(k, []), "decision_active": k in decision["field_links"]})
    return {"banner": BANNER, "illustrative": m.get("illustrative", False), "manual_url": MANUAL_URL,
            "decision_skeleton": decision, "citation_date": "2026-10-28", "workshop_input": references.WORKSHOP_INPUT, "methodology": references.METHODS, "fields": fields, "labels": FIELDS, "audit": audit}


def markdown(d):
    form = generate(d)
    out = ["# CTCN technical-assistance request: editable draft", "", "> " + BANNER, "",
           "NDE-signed Request Submission Form per CTCN Operating Manual for NDEs (2026), Annex 3.",
           "Source: " + MANUAL_URL + " (accessed 2026-10-28).", ""]
    if form["illustrative"]: out += ["> **Example data**: illustrative diagnostic, scores and proposed actions; not NDE-validated.", ""]
    for k, label in FIELDS.items():
        out += ["## " + label, "", form["fields"][k], ""]
    return "\n".join(out) + "\n"
