# NSI: National Systems of Innovation (UNFCCC TEC)

A knowledge base and assessment tool for the TEC work on **national systems of innovation (NSI)**.
It puts the TEC mapping approach, as presented at TEC 33 with the EC JRC in Bonn in September 2026, into practice.

Maintainer: Dietram Oppelt (TEC member, NDE Germany)

## Structure
```
knowledge-base/   Mandate and timeline, framework, lessons from the earlier tool, open decisions
tool/nsi_tool/    Python CLI: country/sector NSI diagnostic -> Catalyst Action Plan (Markdown/JSON); local web app (serve)
examples/         Gambia energy storage mock test (from the March 2026 tool assessment); illustrative v2 fixtures
data/projects/    Web app project store (created on first `serve`)
docs/             Design debate and agreed web app spec
sources/          TEC 33 guidance PDF + text, activity-group notes, tool assessment (docx)
tests/            Smoke test + unittest suite for the web app
```

## Quick start
```bash
cd tool
python -m nsi_tool assess --input ../examples/gambia_energy_storage.json --out ../examples/gambia_plan.md
python -m nsi_tool interactive        # guided questionnaire
python -m nsi_tool framework          # print functions, portfolio elements, sectors
```
You only need Python 3.9 or later; the tool has no other dependencies.

## Web app (MVP of `docs/design-debate/05-AGREED-SPEC.md`)
```bash
cd tool
python -m nsi_tool serve              # http://127.0.0.1:8765  (--port N, --data DIR)
```
It runs offline on one laptop, binds to localhost only, and keeps one JSON file per project in `data/projects/`.
When that folder is empty, the app seeds it with the two **illustrative** fixtures: `examples/gambia_energy_storage_v2.json` (migrated from the v1 file, which stays untouched) and `examples/chile_energy_storage.json`.

The tabs follow the workflow:
- **0 Evidence pack:** sector rationale, evidence excerpts (NDC, LT-LEDS, TNA, BTR) and draft F1–F7 scores.
- **1 Workshop 1:** projector mode with one function per screen, a score for each stakeholder group, the divergence view, the multilevel map and the maturity phase, then freeze WS1.
- **2 Portfolio and stress-test:** the 9-element × 3×3 grid editor, Layer A checks with 6 shock scenarios, and optional AI drafts.
- **3 Workshop 2:** grid refinement, the pathway board and the learning log, then freeze WS2 and view the WS1→WS2 diff.
- **4 Validation:** NDE sign-off and exports (CTCN draft, country report in MD/HTML, SVG map, JSON, CSV).

The practitioner toolkit is at `/toolkit`. Use the browser's print function to get a PDF.

| Module | Role |
|---|---|
| `framework.py` | Single source of truth for vocabulary; unconfirmed JRC vocabulary is flagged `provisional` |
| `model.py` | v2 schema, `validate()` (also accepts legacy v1), migration, snapshots, diff, divergence |
| `stress.py` | Layer A: coverage, single-instrument trap, maturity mismatch, balance, 6 shock scenarios |
| `ai.py` | Layer B: an OpenAI-compatible adapter that stays **off** unless `NSI_AI_URL` is set (to a URL or `ollama`/`claude`/`gemini`; optional `NSI_AI_MODEL`, `NSI_AI_KEY`). Uncited drafts are rejected, and a person must accept the others |
| `render.py` | SVG map, country report, CTCN draft, CSV, toolkit |
| `server.py` + `web/` | JSON API (stdlib `http.server`) and vanilla JS UI |

Tests: `PYTHONPATH=tool python3 -m unittest discover -s tests` (smoke test: `python3 tests/test_smoke.py`).

## Design principles (from the lessons of the earlier tool)
- The tool **supports** country ownership, NDE validation and CTCN review. It does not replace them.
- The guidance lives on the tool's own screens: limit "High" to 2 functions, and each sector shows why it was chosen.
- Outputs can be downloaded and shared (Markdown/JSON), and they show which answers each recommendation comes from.
- The design is portfolio-oriented, following the JRC transformative-innovation framing. It does not prescribe one fix.
- AI drafting is an optional later layer on top of this structured diagnostic. See `knowledge-base/04-roadmap.md`.
