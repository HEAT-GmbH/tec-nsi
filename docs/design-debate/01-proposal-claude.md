# NSI web app: design proposal

**Author:** Claude (Opus 5.5), for Dietram Oppelt / NDE Germany
**Basis:** `00-brief.md`, `knowledge-base/01–04`, TEC33 JRC guidance, 2026-08-09 JRC follow-up note, the Gambia tool assessment, `tool/nsi_tool`

---

## 1. Architecture & stack

The app is local-first, uses only the Python standard library, and has no build step.

```
tool/nsi_tool/            existing CLI (kept; framework.py stays the single source of truth)
  framework.py            + PORTFOLIO_GRID, LEVELS, MATURITY, SCENARIOS
  model.py                dataclass-free dict schema + validate()   (extends assess.validate)
  stress.py               deterministic stress tests (offline)
  ai.py                   pluggable provider: none | openai-compatible HTTP via urllib
  render.py               SVG country map, Markdown/HTML report, toolkit pages
  server.py               http.server JSON API + static files
  web/index.html, app.js, app.css   vanilla JS, no framework, works from file cache offline
data/projects/<country>-<sector>.json   one file per mapping, git-diffable
```

- **Run:** `python -m nsi_tool serve` opens `localhost:8765`. Existing `assess`, `interactive` and `framework` commands keep working unchanged.
- **Storage:** plain JSON files with no database. That keeps the work diffable and reviewable, and the NDE can email a single file.
- **AI:** off by default. You enable it with `NSI_AI_URL` and `NSI_AI_KEY`, and any OpenAI-compatible endpoint works, including a local Ollama. All AI output goes into separate `ai_*` fields, is marked as a draft, and has to be accepted by a person before it counts.
- **No new dependencies.** The SVG is rendered by string templating, and PDF comes from the browser's print view.

## 2. Data model

There is one project document per country and sector:

```json
{
  "meta": {"country":"Chile","sector":"energy_storage","version":3,"status":"ws1|ws2|final"},
  "functions": {"F1": {"priority":"High","barriers":[3,2,1],"evidence":["NDC 2025 §4"],"notes":""}},
  "multilevel": {
    "landscape": [{"trend":"Li price volatility","direction":"-","horizon":"2035"}],
    "regime":    [{"actor":"CNE","role":"regulator","stance":"enabler"}],
    "niche":     [{"initiative":"Atacama storage pilot","function":"F4"}]
  },
  "maturity": {"phase":"emergence|acceleration|stabilisation", "per_function":{"F3":"emergence"}},
  "portfolio": [
    {"id":"P1","element":"Experimentation","grid":"Projects","function":["F4"],
     "level":"niche","owner":"CORFO","status":"existing|proposed","source":"ws2"}
  ],
  "pathways": [{"name":"Grid-scale first","phases":[{"phase":"acceleration","portfolio":["P1","P4"]}]}],
  "foresight": [{"scenario":"finance shock","assumptions":"..."}],
  "workshops": {"ws1": {...}, "ws2": {...}},
  "stress_results": [], "ai_drafts": [], "audit": [{"ts":"...","who":"NDE","change":"..."}]
}
```

- **Functions:** F1–F7. The data model keeps the existing priority rule (at most 2 High) and the 0–3 barrier scores.
- **Portfolio:** the 9 JRC elements form the rows and the 3×3 instrument grid forms the columns (Instruments/Strategies/Programmes · Investment/Action plans/Projects · Processes/Intermediation/Services). Each item links to the functions and the level it addresses.
- **Multilevel:** the landscape, regime and niche levels from the multilevel perspective.
- **Pathways and maturity:** a pathway is an ordered list of phases, and each phase points to portfolio items. That makes maturity explicit, both per function and for the system as a whole.

## 3. Workflow, including the two workshops

1. **Prepare (desk, NDE + analyst).** Choose the country and sector; the sector justification is shown on screen. Pre-fill evidence references from the NDC, LT-LEDS, TNA and BTR. Draft F1–F7 scores.
2. **Workshop 1: sensemaking and feedback.** There is a projector mode with one function per screen, guidance inline, and the "max 2 High" rule enforced. Participants place actors and initiatives on the landscape, regime and niche levels and agree a maturity phase. The tool then freezes a `ws1` snapshot.
3. **Assessment and stress-test (between workshops).** Run the deterministic stress tests (section 4). An optional AI layer drafts a narrative and suggests gaps.
4. **Workshop 2: co-creation, impact and learning.** Participants build the portfolio mix on the 9×3 grid, review the stress-test results live, and compose 1–2 pathways. A learning log records what changed since `ws1` and why. The tool freezes a `ws2` snapshot.
5. **Validate.** The NDE signs off, and the status moves to `final`. The CTCN request draft is an optional export.

The snapshots give a diff between the two workshops. That diff is the "impact and learning" evidence the JRC asked for.

## 4. AI assessment and stress-testing approach

**Layer A, deterministic and always available** (`stress.py`):
- **Coverage:** every High function has at least one portfolio item, and every item points to a function.
- **Balance:** the portfolio does not sit only in "Projects", and all three levels are addressed.
- **Maturity fit:** for example, the tool flags heavy F3 market instruments while F1/F4 are still at the emergence phase.
- **Foresight scenarios:** these are presets in `framework.SCENARIOS`, such as a finance shock, policy reversal, loss of a champion, a technology cost drop, or a donor exit. Each scenario disables or weakens the portfolio items tagged with the affected element or owner. The tool recomputes function coverage and reports which pathways break.
- **Output:** each result is `{check, severity, items, explanation}`, and every finding traces back to the inputs it used.

**Layer B, optional LLM** (`ai.py`):
- It receives the project JSON, the Layer A results and the evidence excerpts the user has attached. There is no web crawling.
- The prompts ask it to challenge assumptions, suggest missing portfolio items, and draft the narrative. It must cite field paths or evidence IDs; output without citations is rejected.
- If no provider is configured, the UI hides the AI buttons. The app works fully without them.

## 5. Outputs

- **NSI country map (SVG/HTML):** a multilevel diagram of landscape, regime and niche, with function health shown as a colour scale, portfolio items placed on it, and a pathway timeline. This is the "visual narrative".
- **Practitioner toolkit:** static HTML pages generated from `framework.py`, covering each step, guidance text and workshop templates (agenda, facilitation prompts, printable canvases).
- **Consolidated report (Markdown → HTML/print-PDF):** a per-country section plus a cross-country synthesis comparing maturity, recurring binding constraints and portfolio patterns across Chile, Uruguay, South Africa, North Macedonia and Montenegro.
- **Catalyst Action Plan and CTCN draft:** the existing `plan_md`, extended with portfolio and pathway content.
- **Exports:** JSON and CSV for each project.

## 6. Test plan (stdlib `unittest`, run with `python -m unittest`)

- **Regression:** the existing `tests/test_smoke.py` and the Gambia plan stay unchanged and green.
- **Schema:** `validate()` rejects more than 2 High, out-of-range barriers, unknown grid cells, and dangling portfolio or pathway references.
- **Stress:** one golden fixture per check. A scenario that removes the only F3 item must flag F3 uncovered.
- **Render:** the SVG parses with `xml.etree`, and the report contains every function and every portfolio item ID.
- **Server:** start on an ephemeral port, then round-trip GET/PUT on a project and check that the snapshot is created.
- **AI:** a stub provider returns fixed text. The tests confirm that drafts without citations are rejected and that the app runs with `NSI_AI_URL` unset.
- **Fixtures:** `examples/chile_energy_storage.json`, plus the Gambia file migrated to the new schema.
- **Usability:** a manual checklist run with the NDE in a mock workshop.

## 7. MVP scope (pilot: 1 sector, 1–2 countries)

**In scope:**
- The data model and validation
- A JSON file store and the `serve` command
- Function and multilevel entry, plus workshop projector mode
- Portfolio grid editor
- Layer A stress tests with 5 scenarios
- SVG country map and Markdown/HTML report
- `ws1`/`ws2` snapshots with a diff
- Test suite and two country fixtures

**Deferred:**
- The Layer B LLM. The interface is defined, but only the stub ships.
- The cross-country synthesis, which is only useful once there are 2 or more finished maps.
- Toolkit polish
- Multi-user editing and hosting. Hosting is still undecided, so the app avoids locking in either a JRC or a UNFCCC platform.
- Ingesting external data such as NDCs, BTRs and TNAs

**Main risks:** the JRC Navigator and foresight-toolkit categories may change. That is why all vocabularies live in `framework.py`. The other risk is slow uptake by Parties, so the offline workshop mode should work on a single laptop.
