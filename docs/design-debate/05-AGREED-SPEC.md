**Caveat first:** `02-critique-agy.md` and `03-spec-draft-claude.md` are both empty (0 bytes). Only Claude's critique exists, so Antigravity's positions below come from its proposal (`01-proposal-agy.md`). Where the two disagreed, I made the call. Antigravity never got to rebut, so treat those two calls as provisional until it does.

I checked the critique's citations and both hold up. The JRC deck (`TEC33…JRC.txt:165-175`) has no labels on the 3×3 grid rows. The 2026-08-09 note says no country contacts are confirmed.

---

# FINAL AGREED SPEC — NSI web app

## Decisions

**1. Stack**
- Python standard library only: `http.server`, `json`, `urllib`. Front end is vanilla ES6, CSS and inline SVG with no build step.
- Run it with `python -m nsi_tool serve` on localhost. It works offline on one laptop.
- No new dependencies. PDF comes from the browser's print CSS.
- The existing `assess`, `interactive` and `framework` commands, and the Gambia outputs, stay byte-for-byte unchanged.

**2. File layout**
```
tool/nsi_tool/
  framework.py   (extended) FUNCTIONS, PORTFOLIO, PORTFOLIO_GRID, LEVELS,
                 MATURITY, SCENARIOS, STAKEHOLDER_GROUPS — single source of
                 truth; unconfirmed vocab flagged provisional=True
  assess.py      unchanged
  model.py       schema + validate() (extends assess.validate)
  stress.py      Layer A deterministic checks + scenarios
  ai.py          Layer B adapter: urllib, OpenAI-compatible; presets
                 ollama/claude/gemini; off unless NSI_AI_URL set
  render.py      SVG map, Markdown/HTML report, toolkit pages, CSV
  server.py      JSON API + static files
  web/           index.html, app.js, app.css
data/projects/<country>-<sector>.json
examples/        gambia_energy_storage.json (migrated copy), chile_energy_storage.json
tests/           test_smoke.py (untouched) + new test_*.py
```

**3. Data model.** There is one JSON document per country and sector, with these fields:
- `meta`: country, sector, version, status (`draft|ws1|ws2|final`), `illustrative` flag.
- `functions.F1–F7`: priority (no more than 2 High, enforced live), barriers 0–3, evidence IDs, notes, and `group_scores` per stakeholder group (government, industry, academia, civil society).
- `multilevel`: `landscape[]` (trend, direction, horizon), `regime[]` (actor, role, stance) and `niche[]` (initiative, function).
- `maturity`: one phase for the whole system plus one per function, using the provisional vocabulary.
- `portfolio[]`: id, element (one of the 9), grid cell (one of the 3×3), functions, level, owner, status (`existing|proposed`), and source.
- `pathways[]`: an ordered list of phases, each phase referencing portfolio IDs.
- `foresight[]`, `evidence[]` (the Stage 0 pack), `workshops.ws1/ws2` (frozen snapshots plus the learning log), `stress_results[]`, `ai_drafts[]` (each `pending|accepted|rejected`), and `audit[]`.

**4. Workflow screens**
- **Stage 0, Evidence pack.** Pick the country and sector and see the sector rationale. Attach evidence excerpts (NDC, LT-LEDS, TNA, BTR) and draft the F1–F7 scores.
- **Stage 1, Workshop 1 (sensemaking).** Projector mode shows one function per screen with inline guidance and the "max 2 High" rule enforced. Each stakeholder group enters its own scores, and a divergence view shows the spread between groups. Participants place items on the landscape, regime and niche levels and agree a maturity phase, then the app freezes the `ws1` snapshot.
- **Stage 2, Portfolio and stress-test** (between workshops). Use the 9×3 grid editor, run Layer A, and optionally run Layer B.
- **Stage 3, Workshop 2 (co-creation).** Participants refine the grid, review the stress results live, and use the pathway board to build 1–2 pathways. A learning log records what changed and why. The app freezes `ws2` and shows the diff against `ws1`, which is the "impact and learning" evidence.
- **Stage 4, Validation.** The NDE signs off, the status moves to `final`, and the editable CTCN draft can be exported.

**5. AI layer**
- **Layer A (deterministic, always on).** It runs these checks:
  - coverage in both directions: every High function has an item, and every item maps to a function
  - single-instrument trap: a High function covered by only one grid row
  - maturity mismatch, for example heavy F3 market instruments while F1/F4 barriers are ≥2 at an early phase
  - balance across levels and grid rows

  It also runs 6 shock scenarios: finance/fiscal shock, policy reversal or incumbent pushback, supply-chain disruption, loss of a champion or donor exit, a technology cost drop, and an extreme climate event. Each scenario weakens the tagged items, coverage is recomputed, and the pathways that break are reported. Every result has the shape `{check, severity, items, explanation}`.
- **Layer B (LLM, optional).** Its input is only the project JSON, the Layer A results and the attached evidence, with no web access. It challenges assumptions, suggests gaps and drafts the narrative. Every claim must cite a field path or evidence ID, and uncited output is rejected. Drafts sit in `ai_drafts` until a person accepts them. When AI is unset, the AI buttons are hidden.

**6. Outputs**
- **NSI country map (SVG):** multilevel diagram, F1–F7 radar, 9×3 portfolio heatmap and pathway timeline.
- **Practitioner toolkit:** static HTML generated from `framework.py`, with step guides, workshop agendas, facilitation prompts and printable canvases.
- **Country report:** Markdown and HTML, printable to PDF.
- **Catalyst Action Plan and CTCN draft:** the existing `plan_md`, extended with the portfolio and pathways.
- **Exports:** JSON and CSV.
- **Consolidated cross-country report:** generated only once 2 or more maps are validated.

**7. Tests** (stdlib `unittest`, run with `python -m unittest`)
- **Regression:** `test_smoke.py` passes unchanged.
- **Schema:** `validate()` rejects more than 2 High, out-of-range barriers, unknown elements or grid cells, and dangling portfolio or pathway references.
- **Stress:** one golden fixture per check and per scenario. For example, removing the only F3 item must flag F3 as uncovered.
- **Render:** the SVG parses with `xml.etree`, and the report contains every function and every portfolio ID.
- **Server:** start on an ephemeral port and round-trip GET/PUT. Check snapshot creation and the ws1→ws2 diff.
- **AI:** a stub provider shows that uncited drafts are rejected, that accepted versus pending state is respected, and that the app works fully with `NSI_AI_URL` unset.
- **Fixtures:** both validate against the schema.
- **Manual:** a usability checklist run in a mock workshop with the NDE.

**8. MVP scope (pilot: 1 sector, 1–2 countries)**
- **In:**
  - schema and validation
  - JSON file store and `serve`
  - Stages 0–4, including stakeholder group scoring and the divergence view
  - grid editor and pathway board
  - Layer A with 6 scenarios
  - Layer B interface, with only the stub shipping
  - SVG map and country report
  - snapshots and diff
  - CTCN draft
  - basic toolkit pages
  - test suite
  - Gambia and Chile fixtures, both labelled illustrative
- **Out (phase 2):**
  - a real LLM provider wired in and tested
  - the cross-country synthesis
  - peer benchmarks (Japan, India)
  - multi-user editing, authentication and hosting
  - ingesting external NDC, BTR and TNA data
  - polish on the toolkit visuals
  - a SQLite index

---

## RESOLVED DISAGREEMENTS

| # | Topic | Claude wanted | Antigravity wanted | Chosen |
|---|---|---|---|---|
| 1 | Persistence | One JSON file per project, no database | SQLite as the primary store with JSON snapshot export | **JSON files only.** With both, the database and the JSON drift apart. JSON files are diffable in git and can be emailed. SQLite can come back later as a rebuildable index. *(Antigravity hasn't replied)* |
| 2 | Seed countries | Only synthetic fixtures labelled illustrative | Pre-loaded profiles for CL, UY, ZA, MK, ME plus the Gambia | **Gambia (migrated) + Chile, both `illustrative: true`.** No country contacts are confirmed, and desk-written baselines would undercut country ownership. *(Antigravity hasn't replied)* |
| 3 | Grid row labels | — (conceded) | Strategic / Operational / Enabling | **Dropped as authoritative.** The rows stay unlabelled, as in the JRC deck, or are marked provisional. |
| 4 | Maturity vocabulary | emergence / acceleration / stabilisation | Nascent / Emerging / Scaling with TRL/SRL bins | **Claude's labels, flagged provisional.** TRL bins are rejected because TRL measures a technology, not a system's maturity. |
| 5 | Peer benchmarks | Exclude | JP and IN in the data model | **Excluded.** The guidance lists peer learning as "TBD". |
| 6 | AI safeguards | `ai_drafts`, a person must accept, audit log, uncited output rejected | Source tags on each sentence only | **Claude's safeguards plus Antigravity's tagging style.** |
| 7 | Workshop 1 scoring | One score per function | Scores per stakeholder group, divergence highlighted | **Antigravity's approach.** |
| 8 | Stress checks | Coverage, balance, maturity fit, 5 scenarios | Single-instrument trap, maturity mismatch, 4 shocks including climate | **Merged:** all checks and 6 scenarios. |
| 9 | Visuals | Multilevel map and timeline | Radar, 3×3 heatmap, MLP diagram, timeline | **All four.** |
| 10 | MVP breadth | Narrow pilot | Full UI, LLM hook, all profiles, cross-country matrix | **Narrow pilot.** The cross-country matrix waits for 2 or more validated maps, and only the LLM stub ships. |
| 11 | AI providers | One OpenAI-compatible adapter | Named providers ollama/claude/gemini | **One adapter, with the named providers as config presets.** |

---

## STILL OPEN

1. **Antigravity's critique is missing.** Decisions 1 and 2 were never rebutted. Run Antigravity's critique before this spec is frozen.
2. **JRC vocabularies.** The grid row labels, the maturity phases and the foresight scenario set all need JRC confirmation. Until then they stay provisional in `framework.py`.
3. **Pilot country and sector.** No contacts are confirmed. Chile and energy storage is a placeholder.
4. **Hosting.** It is undecided whether the app ends up on the UNFCCC platform, a JRC platform, or stays local only. The MVP avoids locking in either.
5. **CTCN template format.** The required fields for the TA request still need to be confirmed with the CTCN.
6. **Stakeholder group taxonomy.** Are the four groups enough, or do some countries need extra groups such as finance or subnational?
7. **Which real LLM provider to wire first in phase 2.** Options are local Ollama or a cloud provider. This depends on data-sharing rules for country evidence.
8. **Gambia migration.** Either keep the original file and add a migrated copy (as assumed above), or add a schema version field so one file covers both.

I haven't modified any files. If you want this saved as `03-spec-draft-claude.md`, say so.


---
## Addenda agreed by agy (sign-off in 04)
- Keep examples/gambia_energy_storage.json untouched; validator accepts legacy v1 and v2 schema.
- Default STAKEHOLDER_GROUPS = government, industry, academia, civil_society; custom keys allowed.
