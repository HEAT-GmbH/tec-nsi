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
GOAL_PROFILES = {
    "balanced": {
        "name": "Balanced NSI & CLIMTEC Roadmap (default)",
        "description": "Balances severe barrier closure, shock resilience, multi-function leverage and workshop readiness.",
        "weights": {"barrier": 3.5, "resilience": 2.5, "leverage": 2.0, "readiness": 2.0},
        "boost_functions": [],
    },
    "ctcn_ta": {
        "name": "CTCN Technical Assistance Request",
        "description": "Prioritizes severe-barrier proposed levers with clear national owners, evidence links and Annex 3 bankability.",
        "weights": {"barrier": 4.0, "resilience": 1.5, "leverage": 1.5, "readiness": 3.0},
        "boost_functions": ["F1", "F2", "F4"],
    },
    "ndc_investment": {
        "name": "NDC 3.0 / NAP Blended Finance Pipeline",
        "description": "Prioritizes shock-resilient investment, market formation (F3) and resource mobilization (F5) levers.",
        "weights": {"barrier": 3.0, "resilience": 3.5, "leverage": 2.0, "readiness": 1.5},
        "boost_functions": ["F3", "F5"],
    },
    "basin_governance": {
        "name": "Basin / Sector Governance & Institutional Reform",
        "description": "Prioritizes direction of search (F4), legitimation (F6), coordination and resistant-actor alignment.",
        "weights": {"barrier": 3.5, "resilience": 2.0, "leverage": 3.0, "readiness": 1.5},
        "boost_functions": ["F4", "F6", "F7"],
    },
}
BENCHMARK_LEVELS = [
    ("not_started", "0 - Not started (gap)"),
    ("early", "1 - Early / ad-hoc (needs structure)"),
    ("developing", "2 - In place (needs scaling or enforcement)"),
    ("established", "3 - Established (meets global benchmark)"),
]
METHODOLOGY_BENCHMARKS = {
    "urban_mobility_sump": {
        "title": "Global SUMP Methodology Benchmark (ELTIS 2nd Ed. & MobiliseYourCity)",
        "source": "ELTIS Guidelines for Developing and Implementing a Sustainable Urban Mobility Plan (2nd Ed.) & MobiliseYourCity Global SUMP Framework",
        "url": "https://urban-mobility-observatory.transport.ec.europa.eu/sustainable-urban-mobility-plans/sump-guidelines-and-topic-guides_en",
        "explainer": "Benchmark your city or national mobility system directly against the 8 globally accepted SUMP principles and 4 cycle phases before scoring TIS barriers.",
        "criteria": [
            {"id": "SUMP-1", "phase": "Phase 1: Preparation & Analysis", "name": "Functional urban area & institutional governance", "plain": "Do city, metropolitan and national transport bodies coordinate across commuter boundaries rather than isolated jurisdictions?", "functions": ["F4", "F7"]},
            {"id": "SUMP-2", "phase": "Phase 1: Preparation & Analysis", "name": "Evidence-based mobility & emissions baseline", "plain": "Are modal split, congestion, road safety and GHG data measured reliably enough to guide investment?", "functions": ["F1"]},
            {"id": "SUMP-3", "phase": "Phase 2: Strategy Development", "name": "Long-term vision & measurable modal-shift targets", "plain": "Does a shared 10-15 year vision set concrete targets for public transport, walking, cycling and zero-emission fleets?", "functions": ["F4"]},
            {"id": "SUMP-4", "phase": "Phase 2: Strategy Development", "name": "Citizen & stakeholder co-creation", "plain": "Are residents, operators, businesses and vulnerable groups actively involved early so measures gain public legitimacy?", "functions": ["F6"]},
            {"id": "SUMP-5", "phase": "Phase 3: Measure Planning", "name": "Integrated multimodal measure package (push + pull)", "plain": "Does the plan pair better public transit and cycling ('pull') with parking, pricing or low-emission rules ('push')?", "functions": ["F2", "F3"]},
            {"id": "SUMP-6", "phase": "Phase 3: Measure Planning", "name": "Dedicated financing, procurement & institutional owners", "plain": "Are budgets, green procurement standards and responsible delivery agencies assigned for every priority action?", "functions": ["F5", "F3"]},
            {"id": "SUMP-7", "phase": "Phase 4: Implementation & Monitoring", "name": "KPI monitoring, evaluation & adaptive learning", "plain": "Are implementation indicators tracked annually so the municipality adjusts measures when results lag?", "functions": ["F1", "F7"]},
        ],
    },
    "water_resilience": {
        "title": "Global Water Resilience Benchmark (UN-Water IWRM SDG 6.5.1 & EC JRC Water Resilience)",
        "source": "UN-Water Integrated Water Resources Management (SDG 6.5.1), OECD Water Governance Principles & EC JRC Water Resilience Horizon Scanning (doi:10.2760/2797889)",
        "url": "https://doi.org/10.2760/2797889",
        "explainer": "Benchmark your national or basin water system against the 4 global IWRM pillars plus JRC digital, nature-based and tariff resilience standards.",
        "criteria": [
            {"id": "WR-1", "phase": "Pillar 1: Enabling Environment", "name": "Climate-resilient water law & basin adaptation plan", "plain": "Do national water laws and climate plans legally mandate drought, flood and ecological-flow targets across basins?", "functions": ["F4"]},
            {"id": "WR-2", "phase": "Pillar 2: Institutions & Governance", "name": "Coordinated basin councils & municipal utilities", "plain": "Do national regulators, basin councils and local utilities share clear roles without overlapping mandates?", "functions": ["F4", "F6", "F7"]},
            {"id": "WR-3", "phase": "Pillar 3: Data & Digital Tools", "name": "Integrated hydrological monitoring & open data platform", "plain": "Are groundwater, river flows and utility leakage monitored digitally with shared standards and cybersecurity?", "functions": ["F1", "F7"]},
            {"id": "WR-4", "phase": "Pillar 3: Technology & Pilots", "name": "Utility testbeds for leak reduction, reuse & NbS", "plain": "Can local utilities and startups test AI leak detection, water reuse and nature-based solutions in real basins?", "functions": ["F2"]},
            {"id": "WR-5", "phase": "Pillar 4: Markets & Tariffs", "name": "Scarcity-aligned tariffs & outcome-based procurement", "plain": "Do water tariffs and procurement rules reward leakage reduction and efficiency while protecting vulnerable households?", "functions": ["F3", "F6"]},
            {"id": "WR-6", "phase": "Pillar 4: Financing & Skills", "name": "Blended de-risking finance & digital-water workforce", "plain": "Is affordable mid-TRL capital available alongside trained municipal engineers to operate resilient water systems?", "functions": ["F5"]},
        ],
    },
    "energy_storage": {
        "title": "Global Grid & Energy Storage Readiness Benchmark (IEA / IRENA)",
        "source": "IEA Grid-Scale Storage & IRENA Electricity Storage Valuation Framework",
        "url": "https://www.irena.org/Publications",
        "explainer": "Benchmark national storage readiness across grid rules, tariff signals, safety codes and domestic O&M capacity.",
        "criteria": [
            {"id": "ES-1", "phase": "Planning", "name": "Integrated grid & flexibility roadmap", "plain": "Does the national energy plan quantify storage capacity needed for variable renewables?", "functions": ["F4", "F1"]},
            {"id": "ES-2", "phase": "Market Rules", "name": "Ancillary-service tariffs & double-charging removal", "plain": "Can storage earn revenue for grid stability without paying double grid fees?", "functions": ["F3"]},
            {"id": "ES-3", "phase": "Pilots & Safety", "name": "Standards, fire-safety codes & local demonstration", "plain": "Are technical standards and local utility/commercial pilots operating safely?", "functions": ["F2", "F6"]},
            {"id": "ES-4", "phase": "Finance & Skills", "name": "Concessional finance & certified installers", "plain": "Are long-tenor loans and trained local technicians available for deployment?", "functions": ["F5", "F7"]},
        ],
    },
    "industry": {
        "title": "Global Low-Carbon Industry & Mining Transition Benchmark (UNIDO / JRC POINT)",
        "source": "EC JRC POINT Guidelines (JRC135826) & UNIDO Industrial Decarbonization Framework",
        "url": "https://publications.jrc.ec.europa.eu/repository/bitstream/JRC135826/JRC135826_01.pdf",
        "explainer": "Benchmark industrial value-chain readiness on clean energy/water supply, demonstration pilots, standards and just transition.",
        "criteria": [
            {"id": "IND-1", "phase": "Direction", "name": "Sector decarbonization roadmap & green standards", "plain": "Do clear benchmarks and procurement rules reward low-carbon industrial products?", "functions": ["F4", "F3"]},
            {"id": "IND-2", "phase": "Experimentation", "name": "Industrial demonstration & shared cluster hubs", "plain": "Are clean heat, hydrogen, water reuse or circular pilots running with local suppliers?", "functions": ["F2", "F7"]},
            {"id": "IND-3", "phase": "Resources & Just Transition", "name": "De-risking capital & regional workforce transition", "plain": "Are capital grants/loans and community skills programmes in place for affected regions?", "functions": ["F5", "F6"]},
        ],
    },
    "ews": {
        "title": "Global Early Warning Systems Benchmark (WMO / UNDRR EW4All 4 Pillars)",
        "source": "WMO & UNDRR Early Warnings for All (EW4All) Executive Action Plan",
        "url": "https://www.undrr.org/early-warnings-for-all",
        "explainer": "Benchmark national EWS against the 4 official UN EW4All pillars.",
        "criteria": [
            {"id": "EWS-1", "phase": "Pillar 1", "name": "Disaster risk knowledge & hazard mapping", "plain": "Are hazard, exposure and vulnerability maps updated and shared locally?", "functions": ["F1"]},
            {"id": "EWS-2", "phase": "Pillar 2", "name": "Detection, observation & forecasting systems", "plain": "Do meteorological and hydrological agencies run reliable real-time forecasting?", "functions": ["F1", "F2"]},
            {"id": "EWS-3", "phase": "Pillar 3", "name": "Warning dissemination & multi-channel reach", "plain": "Do actionable alerts reach last-mile communities clearly and on time?", "functions": ["F3", "F7"]},
            {"id": "EWS-4", "phase": "Pillar 4", "name": "Preparedness & local response capability", "plain": "Are local authorities and communities trained and funded to act before impact?", "functions": ["F5", "F6"]},
        ],
    },
}
FIELD_EXPLAINERS = {
    "goal_profile": "Pick the primary national outcome you want from this exercise. The tool adjusts its 1-10 selection weights to match your mandate while keeping final choices strictly with you.",
    "benchmark": "Compare your current local, regional or national system against a recognized global methodology (0 = gap, 3 = benchmark met). Any item scored 0 or 1 highlights a clear entry point for Stage 1 and Stage 2.",
    "priority_rule": "Why max 2 High priorities? Forcing every group to pick at most two High functions prevents 'everything is urgent' lists and focuses workshop energy on the biggest bottlenecks.",
    "barrier_scale": "Plain-English barrier scale: 0 = working well (no barrier); 1 = minor friction; 2 = significant barrier slowing adoption; 3 = severe blocker stopping progress.",
    "mlp_levels": "Multilevel Perspective in plain English: Landscape = big outside forces you cannot control directly (mega-drought, global prices); Regime = today's main laws, ministries and utilities; Niche = promising new pilots, startups or local experiments.",
    "maturity": "Maturity phase tells you what to build first: in Emergence, invest in data, skills and pilots (F1/F2) before scaling markets (F3); in Acceleration, focus on standards, tariffs and finance (F3/F5); in Stabilisation, lock in regulation and phase out legacy practices (F4/F6).",
    "portfolio_grid": "The 3x3 grid checks whether your action mix is balanced: Row 1 = Rules, Strategies & Programmes; Row 2 = Money, Action Plans & Concrete Projects; Row 3 = Dialogue Processes, Matchmaking & Support Services.",
    "selection_score": "1-10 Selection Score is a transparent calculation (Barrier fit + Local/regional context + Portfolio gap closure + Evidence strength) to spark discussion. It is never an automated vote.",
    "cff_drawer": "Why is the suggestion box collapsed? So national participants voice their own priorities FIRST without being anchored by outside templates. Every picked item starts as 'Suggested' until the room validates or adapts it.",
    "pathways": "A transition pathway puts your best Stage 2 actions in realistic time order: Phase 1 (0-18 months) builds foundations (data, skills, pilots, governance) so Phase 2 (18-36 months) can scale finance and markets safely.",
    "ctcn_rubric": "0-100 CTCN Readiness checks whether your draft request has clear barriers, named national owners, sequenced phases and workshop validation. Only the country's NDE can formally sign and submit.",
    "attachments": "Attach optional national source files (NDC, BTR, TNA/TAP, NAP, SUMP, water basin plans or stakeholder rosters). Files stay in your local browser/workspace, never leave to external servers, and flow straight into Evidence and Application packs.",
    "applications": "Not every public funding window fits an NSI diagnostic. Full editable drafts make sense for upstream TA and readiness windows; downstream investment windows produce Concept-Note Skeletons with explicit human and Accredited Entity gap checklists.",
    "functions": {
        "F1": "Do universities, agencies and firms have the data, R&D and open sharing needed to understand and improve the technology locally?",
        "F2": "Are local firms, utilities or startups running real-world pilots, testbeds and sandboxes to prove what works?",
        "F3": "Do tariffs, procurement rules, standards and market access create steady demand for the climate technology?",
        "F4": "Do national laws, NDCs, water/sector plans and roadmaps give a clear, predictable long-term signal?",
        "F5": "Are affordable finance, skilled technical staff and enabling infrastructure actually accessible?",
        "F6": "Do citizens, municipalities and incumbent actors trust and accept the transition, or is there resistance?",
        "F7": "Do shared platforms, supplier clusters and cross-region networks help innovators learn from each other?",
    },
}
CANDIDATE_COUNTRIES = ["Chile", "Uruguay", "South Africa", "North Macedonia", "Montenegro"]
PORTFOLIO_TAGS = ["Directionality", "Governance", "Resources", "Activities", "SUMP"]
EVIDENCE_TYPES = ["actor", "activity", "risk", "gap", "NDC", "LT-LEDS", "TNA", "BTR", "NAP", "SUMP", "STI", "other"]
CLIMATE_OBJECTIVES = ["Adaptation", "Mitigation", "Cross-cutting (Mitigation and Adaptation)"]
SECTOR_CLIMATE_OBJECTIVE = {
    "water_resilience": "Adaptation",
    "ews": "Adaptation",
    "energy_storage": "Mitigation",
    "industry": "Mitigation",
    "urban_mobility_sump": "Cross-cutting (Mitigation and Adaptation)",
}
CTCN_POW_AREAS = [
    "Water-energy-food nexus",
    "Buildings and infrastructure",
    "Sustainable mobility",
    "Energy systems",
    "Business and industry",
]
SECTOR_POW_AREA = {
    "water_resilience": "Water-energy-food nexus",
    "urban_mobility_sump": "Sustainable mobility",
    "energy_storage": "Energy systems",
    "industry": "Business and industry",
    "ews": "Buildings and infrastructure",
}
CTCN_ENABLERS = ["National Systems of Innovation (NSI)", "Digitalization"]
TA_MODALITIES = [
    "Policy, institutional and regulatory framework design",
    "Technology deployment roadmap and transition pathway",
    "Pre-feasibility study, pilot design and technology demonstration",
    "Decision-support tools, baseline data and monitoring systems",
    "Institutional capacity building and NDE stakeholder coordination",
    "Climate finance facilitation and downstream concept note drafting",
]
TA_TIMEFRAMES = ["6 months", "9 months", "12 months (standard TA)", "18 months (multi-country or complex)"]
DELIVERABLE_TEMPLATES = [
    "D1: Inception report, detailed workplan and stakeholder consultation mechanism",
    "D2: Sector baseline diagnostic and structural barrier brief (BAEF format)",
    "D3: Technology deployment roadmap and enabling policy or regulatory brief",
    "D4: Pilot demonstration protocol or technical pre-feasibility scoping",
    "D5: Downstream climate finance concept note skeleton for NDA and partners",
    "D6: Gender Assessment and Action Plan (GAAP) and M&E closure report",
]
GENDER_OPTIONS = [
    "Gender balance in stakeholder workshops (target >=50% women participants)",
    "Dedicated Gender Assessment and Action Plan (GAAP) embedded in activities",
    "Mobilize Technology Mechanism Gender and Climate Technology Expert Roster",
    "Support women-led SMEs, local innovators and vulnerable user groups",
    "Integrate Indigenous and local traditional knowledge frameworks",
]
NDA_STATUSES = [
    "Coordinated with National Designated Authority (NDA)",
    "Joint NDE-NDA endorsement pending",
    "Independent NDE technical assistance request",
]
ATTACHMENT_CATEGORIES = [
    "NDC / Updated NDC",
    "Biennial Transparency Report (BTR)",
    "TNA / TAP Report",
    "National Adaptation Plan (NAP) / Sector Plan",
    "SUMP / Basin / Municipal Plan",
    "National Innovation / STI Strategy",
    "Stakeholder Roster / Focal Point Letter",
]
BARRIER_CATEGORIES = [
    "Economic and Financial",
    "Policy, Legal and Regulatory",
    "Institutional and Organizational Capacity",
    "Human Skills and Knowledge",
    "Information and Awareness",
    "Technical and Infrastructure",
    "Market Conditions",
    "Social, Cultural and Behavioral",
]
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
