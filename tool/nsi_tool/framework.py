LEGACY_FUNCTIONS = {
 "F1": ("Knowledge development", ["Public R&D or testing capacity exists for the technology",
        "Local data on resource/performance is available", "Universities run relevant programmes"]),
 "F2": ("Knowledge diffusion & networks", ["Industry-research-government platforms exist",
        "Regional/international partnerships are active", "Demonstration results are shared openly"]),
 "F3": ("Market formation", ["Tariffs/procurement create demand", "Standards & certification exist",
        "Grid/market rules allow new entrants"]),
 "F4": ("Entrepreneurial experimentation", ["Local firms install/service the technology",
        "Pilots or sandboxes exist", "Start-up support targets this sector"]),
 "F5": ("Guidance of the search", ["NDC/LT-LEDS set sector targets", "A technology roadmap or TNA/TAP exists",
        "Policy is stable and predictable"]),
 "F6": ("Resource mobilisation", ["Affordable finance is accessible", "Skilled workforce is available",
        "Enabling infrastructure exists"]),
 "F7": ("Legitimacy & overcoming resistance", ["Public acceptance is high",
        "Incumbent interests do not block change", "Champions exist in government"]),
}
PORTFOLIO = ["Knowledge","Funding & resources","Collective agency","Coordination","Experimentation",
             "Cross-fertilisation","Synergies","Intermediation","Skills & training"]
# function -> portfolio levers most relevant
LEVERS = {"F1":["Knowledge","Skills & training"],"F2":["Cross-fertilisation","Intermediation","Synergies"],
 "F3":["Coordination","Funding & resources"],"F4":["Experimentation","Intermediation"],
 "F5":["Coordination","Collective agency"],"F6":["Funding & resources","Skills & training"],
 "F7":["Collective agency","Synergies"]}
INSTRUMENTS = {"F1":"Programme: applied R&D and data collection","F2":"Service: innovation platform / cluster",
 "F3":"Instrument: tariff, auction or procurement scheme + standards","F4":"Project: pilot / regulatory sandbox",
 "F5":"Strategy: sector technology roadmap linked to NDC","F6":"Investment: blended-finance facility + skills programme",
 "F7":"Process: stakeholder dialogue & champion network"}
# TEC SPM (2023): identifiers are semantic, not interchangeable with v1/v2.
FUNCTION_FRAMEWORK = "tec-spm-2023"
FUNCTIONS = {
 "F1": ("Knowledge development and diffusion", LEGACY_FUNCTIONS["F1"][1]),
 "F2": ("Entrepreneurial experimentation", LEGACY_FUNCTIONS["F4"][1]),
 "F3": LEGACY_FUNCTIONS["F3"],
 "F4": ("Influence on the direction of search", LEGACY_FUNCTIONS["F5"][1]),
 "F5": ("Resource mobilization", LEGACY_FUNCTIONS["F6"][1]),
 "F6": ("Legitimation", LEGACY_FUNCTIONS["F7"][1]),
 "F7": ("Development of positive externalities", ["Shared infrastructure benefits multiple innovators",
        "Supplier and service clusters support new entrants", "Learning spillovers benefit actors beyond individual projects"]),
}
LEGACY_FUNCTION_MAP = {"F1": "F1", "F2": "F1", "F3": "F3", "F4": "F2", "F5": "F4", "F6": "F5", "F7": "F6"}
_old_levers, _old_instruments = LEVERS.copy(), INSTRUMENTS.copy()
for old, new in LEGACY_FUNCTION_MAP.items():
    if old != "F2":
        LEVERS[new], INSTRUMENTS[new] = _old_levers[old], _old_instruments[old]
LEVERS["F1"] += ["Intermediation"]
LEVERS["F7"] = ["Cross-fertilisation", "Synergies", "Intermediation"]
INSTRUMENTS["F7"] = "Programme: shared infrastructure and supplier learning networks"
SECTORS = {
 "water_resilience":("Water resilience (CLIMTEC entry point)","Links climate adaptation with industry, economic development, water-energy-food nexus and infrastructure; anchoring topic for UNFCCC TEC and EC JRC CLIMTEC pilots."),
 "urban_mobility_sump":("Municipal SUMP / sustainable urban mobility", "Links municipal mobility planning, public transport, walking and cycling to climate objectives."),
 "energy_storage":("Energy storage (solar PV & battery)","Enables variable renewables and access; high replication in LDCs/SIDS."),
 "agri_water":("Agriculture & water","Core to adaptation and food security; large share of NDC adaptation needs."),
 "buildings":("Buildings & infrastructure","Long-lived assets; lock-in avoidance; resilience co-benefits."),
 "industry":("Low-carbon industry / mining","Hard-to-abate industry and mining value chains; clean energy, hydrogen, water-energy nexus and just transition: Example framing only."),
 "ews":("Early warning systems","Early Warnings for All; high benefit-cost for vulnerable countries."),
 "transport":("Transport","Fast-growing emissions; e-mobility and public transport leapfrogging."),
}
# JRC Horizon Scanning Water Resilience poster (doi:10.2760/2797889, 2026) mapped to TEC SPM 2023 F1-F7.
WATER_RESILIENCE_STEEP = {
 "source": "EC JRC Horizon Scanning poster 1/3: Water Resilience (Matti et al., 2026, doi:10.2760/2797889)",
 "factors": [
  {"dim": "Social", "name": "Digital-water skills deficit", "functions": ["F5", "F1"], "note": "Targeted upskilling is a prerequisite for uptake of resilient digital water tools."},
  {"dim": "Social", "name": "Uneven awareness and knowledge diffusion", "functions": ["F1", "F6"], "note": "Local actors often lack visibility on integrated approaches and available funding."},
  {"dim": "Social", "name": "Local utility and municipal coordination", "functions": ["F4", "F7"], "note": "Overlapping mandates between municipalities and utilities slow scaling of pilots."},
  {"dim": "Technological", "name": "Integrated data platforms", "functions": ["F1", "F7"], "note": "Federated data spaces and satellite observations require shared standards and trust."},
  {"dim": "Technological", "name": "Pollution-control and resource-recovery tech", "functions": ["F2", "F3"], "note": "Biotechnologies and recovery tools face maturity and regulatory hurdles."},
  {"dim": "Technological", "name": "Innovation hubs and water-energy-food nexus", "functions": ["F2", "F7"], "note": "Existing hubs accelerate proof-of-concept but struggle to cross into commercial deployment."},
  {"dim": "Environmental", "name": "Water resources and climate stressors", "functions": ["F4"], "note": "Declining groundwater, sea-level rise and extreme events create compound cross-sector risks."},
  {"dim": "Environmental", "name": "Nature-based solutions (NbS)", "functions": ["F2", "F6"], "note": "Multiple co-benefits exist, but site specificity, land fragmentation and uncertain long-term funding limit scaling."},
  {"dim": "Environmental", "name": "Micro- and nano-plastics pollution", "functions": ["F1", "F4"], "note": "Growing detection raises public health and monitoring requirements."},
  {"dim": "Economic", "name": "Financing gaps and valley of death", "functions": ["F5", "F3"], "note": "Mid-TRL innovations remain stranded between research and market without de-risking instruments."},
  {"dim": "Economic", "name": "Ageing infrastructure and tariff costs", "functions": ["F5", "F3"], "note": "Legacy O&M costs divert budgets from smart upgrades while tariffs lag scarcity costs."},
  {"dim": "Economic", "name": "Emerging business models and market fragmentation", "functions": ["F3", "F2"], "note": "Outcome-based models show promise, but fragmented markets raise transaction costs."},
  {"dim": "Political", "name": "Regulatory lag", "functions": ["F4", "F6"], "note": "Technological change outpaces policy frameworks, deterring private investment."},
  {"dim": "Political", "name": "Cross-border and basin governance", "functions": ["F4", "F7"], "note": "Fragmented basin governance impedes coordinated resilience targets."},
  {"dim": "Political", "name": "Data governance and cybersecurity", "functions": ["F6", "F1"], "note": "Unaligned rules on data ownership, privacy and cyber risk reduce trust in shared platforms."},
 ],
 "narratives": [
  "Human centricity: embed equity, affordability and citizen participation alongside efficiency.",
  "Sustainability: pair nature-based solutions and circularity with governance and awareness.",
  "Resilience: combine adaptive governance, digital monitoring and long-term operational capacity.",
 ],
}
MAX_HIGH = 2

# --- Web app vocabulary (single source of truth). Unconfirmed vocab is flagged provisional=True
# until the JRC confirms it (see docs/design-debate/05-AGREED-SPEC.md, "Still open" #2).
SCHEMA_VERSION = 2
PRIORITIES = ["High", "Medium", "Low"]
STATUSES = ["draft", "ws1", "ws2", "reviewed"]
CANDIDATE_COUNTRIES = ["Chile", "Uruguay", "South Africa", "North Macedonia", "Montenegro"]
PORTFOLIO_TAGS = ["Directionality", "Governance", "Resources", "Activities", "SUMP"]
EVIDENCE_TYPES = ["actor", "activity", "risk", "gap", "NDC", "LT-LEDS", "TNA", "BTR", "other"]
STAKEHOLDER_GROUPS = ["government", "industry", "academia", "civil_society"]  # custom keys allowed
# 3x3 portfolio composition grid (JRC TEC33 slide 14). Rows are unlabelled in the deck.
PORTFOLIO_GRID = {"provisional": True, "row_labels": None,
                  "rows": [["Instruments", "Strategies", "Programmes"],
                           ["Investment", "Action plans", "Projects"],
                           ["Processes", "Intermediation", "Services"]]}
GRID_CELLS = [c for row in PORTFOLIO_GRID["rows"] for c in row]
GRID_ROW = {c: i for i, row in enumerate(PORTFOLIO_GRID["rows"]) for c in row}
LEVELS = {"provisional": False, "values": {
    "landscape": "Exogenous trends: climate, geopolitics, macro-economy, demography",
    "regime": "Incumbent rules, actors and infrastructure of the sector",
    "niche": "Protected spaces where novel technologies and practices emerge"}}
STANCES = ["supportive", "neutral", "resistant"]
ITEM_STATUSES = ["existing", "proposed"]
MATURITY = {"provisional": True, "phases": {
    "emergence": "Few actors, pilots, weak networks; knowledge and experimentation dominate",
    "acceleration": "Growing market and actor base; standards, finance and scaling dominate",
    "stabilisation": "Mainstream; embedding, regime change and phase-out of incumbents dominate"}}
# Shock scenarios: an item is weakened if it is explicitly tagged with the scenario in `shocks`,
# or its element/grid cell is in the scenario's affinity lists below.
SCENARIOS = {
 "finance_shock": {"name": "Finance / fiscal shock", "provisional": True,
    "elements": ["Funding & resources"], "cells": ["Investment"],
    "description": "Public budgets cut, cost of capital rises, blended finance dries up."},
 "policy_reversal": {"name": "Policy reversal / incumbent pushback", "provisional": True,
    "elements": ["Coordination"], "cells": ["Instruments", "Strategies"],
    "description": "Change of government or incumbent lobbying rolls back targets and instruments."},
 "supply_chain": {"name": "Supply-chain disruption", "provisional": True,
    "elements": [], "cells": ["Projects"],
    "description": "Import delays and price spikes for components stall deployment projects."},
 "champion_loss": {"name": "Loss of champion / donor exit", "provisional": True,
    "elements": ["Collective agency", "Intermediation"], "cells": ["Processes", "Intermediation", "Programmes"],
    "description": "Key minister, agency head or donor programme leaves; convening capacity is lost."},
 "tech_cost_drop": {"name": "Technology cost drop", "provisional": True,
    "elements": [], "cells": ["Instruments"],
    "description": "Rapid cost decline leaves tariff/subsidy designs mis-calibrated and in need of redesign."},
 "climate_extreme": {"name": "Extreme climate event", "provisional": True,
    "elements": [], "cells": ["Projects", "Investment"],
    "description": "Flood, drought or storm damages physical assets and diverts public resources."},
}
# Practitioner toolkit content: stage guides, workshop agendas and facilitation prompts.
STAGES = [
 {"id": 0, "name": "Evidence pack", "who": "NDE + national consultant",
  "guide": ["Select country and sector; read the sector rationale.",
            "Collect excerpts from the NDC, LT-LEDS, TNA/TAP and BTR and give each an evidence ID.",
            "Draft F1-F7 priorities (max 2 High) and barrier scores, citing evidence IDs."],
  "agenda": [], "prompts": ["Which NDC target does this sector serve?", "What evidence is missing or outdated?"]},
 {"id": 1, "name": "Workshop 1 - sensemaking", "who": "All stakeholder groups",
  "guide": ["Walk through one function per screen (projector mode).",
            "Each stakeholder group scores priorities and barriers separately.",
            "Discuss the divergence view: where do groups disagree and why?",
            "Place trends, regime actors and niche initiatives on the multilevel map.",
            "Agree a maturity phase for the system and for each function, then freeze WS1."],
  "agenda": ["09:00 Welcome, purpose, country ownership", "09:30 Evidence pack walk-through",
             "10:15 Function scoring by stakeholder group", "12:00 Lunch", "13:00 Divergence discussion",
             "14:30 Multilevel map: landscape, regime, niche", "15:30 Maturity phase", "16:15 Freeze WS1, next steps"],
  "prompts": ["What would have to be true for this function to stop being a barrier?",
              "Who benefits from the current regime, and who would resist change?",
              "Which niche initiatives already show what could work?"]},
 {"id": 2, "name": "Portfolio and stress-test", "who": "NDE + facilitators (between workshops)",
  "guide": ["Map existing and proposed interventions onto the 9 elements and the 3x3 grid.",
            "Run the deterministic stress test (coverage, single-instrument trap, maturity fit, balance, shocks).",
            "Optionally ask the AI layer for challenges; accept only cited drafts you agree with."],
  "agenda": [], "prompts": ["Is every High function covered by more than one kind of instrument?",
                            "Which items fail under several shocks?"]},
 {"id": 3, "name": "Workshop 2 - co-creation", "who": "All stakeholder groups",
  "guide": ["Review stress-test results live and refine the portfolio.",
            "Build 1-2 transition pathways from portfolio items, phase by phase.",
            "Record in the learning log what changed since WS1 and why, then freeze WS2."],
  "agenda": ["09:00 Recap WS1 and stress-test findings", "10:00 Portfolio refinement in groups",
             "12:00 Lunch", "13:00 Pathway board", "15:00 Learning log: what changed and why", "16:00 Freeze WS2"],
  "prompts": ["What is the first step that is feasible within 12 months?",
              "Which shock would break this pathway, and what is the fallback?"]},
 {"id": 4, "name": "Validation", "who": "NDE",
  "guide": ["Check that the validation list is empty.", "Record internal review; status moves to reviewed. This is not NDE sign-off.",
            "Export the country report, NSI map and the editable CTCN technical-assistance draft."],
  "agenda": [], "prompts": ["Does the plan reflect national priorities rather than external advice?"]},
]
