"""Local-first good-practice catalog for Stages 1, 2, and 3 (international, regional, local).

Zero network calls and zero automatic acceptance: every picked item enters as
validation_status='suggested' with explicit scope and source provenance for
participatory workshop review (Cognitive Forcing Function pattern).
"""
from .copy_text import clean
from .framework import FUNCTIONS, WATER_RESILIENCE_STEEP
from .public_evidence import DATA, DATE, CTCN_URL, STIP_URL, CODES, rows

ACCESSED = "2026-12-03"

SECTOR_KEYWORDS = {
    "water_resilience": ("water", "drought", "basin", "flood", "desalination", "aquifer", "irrigation", "sanitation", "watershed", "adaptation", "hydro"),
    "urban_mobility_sump": ("mobility", "transport", "bus", "rail", "urban", "cycling", "electric", "traffic", "city"),
    "energy_storage": ("storage", "battery", "grid", "solar", "renewable", "microgrid", "energy"),
    "agri_water": ("agriculture", "water", "irrigation", "food", "soil", "drought", "crop"),
    "buildings": ("building", "cooling", "heating", "efficiency", "urban", "infrastructure"),
    "industry": ("industry", "industrial", "mining", "hydrogen", "steel", "cement", "circular", "decarbon"),
    "ews": ("warning", "forecast", "flood", "drought", "disaster", "climate", "risk"),
    "transport": ("transport", "mobility", "vehicle", "fleet", "freight", "electric"),
}

REGION_COUNTRIES = {
    "Chile": ("Chile", "Colombia", "Peru", "Argentina", "Uruguay", "Brazil", "Mexico", "Ecuador", "Costa Rica", "Panama", "Paraguay"),
    "South Africa": ("South Africa", "Kenya", "Namibia", "Zimbabwe", "Ghana", "Senegal", "Uganda", "Botswana", "Morocco", "Tanzania"),
    "Montenegro": ("Montenegro", "Albania", "Serbia", "Bosnia", "North Macedonia", "Georgia", "Moldova", "Armenia", "Ukraine"),
}

# Verified Stage 1 curated good-practice starters (international, regional, local)
STAGE1_CURATED = {
    "landscape": [
        {"id": "GP-L1", "scope": "international", "badge": "International | UNEP TNA",
         "trend": "Intensifying compound droughts, heatwaves and extreme precipitation shifting infrastructure design norms",
         "direction": "accelerating pressure on legacy water and energy assets", "horizon": "2027-2035",
         "functions": ["F4", "F5"], "sectors": ["water_resilience", "agri_water", "ews"],
         "source_label": "UNEP CCC TNA Step-by-Step Guidebook (2024/2025)",
         "source_url": "https://tech-action.unepccc.org/wp-content/uploads/sites/2/2025/01/tna-step-by-step-guidebook-2024.pdf", "accessed": ACCESSED},
        {"id": "GP-L2", "scope": "regional", "badge": "Regional | JRC Foresight",
         "trend": "Water-energy-food-industry nexus competition between mining, agriculture and urban demand",
         "direction": "raising cross-sector allocation and tariff pressure", "horizon": "2026-2035",
         "functions": ["F4", "F6", "F7"], "sectors": ["water_resilience", "industry", "agri_water"],
         "source_label": "EC JRC Foresight Toolkit for Transition Pathways (JRC145871)",
         "source_url": "https://publications.jrc.ec.europa.eu/repository/bitstream/JRC145871/JRC145871_01.pdf", "accessed": ACCESSED},
        {"id": "GP-L3", "scope": "local", "badge": "Local | Chile PACC-RH 2026", "countries": ["Chile"],
         "trend": "Structural mega-drought across Chile's four macrozones and implementation of PACC-RH (10 measures, 35 actions)",
         "direction": "mandating basin-level adaptation under LMCC Law 21.455", "horizon": "2026-2030",
         "functions": ["F4", "F6"], "sectors": ["water_resilience", "agri_water", "industry"],
         "source_label": "Chile MMA Plan de Adaptacion para los Recursos Hidricos (PACC-RH, Sept 2026)",
         "source_url": "https://mma.gob.cl/cambio-climatico/plan-de-adaptacion-para-los-recursos-hidricos/", "accessed": ACCESSED},
        {"id": "GP-L4", "scope": "regional", "badge": "Regional | EU Green Deal", "countries": ["Montenegro"],
         "trend": "EU accession alignment on urban mobility, air quality and Western Balkans Green Agenda",
         "direction": "pulling municipal planning toward SUMP standards", "horizon": "2026-2030",
         "functions": ["F4", "F6"], "sectors": ["urban_mobility_sump", "transport"],
         "source_label": "EC JRC Smart Specialisation & Western Balkans Context (JRC145542)",
         "source_url": "https://publications.jrc.ec.europa.eu/repository/handle/JRC145542", "accessed": ACCESSED},
    ],
    "regime": [
        {"id": "GP-R1", "scope": "local", "badge": "Local | Chile Water Governance", "countries": ["Chile"],
         "actor": "Direccion General de Aguas (DGA) and Consejos de Cuenca (Basin Councils)",
         "role": "Water rights administration, hydrological monitoring and basin-level strategic planning under LMCC Law 21.455",
         "stance": "supportive", "functions": ["F4", "F6", "F7"], "sectors": ["water_resilience", "agri_water"],
         "source_label": "Chile MMA PACC-RH & Fundacion Chile Basin Governance",
         "source_url": "https://mma.gob.cl/cambio-climatico/plan-de-adaptacion-para-los-recursos-hidricos/", "accessed": ACCESSED},
        {"id": "GP-R2", "scope": "local", "badge": "Local | Chile STI System", "countries": ["Chile"],
         "actor": "MinCiencia, ANID, CORFO and ASCC (Chile NDE)",
         "role": "National R&D funding, technology intermediation and climate technology coordination",
         "stance": "supportive", "functions": ["F1", "F2", "F5"], "sectors": ["water_resilience", "industry", "energy_storage"],
         "source_label": "EC-OECD STIP Compass Chile (2025/2026)",
         "source_url": STIP_URL, "accessed": DATE},
        {"id": "GP-R3", "scope": "international", "badge": "International | Kivimaa & Kern",
         "actor": "Incumbent utilities or heavy water/fossil users reliant on legacy flat tariffs and sunk infrastructure",
         "role": "Operate legacy networks; may resist metering, leakage penalties or efficiency standards without transition incentives",
         "stance": "resistant", "functions": ["F3", "F6"], "sectors": ["water_resilience", "urban_mobility_sump", "industry", "energy_storage"],
         "source_label": "Kivimaa & Kern (2016) Creative Destruction vs Mere Niche Support",
         "source_url": "https://ideas.repec.org/a/eee/respol/v45y2016i1p205-217.html", "accessed": ACCESSED},
        {"id": "GP-R4", "scope": "regional", "badge": "Regional | JRC POINT",
         "actor": "Municipal utilities and subnational planning agencies",
         "role": "Bridge national targets and local deployment; often face fragmented mandates and limited technical staff",
         "stance": "neutral", "functions": ["F4", "F5", "F7"], "sectors": ["water_resilience", "urban_mobility_sump", "buildings"],
         "source_label": "EC JRC POINT Guidelines (JRC135826)",
         "source_url": "https://publications.jrc.ec.europa.eu/repository/bitstream/JRC135826/JRC135826_01.pdf", "accessed": ACCESSED},
    ],
    "niche": [
        {"id": "GP-N1", "scope": "local", "badge": "Local | CTCN Chile Pilot", "countries": ["Chile"],
         "initiative": "CTCN AI pilot for non-revenue water (NRW) leak detection in Tocopilla",
         "function": "F2", "functions": ["F2", "F1"], "sectors": ["water_resilience", "agri_water"],
         "source_label": "CTCN Technical Assistance: Tocopilla AI Non-Revenue Water Pilot",
         "source_url": "https://www.ctc-n.org/technical-assistance/projects/artificial-intelligence-pilot-non-revenue-water-reduction-tocopilla", "accessed": ACCESSED},
        {"id": "GP-N2", "scope": "international", "badge": "International | WIPO GREEN",
         "initiative": "Smart pressure management, decentralized greywater reuse and managed aquifer recharge pilots",
         "function": "F2", "functions": ["F2", "F3"], "sectors": ["water_resilience", "agri_water"],
         "source_label": "WIPO GREEN Water Database (Category 9) & Green Technology Book 2026",
         "source_url": "https://wipogreen.wipo.int/wipogreen-database/category/9", "accessed": ACCESSED},
        {"id": "GP-N3", "scope": "regional", "badge": "Regional | JRC Water Resilience",
         "initiative": "Federated basin hydrological data space combining Earth observation, IoT sensors and utility telemetry",
         "function": "F1", "functions": ["F1", "F7"], "sectors": ["water_resilience", "ews"],
         "source_label": "EC JRC Horizon Scanning Water Resilience (doi:10.2760/2797889)",
         "source_url": "https://doi.org/10.2760/2797889", "accessed": ACCESSED},
        {"id": "GP-N4", "scope": "international", "badge": "International | WIPO GREEN",
         "initiative": "Nature-based solutions (NbS) for watershed recharge and urban sponge infrastructure",
         "function": "F6", "functions": ["F2", "F6"], "sectors": ["water_resilience", "buildings"],
         "source_label": "WIPO Green Technology Book (5th ed., 2026)",
         "source_url": "https://www.wipo.int/web-publications/green-technology-book-solutions-for-restoring-climate-impacted-ecosystems/assets/106506/1080%20GTB%202026%20-%20EN_150dpi.pdf", "accessed": ACCESSED},
    ],
    "barriers": [
        {"id": "GP-B1", "scope": "international", "badge": "International | UNEP TNA",
         "function": "F1", "title": "Fragmented basin/utility telemetry and missing interoperable open data standards",
         "source_label": "UNEP CCC TNA Adaptation Taxonomy & JRC Water Resilience STEEP",
         "source_url": "https://tech-action.unepccc.org/wp-content/uploads/sites/2/2025/01/tna-step-by-step-guidebook-2024.pdf", "accessed": ACCESSED},
        {"id": "GP-B2", "scope": "international", "badge": "International | UNEP TNA",
         "function": "F2", "title": "Proof-of-concept pilots fail to cross commercial valley of death without utility testbeds",
         "source_label": "EC JRC Horizon Scanning Water Resilience (doi:10.2760/2797889)",
         "source_url": "https://doi.org/10.2760/2797889", "accessed": ACCESSED},
        {"id": "GP-B3", "scope": "international", "badge": "International | UNEP TNA",
         "function": "F3", "title": "Misaligned water tariffs and procurement rules penalizing performance-based leak reduction",
         "source_label": "UNEP CCC TNA Step-by-Step Guidebook (2024/2025) & CTCN TA Synthesis",
         "source_url": "https://tech-action.unepccc.org/wp-content/uploads/sites/2/2025/01/tna-step-by-step-guidebook-2024.pdf", "accessed": ACCESSED},
        {"id": "GP-B4", "scope": "international", "badge": "International | OECD STIP",
         "function": "F4", "title": "Regulatory lag and overlapping mandates between national ministries, regulators and basin councils",
         "source_label": "EC-OECD STIP Compass & JRC Water Resilience STEEP",
         "source_url": "https://stip.oecd.org/stip/pages/about", "accessed": ACCESSED},
        {"id": "GP-B5", "scope": "international", "badge": "International | UNFCCC TEC",
         "function": "F5", "title": "Mid-TRL financing gap and digital-water skills deficit in municipal utilities",
         "source_label": "UNFCCC TEC NSI Portal & JRC Water Resilience STEEP",
         "source_url": "https://unfccc.int/ttclear/tec/NSI.html", "accessed": ACCESSED},
        {"id": "GP-B6", "scope": "international", "badge": "International | Kivimaa & Kern",
         "function": "F6", "title": "Incumbent resistance and low public trust in tariff reform or water reuse without citizen dialogue",
         "source_label": "Kivimaa & Kern (2016) & JRC Water Resilience Narratives",
         "source_url": "https://ideas.repec.org/a/eee/respol/v45y2016i1p205-217.html", "accessed": ACCESSED},
        {"id": "GP-B7", "scope": "international", "badge": "International | UNFCCC TEC",
         "function": "F7", "title": "Isolated regional hubs with weak learning spillovers across basins and supplier networks",
         "source_label": "UNFCCC TEC SPM (2023) & JRC S3 Knowledge Hub",
         "source_url": "https://unfccc.int/ttclear/tec/NSI.html", "accessed": ACCESSED},
    ],
}

# Verified Stage 2 curated good-practice portfolio instruments (International / Regional / Local)
STAGE2_CURATED = [
    {"id": "GP-P1", "scope": "local", "badge": "Local | Chile PACC-RH 2026", "countries": ["Chile"],
     "name": "Basin-level water resilience action plans co-governed by Consejos de Cuenca and DGA (PACC-RH)",
     "element": "Coordination", "cell": "Action plans", "level": "regime", "status": "existing",
     "functions": ["F4", "F6", "F7"], "sectors": ["water_resilience", "agri_water"],
     "owner": "MMA / DGA / Consejos de Cuenca", "shocks": ["policy_reversal", "climate_extreme"],
     "source_label": "Chile MMA PACC-RH (Sept 2026, 10 measures / 35 actions)",
     "source_url": "https://mma.gob.cl/cambio-climatico/plan-de-adaptacion-para-los-recursos-hidricos/", "accessed": ACCESSED},
    {"id": "GP-P2", "scope": "local", "badge": "Local | CTCN Chile Pilot", "countries": ["Chile"],
     "name": "Scale AI non-revenue water (NRW) leak-detection utility sandboxes beyond Tocopilla",
     "element": "Experimentation", "cell": "Projects", "level": "niche", "status": "proposed",
     "functions": ["F2", "F1"], "sectors": ["water_resilience"],
     "owner": "ASCC / Municipal utilities / CORFO", "shocks": ["supply_chain", "champion_loss"],
     "source_label": "CTCN Tocopilla AI Non-Revenue Water Pilot",
     "source_url": "https://www.ctc-n.org/technical-assistance/projects/artificial-intelligence-pilot-non-revenue-water-reduction-tocopilla", "accessed": ACCESSED},
    {"id": "GP-P3", "scope": "international", "badge": "International | Kivimaa & Kern",
     "name": "Performance-based water tariff reform and phase-out of unmonitored extraction subsidies (regime alignment)",
     "element": "Coordination", "cell": "Instruments", "level": "regime", "status": "proposed",
     "functions": ["F3", "F6"], "sectors": ["water_resilience", "agri_water"],
     "owner": "Water regulator / Ministry of Finance", "shocks": ["policy_reversal"],
     "source_label": "Kivimaa & Kern (2016) & OECD Strengthening Climate Resilience",
     "source_url": "https://ideas.repec.org/a/eee/respol/v45y2016i1p205-217.html", "accessed": ACCESSED},
    {"id": "GP-P4", "scope": "international", "badge": "International | WIPO GREEN",
     "name": "Green technology matchmaking desk linking municipal water challenges with WIPO GREEN solution providers",
     "element": "Intermediation", "cell": "Services", "level": "niche", "status": "proposed",
     "functions": ["F1", "F2", "F7"], "sectors": ["water_resilience", "industry", "agri_water", "energy_storage"],
     "owner": "NDE / National innovation agency", "shocks": ["champion_loss"],
     "source_label": "WIPO GREEN Water Database (Category 9)",
     "source_url": "https://wipogreen.wipo.int/wipogreen-database/category/9", "accessed": ACCESSED},
    {"id": "GP-P5", "scope": "regional", "badge": "Regional | JRC STEEP",
     "name": "Federated national water-data platform with open interoperability and cybersecurity standards",
     "element": "Knowledge", "cell": "Programmes", "level": "regime", "status": "proposed",
     "functions": ["F1", "F6", "F7"], "sectors": ["water_resilience", "ews"],
     "owner": "Hydrological agency / MinCiencia", "shocks": ["policy_reversal"],
     "source_label": "EC JRC Horizon Scanning Water Resilience (doi:10.2760/2797889)",
     "source_url": "https://doi.org/10.2760/2797889", "accessed": ACCESSED},
    {"id": "GP-P6", "scope": "international", "badge": "International | UNFCCC TEC",
     "name": "Blended de-risking facility for mid-TRL water reuse, desalination and municipal efficiency upgrades",
     "element": "Funding & resources", "cell": "Investment", "level": "regime", "status": "proposed",
     "functions": ["F5", "F3"], "sectors": ["water_resilience", "industry", "energy_storage", "buildings"],
     "owner": "National development bank / Finance ministry", "shocks": ["finance_shock"],
     "source_label": "UNFCCC TEC NSI Portal & UNEP TNA Guidebook (2024/2025)",
     "source_url": "https://unfccc.int/ttclear/tec/NSI.html", "accessed": ACCESSED},
    {"id": "GP-P7", "scope": "regional", "badge": "Regional | JRC STEEP",
     "name": "Digital-water utility upskilling and municipal engineering certification programme",
     "element": "Skills & training", "cell": "Programmes", "level": "regime", "status": "proposed",
     "functions": ["F5", "F1"], "sectors": ["water_resilience", "urban_mobility_sump", "energy_storage"],
     "owner": "Technical universities / Utility association", "shocks": ["champion_loss"],
     "source_label": "EC JRC Horizon Scanning Water Resilience (doi:10.2760/2797889)",
     "source_url": "https://doi.org/10.2760/2797889", "accessed": ACCESSED},
    {"id": "GP-P8", "scope": "international", "badge": "International | JRC Narratives",
     "name": "Citizen and indigenous basin dialogue forums co-designing equitable water tariffs and NbS co-benefits",
     "element": "Collective agency", "cell": "Processes", "level": "regime", "status": "proposed",
     "functions": ["F6", "F4"], "sectors": ["water_resilience", "agri_water", "urban_mobility_sump"],
     "owner": "Basin councils / Civil society coalition", "shocks": ["policy_reversal", "champion_loss"],
     "source_label": "EC JRC Foresight Toolkit (JRC145871) & Water Resilience Narratives",
     "source_url": "https://publications.jrc.ec.europa.eu/repository/bitstream/JRC145871/JRC145871_01.pdf", "accessed": ACCESSED},
    {"id": "GP-P9", "scope": "international", "badge": "International | OECD STIP",
     "name": "Outcome-based green public procurement rules for low-loss municipal water and energy equipment",
     "element": "Coordination", "cell": "Instruments", "level": "regime", "status": "proposed",
     "functions": ["F3", "F4"], "sectors": ["water_resilience", "urban_mobility_sump", "buildings", "industry"],
     "owner": "Public procurement authority", "shocks": ["policy_reversal", "tech_cost_drop"],
     "source_label": "EC-OECD STIP Compass Policy Instrument Typology",
     "source_url": "https://stip.oecd.org/stip/pages/about", "accessed": ACCESSED},
]

# Verified Stage 3 pathway sequencing templates
STAGE3_TEMPLATES = [
    {"id": "GP-PW1", "scope": "local", "badge": "Local | Chile PNACC / PACC-RH", "countries": ["Chile"],
     "sectors": ["water_resilience", "agri_water"],
     "name": "Chile Water Resilience Two-Phase Transition (PNACC 2025-2028 / PACC-RH)",
     "phases": [
         {"name": "Phase 1 (2027-2028): Data, basin governance & utility pilots (F1/F2/F4)", "focus_functions": ["F1", "F2", "F4"]},
         {"name": "Phase 2 (2028-2030): Tariff reform, blended finance & nationwide scaling (F3/F5/F6/F7)", "focus_functions": ["F3", "F5", "F6", "F7"]},
     ],
     "source_label": "Chile MMA PACC-RH (Sept 2026) & PNACC 2025-2028",
     "source_url": "https://mma.gob.cl/cambio-climatico/plan-de-adaptacion-para-los-recursos-hidricos/", "accessed": ACCESSED},
    {"id": "GP-PW2", "scope": "international", "badge": "International | TEC NSI / TIS",
     "sectors": list(SECTOR_KEYWORDS.keys()),
     "name": "Maturity-Sequenced NSI Pathway (Foundation -> De-Risking -> Regime Scaling)",
     "phases": [
         {"name": "Phase 1 (0-18 mo): Knowledge base, pilots & stakeholder alignment (F1/F2/F6)", "focus_functions": ["F1", "F2", "F6"]},
         {"name": "Phase 2 (18-36 mo): Standards, procurement & blended finance (F3/F4/F5)", "focus_functions": ["F3", "F4", "F5"]},
         {"name": "Phase 3 (36+ mo): Supplier clusters, spillovers & regime embedding (F7)", "focus_functions": ["F7"]},
     ],
     "source_label": "UNFCCC TEC SPM (2023) & UNEP TNA/TAP Step-by-Step Guidebook (2024/2025)",
     "source_url": "https://unfccc.int/ttclear/tec/NSI.html", "accessed": ACCESSED},
]


def _guess_functions_from_text(text):
    low = text.lower()
    out = []
    if any(k in low for k in ("data", "research", "r&d", "monitor", "forecast", "model", "knowledge", "study", "observ")):
        out.append("F1")
    if any(k in low for k in ("pilot", "demo", "sandbox", "startup", "experiment", "ai ", "innovation", "prototype")):
        out.append("F2")
    if any(k in low for k in ("market", "tariff", "procure", "standard", "certification", "deploy", "uptake", "commercial")):
        out.append("F3")
    if any(k in low for k in ("strategy", "roadmap", "plan", "policy", "governance", "regulation", "law", "tna", "priorit")):
        out.append("F4")
    if any(k in low for k in ("financ", "fund", "invest", "grant", "loan", "skill", "scholarship", "capacity", "training")):
        out.append("F5")
    if any(k in low for k in ("stakeholder", "communit", "public", "gender", "just", "legit", "citizen", "participat")):
        out.append("F6")
    if any(k in low for k in ("network", "cluster", "platform", "hub", "basin", "coordinat", "shared", "spillover")):
        out.append("F7")
    return out[:3] or ["F4"]


def _guess_cell_element(text, fns):
    low = text.lower()
    if any(k in low for k in ("financ", "fund", "invest", "loan", "credit", "capital")):
        return "Funding & resources", "Investment"
    if any(k in low for k in ("scholarship", "training", "skill", "capacity", "education")):
        return "Skills & training", "Programmes"
    if any(k in low for k in ("pilot", "demo", "sandbox", "project")):
        return "Experimentation", "Projects"
    if any(k in low for k in ("strategy", "roadmap", "national plan")):
        return "Coordination", "Strategies"
    if any(k in low for k in ("law", "regulation", "tariff", "standard", "procure", "tax")):
        return "Coordination", "Instruments"
    if any(k in low for k in ("hub", "platform", "network", "matchmaking", "intermediat")):
        return "Intermediation", "Services"
    if "F1" in fns:
        return "Knowledge", "Programmes"
    return "Coordination", "Action plans"


def _priority_set(d):
    fs = d.get("functions", {})
    return {f for f, v in fs.items()
            if v.get("priority") == "High" or any(isinstance(b, (int, float)) and b >= 2 for b in v.get("barriers", []))}


def _ctcn_portfolio_suggestions(country, sector, priority_fns):
    kws = SECTOR_KEYWORDS.get(sector, ("climate", "technology"))
    reg = set(REGION_COUNTRIES.get(country, ()))
    out = []
    try:
        all_rows = rows("ctcn-open-data-export.csv")
    except OSError:
        return []
    scored = []
    for r in all_rows:
        blob = " ".join(r.get(k, "") for k in ("Title", "Sectors", "Objective", "Final type of assistance")).lower()
        hits = sum(1 for kw in kws if kw in blob)
        if not hits:
            continue
        countries = [c.strip() for c in r.get("Countries", "").split(",") if c.strip()]
        is_local = country in countries
        is_reg = bool(set(countries) & reg)
        scope = "local" if is_local else ("regional" if is_reg else "international")
        score = hits * 3 + (10 if is_local else 5 if is_reg else 0)
        scored.append((score, scope, r, countries))
    scored.sort(key=lambda x: (-x[0], x[2].get("Reference number", "")))
    for _, scope, r, countries in scored[:18]:
        title = r.get("Title", "").strip()
        if not title:
            continue
        fns = _guess_functions_from_text(title + " " + r.get("Final type of assistance", ""))
        el, cell = _guess_cell_element(title + " " + r.get("Final type of assistance", ""), fns)
        c_label = ", ".join(countries[:2]) + ("+" if len(countries) > 2 else "")
        badge = f"{scope.title()} | CTCN TA ({c_label})"
        out.append({
            "id": "CTCN-" + r.get("Reference number", "TA"),
            "scope": scope,
            "badge": badge,
            "name": title,
            "element": el,
            "cell": cell,
            "level": "niche" if cell == "Projects" else "regime",
            "status": "proposed",
            "functions": fns,
            "owner": "NDE / Implementing Ministry",
            "shocks": [],
            "source_label": f"CTCN TA {r.get('Reference number', '')} ({c_label})",
            "source_url": r.get("URL") or CTCN_URL,
            "accessed": DATE,
            "matches_priority": bool(set(fns) & priority_fns),
        })
    return out


def _stip_portfolio_suggestions(country, sector, priority_fns):
    code = CODES.get(country)
    if not code:
        return []
    kws = SECTOR_KEYWORDS.get(sector, ("innovation", "climate"))
    try:
        all_rows = [r for r in rows("stip-chl-mne-seed.csv") if r.get("CountryCode") == code]
    except OSError:
        return []
    scored = []
    for r in all_rows:
        name = (r.get("NameEnglish") or "").strip()
        if not name:
            continue
        low = name.lower()
        hits = sum(2 for kw in kws if kw in low) + sum(1 for kw in ("climat", "sustain", "green", "innov", "technolog", "strateg", "fund", "region", "digital", "research") if kw in low)
        scored.append((hits, r))
    scored.sort(key=lambda x: (-x[0], x[1].get("NameEnglish", "")))
    out = []
    for _, r in scored[:18]:
        name = r["NameEnglish"].strip()
        fns = _guess_functions_from_text(name)
        el, cell = _guess_cell_element(name, fns)
        url = (r.get("InternetLinks1") or r.get("InitiativeID") or STIP_URL).strip()
        yr = r.get("SurveyYear", "2025")
        out.append({
            "id": "STIP-" + str(r.get("InitiativeID", "")).rsplit("/", 1)[-1],
            "scope": "local",
            "badge": f"Local | STIP Compass {code} ({yr})",
            "name": name,
            "element": el,
            "cell": cell,
            "level": "regime",
            "status": "existing",
            "functions": fns,
            "owner": f"National STI agency ({country})",
            "shocks": [],
            "source_label": f"EC-OECD STIP Compass {code} ({yr})",
            "source_url": url,
            "accessed": DATE,
            "matches_priority": bool(set(fns) & priority_fns),
        })
    return out


def _filter_curated(items, country, sector):
    out = []
    for it in items:
        if it.get("countries") and country not in it["countries"]:
            continue
        if it.get("sectors") and sector not in it["sectors"]:
            continue
        out.append(dict(it))
    return out


def _score_candidate(it, high_fns, severe_fns, empty_rows, has_resistant, existing_names, boost_fns=()):
    """Transparent 1.0-10.0 intermediate selection score adapted to the Stage 0 goal_profile."""
    from .framework import GRID_ROW
    fns = set(it.get("functions") or [])
    barrier_fit = 4.0 if (fns & high_fns) else (3.0 if (fns & severe_fns) else 1.2)
    scope = it.get("scope", "international")
    ctx_fit = 2.5 if scope == "local" else (1.8 if scope == "regional" else 1.2)
    gap_bonus = 0.0
    if it.get("cell") in GRID_ROW and GRID_ROW[it["cell"]] in empty_rows:
        gap_bonus += 1.2
    if has_resistant and (it.get("level") == "regime" or "F6" in fns or it.get("element") == "Coordination"):
        gap_bonus += 0.8
    if fns & set(boost_fns):
        gap_bonus += 0.6
    if not it.get("cell"):  # Stage 1 / Stage 3 item
        gap_bonus = min(2.0, (1.4 if (fns & high_fns) else 0.8) + (0.5 if (fns & set(boost_fns)) else 0.0))
    gap_bonus = min(2.0, gap_bonus)
    ev_fit = 1.5 if str(it.get("source_url") or "").startswith("https://") else 0.8
    dup_pen = -1.5 if (it.get("name") or it.get("driver") or it.get("trend") or "").strip().lower() in existing_names else 0.0
    total = round(max(1.0, min(10.0, barrier_fit + ctx_fit + gap_bonus + ev_fit + dup_pen)), 1)
    return total, {
        "barrier_fit": round(barrier_fit, 1),
        "context": round(ctx_fit, 1),
        "gap_closure": round(gap_bonus, 1),
        "evidence": round(ev_fit, 1),
    }


def for_project(d):
    """Return Stage 1, Stage 2, and Stage 3 good-practice dropdown catalogs with 1-10 selection scores & What-If delta."""
    from .framework import GRID_ROW, GOAL_PROFILES
    from . import progression_qa
    country = (d.get("meta") or {}).get("country", "")
    sector = (d.get("meta") or {}).get("sector", "")
    gp_key = d.get("goal_profile") if d.get("goal_profile") in GOAL_PROFILES else "balanced"
    boost_fns = GOAL_PROFILES[gp_key].get("boost_functions") or []
    fs = d.get("functions", {})
    high_fns = {f for f, v in fs.items() if v.get("priority") == "High"}
    severe_fns = {f for f, v in fs.items() if any(isinstance(b, (int, float)) and b >= 2 for b in v.get("barriers", []))}
    priority_fns = high_fns | severe_fns
    used_rows = {GRID_ROW[p["cell"]] for p in d.get("portfolio", []) if p.get("cell") in GRID_ROW}
    empty_rows = {0, 1, 2} - used_rows
    has_resistant = any(isinstance(r, dict) and r.get("stance") == "resistant" for r in (d.get("multilevel") or {}).get("regime", []))
    existing_names = {(p.get("name") or "").strip().lower() for p in d.get("portfolio", [])}

    def enrich(items, with_what_if=False):
        for it in items:
            sc, br = _score_candidate(it, high_fns, severe_fns, empty_rows, has_resistant, existing_names, boost_fns=boost_fns)
            it["selection_score"] = sc
            it["score_breakdown"] = br
            it["matches_priority"] = bool(set(it.get("functions") or []) & priority_fns)
            if with_what_if:
                it["what_if"] = progression_qa.preview_delta(d, it)
        items.sort(key=lambda x: (-x["selection_score"], x.get("id", "")))
        return items

    # Stage 1 foresight drivers: pipe all 15 JRC Water Resilience STEEP factors when relevant
    foresight = []
    if sector in ("water_resilience", "agri_water", "industry", "ews"):
        for idx, fac in enumerate(WATER_RESILIENCE_STEEP["factors"], 1):
            foresight.append({
                "id": f"JRC-STEEP-{idx:02d}",
                "scope": "regional",
                "badge": f"Regional | JRC STEEP ({fac['dim']})",
                "driver": f"{fac['dim']}: {fac['name']}",
                "horizon": "2026-2035",
                "implication": fac["note"],
                "functions": list(fac["functions"]),
                "source_label": WATER_RESILIENCE_STEEP["source"],
                "source_url": "https://doi.org/10.2760/2797889",
                "accessed": ACCESSED,
            })
    enrich(foresight)

    s1_landscape = _filter_curated(STAGE1_CURATED["landscape"], country, sector)
    for fac in WATER_RESILIENCE_STEEP["factors"][:6] if sector == "water_resilience" else []:
        s1_landscape.append({
            "id": "JRC-LS-" + fac["name"][:14].lower().replace(" ", "-"),
            "scope": "regional",
            "badge": f"Regional | JRC STEEP ({fac['dim']})",
            "trend": fac["name"],
            "direction": fac["note"],
            "horizon": "2026-2035",
            "functions": list(fac["functions"]),
            "source_label": WATER_RESILIENCE_STEEP["source"],
            "source_url": "https://doi.org/10.2760/2797889",
            "accessed": ACCESSED,
        })
    enrich(s1_landscape)
    s1_regime = enrich(_filter_curated(STAGE1_CURATED["regime"], country, sector))
    s1_niche = enrich(_filter_curated(STAGE1_CURATED["niche"], country, sector))
    s1_barriers = enrich([dict(b, functions=[b["function"]]) for b in STAGE1_CURATED["barriers"]])

    # Stage 2 portfolio catalog: curated + local STIP Compass + CTCN Open Data TAs
    s2_all = _filter_curated(STAGE2_CURATED, country, sector) + _stip_portfolio_suggestions(country, sector, priority_fns) + _ctcn_portfolio_suggestions(country, sector, priority_fns)
    enrich(s2_all, with_what_if=True)

    # Stage 3 pathway templates
    s3_pathways = enrich(_filter_curated(STAGE3_TEMPLATES, country, sector))

    return clean({
        "banner": "Public-data good-practice suggestions ranked by transparent 1-10 selection score (Barrier fit + Context + Gap closure + Evidence). Keep collapsed until participants voice their own inputs; every picked item starts as 'suggested' and requires workshop validation or adaptation.",
        "priority_functions": sorted(priority_fns),
        "counts": {
            "stage1_foresight": len(foresight),
            "stage1_mlp": len(s1_landscape) + len(s1_regime) + len(s1_niche),
            "stage2_portfolio": len(s2_all),
            "stage2_local": sum(1 for x in s2_all if x["scope"] == "local"),
            "stage2_regional": sum(1 for x in s2_all if x["scope"] == "regional"),
            "stage2_international": sum(1 for x in s2_all if x["scope"] == "international"),
            "stage3_pathways": len(s3_pathways),
        },
        "stage1": {
            "foresight": foresight,
            "landscape": s1_landscape,
            "regime": s1_regime,
            "niche": s1_niche,
            "barriers": s1_barriers,
        },
        "stage2": {"portfolio": s2_all},
        "stage3": {"pathways": s3_pathways},
    })
