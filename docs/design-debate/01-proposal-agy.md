# NSI Mapping & Transformative Portfolio Web App — Design Proposal
**Proposal Author:** Antigravity (Gemini 4 Argon)  
**Basis:** [00-brief.md](file:///Users/dietramoppelt/REPOS/nsi/docs/design-debate/00-brief.md), [01-mandate-and-timeline.md](file:///Users/dietramoppelt/REPOS/nsi/knowledge-base/01-mandate-and-timeline.md), [02-framework.md](file:///Users/dietramoppelt/REPOS/nsi/knowledge-base/02-framework.md), [03-lessons-from-previous-tool.md](file:///Users/dietramoppelt/REPOS/nsi/knowledge-base/03-lessons-from-previous-tool.md), [04-roadmap.md](file:///Users/dietramoppelt/REPOS/nsi/knowledge-base/04-roadmap.md), [TEC33_NSI_mapping_update_JRC.txt](file:///Users/dietramoppelt/REPOS/nsi/sources/guidance/TEC33_NSI_mapping_update_JRC.txt), and [`nsi_tool`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/assess.py).

---

## 1. Architecture & Stack
To guarantee offline operation, zero third-party runtime dependencies, and strict backwards compatibility with the existing Command-Line Interface (CLI) in [`tool/nsi_tool/`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/__main__.py), the application uses a **Python standard-library HTTP server + SQLite + Vanilla ES6/SVG Single-Page Application (SPA)**:

- **Core Engine (`tool/nsi_tool/`):** Preserves [`framework.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/framework.py) and [`assess.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/assess.py) (`validate`, `analyse`, `plan_md`, `run`) intact while extending the package with `schema.py`, `pathways.py`, `stress_test.py`, `exporters.py`, and `server.py`.
- **Backend (`http.server` + `sqlite3`):** Launched via `python -m nsi_tool serve --port 8080`. Stores multi-stage country sessions in a local SQLite file (`data/nsi.sqlite`) with automatic JSON snapshot export/import for version-controlled sharing.
- **Frontend (`tool/nsi_tool/static/`):** Zero-build HTML5, CSS Grid, and vanilla JavaScript. Renders interactive radar charts, multilevel system maps, and 3x3 portfolio matrices as native inline SVG (enabling crisp offline HTML/PDF print and SVG export).
- **Pluggable AI Adapter (`ai_adapter.py`):** Strictly optional interface supporting deterministic offline rule-based stress-testing by default, plus local (`ollama`) or cloud (`Claude`/`Gemini`) providers via environment variables when online.

---

## 2. Data Model
Grounded in the Technology Executive Committee (TEC) and European Commission Joint Research Centre (JRC) framework ([02-framework.md](file:///Users/dietramoppelt/REPOS/nsi/knowledge-base/02-framework.md)), a `CountryAssessment` JSON/SQLite document links five core structures:

1. **Country & Sector Baseline:** Candidate countries (`CL` Chile, `UY` Uruguay, `ZA` South Africa, `MK` North Macedonia, `ME` Montenegro, plus peer benchmarks `JP` Japan, `IN` India, and pilot `GM` The Gambia) and the 6 TEC sectors defined in [`SECTORS`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/framework.py#L28-L35) with explicit rationale and citations to Nationally Determined Contributions (NDCs), Long-Term Low-Emission Development Strategies (LT-LEDS), Biennial Transparency Reports (BTRs), and Technology Needs Assessments (TNAs).
2. **7 Technological Innovation System (TIS) Functions (`F1`–`F7`):** Extends [`FUNCTIONS`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/framework.py#L1-L16) with priority (`High`/`Medium`/`Low`, enforcing [`MAX_HIGH = 2`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/framework.py#L36) in real time), graded sub-indicator barrier scores (`0` = none to `3` = severe), and evidence citations per score.
3. **Multilevel Perspective (MLP) & Foresight:**
   - `landscape_pressures`: Macro-trends, external shocks, EU-CELAC / regional policy shifts, climate hazards (2030/2040/2050 horizons).
   - `regime_locks`: Incumbent infrastructure, regulatory, and market barriers tied to `F1`–`F7`.
   - `niche_spaces`: Emerging local experiments, start-ups, and demonstration pilots.
4. **9-Element Portfolio & 3x3 Governance Matrix:** Maps [`PORTFOLIO`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/framework.py#L17-L18) (*Knowledge, Funding & resources, Collective agency, Coordination, Experimentation, Cross-fertilisation, Synergies, Intermediation, Skills & training*) against the JRC 3x3 governance grid:
   - *Strategic:* Instruments · Strategies · Programmes
   - *Operational:* Investment · Action Plans · Projects
   - *Enabling:* Processes · Intermediation · Services
5. **Transition Pathways & Maturity Levels:** Classifies each sector/sub-system into maturity phases (`Nascent [TRL/SRL 1-3]`, `Emerging [4-6]`, `Scaling/Institutionalising [7-9]`) and sequences interventions across *Phase 1 (Pre-development/Experimentation)*, *Phase 2 (Acceleration/Market Formation)*, and *Phase 3 (Stabilisation/Regime Shift)*.

---

## 3. Participatory Workflow (Including 2 Co-Creation Workshops)
The UI guides National Designated Entities (NDEs) and facilitators through a 5-stage workflow with explicit state snapshots:

1. **Stage 0 — Baseline & Evidence Pack:** Select country, sector, and maturity level; pre-load country profile (NDC/TNA/BTR excerpts) and map initial MLP landscape/regime/niche elements.
2. **Stage 1 — Diagnostic & Workshop 1 (*Sensemaking & Bottleneck Diagnosis*):**
   - Step-by-step wizard (one function per card, addressing [03-lessons-from-previous-tool.md](file:///Users/dietramoppelt/REPOS/nsi/knowledge-base/03-lessons-from-previous-tool.md)) enforcing max 2 `High` functions.
   - **Workshop 1 Live Mode:** Captures multi-stakeholder votes/scores (government, industry, academia, civil society), highlights divergence across stakeholder groups, and locks `snapshot_ws1`.
3. **Stage 2 — Portfolio Design & Stress-Testing:** Co-design the 9-element portfolio across the 3x3 instrument grid and run deterministic + optional AI stress-tests against foresight scenarios.
4. **Stage 3 — Workshop 2 (*Co-Creation, Pathway Sequencing & Validation*):**
   - Interactive pathway board sequencing instruments across maturity phases, assigning institutional owners, and recording `snapshot_ws2` with a visual diff against Workshop 1.
5. **Stage 4 — NDE Sign-off & CTCN Handover:** Generates the editable Climate Technology Centre and Network (CTCN) Technical Assistance (TA) request draft for formal NDE validation.

---

## 4. AI Assessment & Stress-Test Approach
To ensure reliability and country ownership ([2026-08-09-JRC-follow-up-and-response.md](file:///Users/dietramoppelt/REPOS/nsi/sources/notes/2026-08-09-JRC-follow-up-and-response.md)):

- **Deterministic Stress-Test Engine (Always On, Offline):** Evaluates portfolio coverage rules:
  - *Single-Instrument Trap:* Flags if a `High` priority function relies on only one governance row (e.g., *Investment* without *Intermediation* or *Skills*).
  - *Maturity Mismatch:* Flags late-stage market instruments (e.g., auctions in `F3`) when foundational functions (`F1`/`F4`) have severe barriers ($\ge 2$) in a `Nascent` system.
  - *Shock Vulnerability:* Tests portfolio resilience against 4 preset foresight shocks (*Fiscal Tightening*, *Supply-Chain Disruption*, *Incumbent Regulatory Pushback*, *Extreme Climate Event*).
- **Optional LLM Layer (Pluggable):** Grounded strictly in local country JSON and user scores; drafts narrative synthesis and adversarial red-team critiques, tagging every sentence with `[Source: F3.q2 / NDC]` so human reviewers can verify or edit.

---

## 5. Outputs
All outputs are downloadable offline (Markdown, JSON, standalone HTML/SVG bundle):
1. **NSI Country Maps (Visual Narrative):** SVG radar of `F1`–`F7` severity, MLP niche-regime-landscape diagram, 9-lever x 3x3 portfolio heatmap, and transition pathway timeline.
2. **Practitioner Toolkit:** Step-by-step facilitator guide, printable Workshop 1 & 2 canvases, and scoring rubrics.
3. **Consolidated Report & CTCN Concept:** Cross-country comparative matrix (Chile, Uruguay, South Africa, North Macedonia, Montenegro), evidence-linked Catalyst Action Plan, and pre-formatted CTCN TA request draft.

---

## 6. Test Plan
- **Backwards-Compatibility Tests (`tests/test_smoke.py`):** Existing CLI commands (`assess`, `interactive`, `framework`) and `gambia_energy_storage.json` outputs pass unchanged.
- **Unit Tests (`unittest`):** Validation of [`MAX_HIGH`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/framework.py#L36), 9-lever coverage matrix, maturity-pathway sequencing, and deterministic stress-test rules.
- **API & Snapshot Tests:** HTTP endpoints (`/api/assessments`, `/api/stress-test`, `/api/export`) and Workshop 1 $\rightarrow$ Workshop 2 diff calculation.
- **Fixture Validation:** Pre-populated seed profiles for all 5 JRC candidate countries + The Gambia validated against schema.

---

## 7. MVP Scope
- **In MVP:** Extended `nsi_tool` Python package, zero-dependency local web server (`nsi_tool serve`), SQLite/JSON persistence, 5-stage UI with Workshop 1 & 2 capture, SVG visual maps (radar, 3x3 portfolio, pathway), deterministic stress-tester, optional LLM hook, and pre-loaded profiles for Chile, Uruguay, South Africa, North Macedonia, Montenegro, and The Gambia.
- **Out of MVP (Phase 2):** Multi-user cloud authentication, live UNFCCC API scraping, and automated PDF binary compilation (handled via print-to-PDF CSS in MVP).
