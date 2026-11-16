"""Deterministic Annex 3 draft and field-level provenance; no provider calls."""
from .framework import FUNCTIONS, SECTORS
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
    setfield("background_documents", "\n".join(f"{e['id']} ({e['type']}: {e.get('title', '')}): {e.get('excerpt', '')}\nSource: {e.get('url', '[URL required]')}; accessed {e.get('accessed', '[date required]')}" for e in evidence) or "[Attach background documents]", [e["id"] for e in evidence])
    national = [e for e in evidence if e["type"] in ("NDC", "LT-LEDS", "TNA")]
    setfield("national_priority_alignment", "\n".join(e["id"] + ": " + e.get("excerpt", "") for e in national) or "[NDE to verify NDC/TNA/national-priority alignment; no national target inferred]", [e["id"] for e in national])
    paths = d.get("pathways", [])
    setfield("follow_up", "\n".join(p["id"] + " " + p.get("name", "") + ": " + " → ".join(ph.get("name", "") for ph in p["phases"]) for p in paths) or "[Agree ownership, monitoring, financing and next steps]", ["pathways." + p["id"] for p in paths])
    if m["sector"] == "urban_mobility_sump":
        setfield("sectors", "Transport; Infrastructure and Urban planning", ["meta.sector"])
        setfield("pow_contribution", "Sustainable Mobility transformation area; National Systems of Innovation enabler. Proposed link: municipal learning, coordination and implementation capacity; NDE to validate.", ["meta.sector", "functions"])
    else:
        setfield("pow_contribution", "[Select relevant transformation area]; National Systems of Innovation enabler: NDE to validate.", ["meta.sector", "functions"])
    decision = decisions.skeleton(d)
    chosen = d.get("ctcn_decisions", {})
    setfield("assistance.objective", chosen.get("objective", "").strip() or "[Decision required: agree the technical-assistance objective]", decision["field_links"].get("assistance.objective", []))
    selected = [i for i in d["portfolio"] if i["id"] in chosen.get("portfolio_ids", [])]
    setfield("assistance.activities", describe(selected) or "[Decision required: select Catalyst actions for this request]", decision["field_links"].get("assistance.activities", []))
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
