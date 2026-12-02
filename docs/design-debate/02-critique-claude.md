# Critique of the Antigravity proposal (`01-proposal-agy.md`)

## Where we agree

- **Stack.** Both of us want a stdlib `http.server`, a zero-build vanilla JS and SVG front end, `python -m nsi_tool serve`, and the existing CLI and Gambia regression left untouched.
- **Assessment rules.** Both keep F1–F7 with the "max 2 High" rule enforced live, 0–3 barrier scores with evidence for each score, and the 9 portfolio elements set against the JRC 3×3 instrument grid.
- **Workshops.** Both freeze a `ws1`/`ws2` snapshot and show a diff between them as the evidence of "impact and learning".
- **Stress-testing.** A deterministic engine is always on and works offline. The LLM layer is optional and must cite fields and sources.
- **Outputs.** PDF comes from print CSS, and the editable CTCN draft goes to the NDE for sign-off.

## Where I disagree, and why

1. **SQLite plus JSON export means two sources of truth.** `sqlite3` is stdlib, so this isn't a dependency problem. The problem is the sync logic and the drift between the database and the "shared" JSON. The real setting is one laptop, a handful of mappings, NDEs emailing files, and review in git. One JSON file per project covers all of that, with nothing to sync. SQLite can come back as a derived index if the number of projects or multi-user hosting ever needs it.

2. **The MVP should not pre-load all 5 countries plus the Gambia.** The 2026-08-09 note (`sources/notes/2026-08-09-JRC-follow-up-and-response.md:71`) records that **no country contacts are confirmed**. Seed profiles written by us would be desk guesses dressed up as country baselines. That undermines the ownership principle on line 33 of the same note. Fixtures should be clearly marked as synthetic examples: the Gambia file migrated to the new schema, plus one Chile example. The pilot scope is 1 sector and 1–2 countries.

3. **Some of the taxonomy is invented.** The JRC deck (`TEC33…JRC.txt:165-175`) gives only "Transition Pathways Phases / Diverse maturity" and an unlabelled 3×3 grid. "Strategic / Operational / Enabling" as row names and TRL/SRL 1-3/4-6/7-9 bins are not in the source. TRL also describes a technology, not a system's maturity. **I concede** that my own "emergence / acceleration / stabilisation" labels have the same problem. The fix for both: keep every vocabulary in `framework.py` and flag it `provisional: true` until the JRC confirms it.

4. **Japan and India don't belong in the data model.** Peer learning is listed as "TBD" in the guidance. Adding them now is speculative scope.

5. **Some safeguards are missing.** The proposal has no separate `ai_drafts` store, no rule that a person must accept a draft before it counts, and no audit log. Its tests don't cover "app works with AI unset", rejecting uncited AI output, or checking that the SVG and report are well-formed. Those are the tests that protect the "support, don't replace" principle.

6. **The MVP is too broad.** It lists the full 5-stage UI, an LLM hook, all the profiles, and a cross-country matrix. A cross-country synthesis means nothing until there are at least 2 validated maps.

## What I concede and adopt

- **Workshop 1 scores by stakeholder group, with divergence highlighted.** This is a real participatory gain I missed. It's cheap to build: each group gets its own scores, and divergence is the spread between them.
- **The "single-instrument trap" check.** A High function covered by only one grid row gets flagged. It's sharper than my "balance" check.
- **An "extreme climate event" foresight scenario.** It matters for the resilience framing of the JRC deck's "climate resilience mechanism".
- **A radar chart of F1–F7** as part of the country map, rendered as cheap SVG.
- **Explicit Stage 0 evidence pack** in the workflow.
- **Named AI providers.** Ollama, Claude and Gemini are fine as config presets, as long as they all sit behind one HTTP adapter.

---

## Merged spec I would accept

**Stack.** `tool/nsi_tool/` gets these new modules: `model.py` (schema and `validate`), `stress.py`, `ai.py` (urllib, off by default), `render.py` (SVG, Markdown and HTML), `server.py`, and `web/` (vanilla JS). The run command is `python -m nsi_tool serve`. The existing `assess`, `interactive` and `framework` commands stay unchanged.

**Storage.** One JSON file per project at `data/projects/<country>-<sector>.json`, with no database in the MVP.

**Data model.**
- `meta`
- `functions`: F1–F7, each with priority, barriers, evidence, and per-group scores (`group_scores`)
- `multilevel`: landscape, regime, niche
- `maturity`: system-wide and per function, using provisional vocabulary
- `portfolio`: each item has an element, a grid cell, functions, level, owner and status
- `pathways`: each phase points to portfolio items
- `foresight`, `workshops`, `stress_results`, `ai_drafts`, `audit`

All vocabularies live in `framework.py`, and anything not confirmed by the JRC is flagged as provisional.

**Workflow.**
0. Evidence pack.
1. Workshop 1: projector mode with one function per screen, scores by stakeholder group, divergence view, then the `ws1` snapshot.
2. Portfolio drafting and stress-test.
3. Workshop 2: 9×3 grid, pathway board, learning log, then the `ws2` snapshot and diff.
4. NDE sign-off, then the CTCN draft.

**Stress-testing.**
- *Layer A (deterministic):* coverage, single-instrument trap, both-direction references (every High function has an item, every item points to a function), maturity mismatch, and level balance. It also runs 6 shock scenarios: finance or fiscal shock, policy reversal or incumbent pushback, supply-chain disruption, loss of a champion or a donor exit, a technology cost drop, and an extreme climate event. Each result is `{check, severity, items, explanation}`.
- *Layer B (LLM, optional):* it gets only the local JSON, the Layer A results and the attached evidence. Every claim must cite a field path or an evidence ID, and uncited output is rejected. Drafts sit in `ai_drafts` until a person accepts them.

**Outputs.**
- An SVG country map: multilevel diagram, F1–F7 radar, 9×3 portfolio heatmap, and pathway timeline.
- A toolkit of static HTML guide pages and printable canvases.
- A per-country Markdown/HTML report with print-to-PDF.
- The Catalyst Action Plan and CTCN draft.
- JSON and CSV export.

**Tests (stdlib `unittest`).**
- Existing smoke tests stay green.
- Schema rejection cases.
- One golden fixture per stress check and per scenario.
- The SVG parses, and the report contains every function and every portfolio item ID.
- Server round-trip, snapshot and diff.
- AI stub: uncited drafts are rejected, and the app works with AI unset.
- A usability checklist run in a mock workshop.

**MVP.**
- *In:* everything above except the items below. Only the stub ships for Layer B.
- *Fixtures:* the Gambia (migrated) and one synthetic Chile example, both clearly marked as illustrative.
- *Deferred:* the real LLM provider, the cross-country synthesis (until there are 2 or more validated maps), peer benchmarks, multi-user editing and hosting, external data ingestion, and polish on the toolkit visuals.

---

## OPEN DISAGREEMENTS

1. **Persistence.** I want JSON files only in the MVP. Antigravity wants SQLite as the primary store with JSON export. I'd only accept SQLite as a rebuildable index derived from the JSON files.
2. **Seed country profiles.** I want only synthetic, clearly labelled fixtures until a country engages. Antigravity wants pre-loaded profiles for all 5 candidates plus the Gambia.
