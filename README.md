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

## Web app (UX redesign + CLIMTEC Water Resilience)
```bash
cd tool
python -m nsi_tool serve              # http://127.0.0.1:8765  (--port N, --host H, --data DIR)
```
It runs offline on one laptop by default, binds to `127.0.0.1` unless `--host` / `NSI_HOST` is set, and keeps one JSON file per project in `data/projects/`. For gated preview hosting behind Cloudflare Access Email OTP or an access code, see `docs/STAGING_DEPLOY.md` and `Dockerfile`.
The app adds missing **Example data** fixtures without overwriting user work: Montenegro national SUMP, Podgorica city SUMP, `examples/chile_water_resilience.json` (CLIMTEC Water Resilience entry point with JRC 15 STEEP Horizon Scanning factors and multi-group scores), and `examples/chile_antofagasta_industry.json` (Chile national context to Antofagasta regional low-carbon industry). Chile energy-storage and Gambia files remain legacy fixtures, hidden from the picker.

The unified sticky stepper guides users through the full workflow (with **Projector mode** via shortcut `P` and a **Text-only header** toggle / `/editor?logos=text` for external calls while partner logo clearance is pending):
- **0 Evidence pack:** sector rationale, evidence excerpts (NDC, LT-LEDS, TNA, BTR) and draft F1–F7 scores.
- **1 Workshop 1:** projector mode with one function per screen, a score for each stakeholder group, the divergence view, the multilevel map and the maturity phase, then freeze WS1.
- **2 Portfolio and stress-test:** the 9-element × 3×3 grid editor, Layer A checks with 6 shock scenarios, and optional AI drafts.
- **3 Workshop 2:** grid refinement, the pathway board and the learning log, then freeze WS2 and view the WS1→WS2 diff.
- **4 Validation:** NDE sign-off and exports (CTCN draft, country report in MD/HTML, SVG map, JSON, CSV).

### Workbench, technologies and tipping points
`/` opens the workbench: one case at a time with one navigation and one next step (overview, evidence, diagnosis, actions, tipping points, pathway, outputs). The full editor is at `/editor` and works on the same project files and the same browser session. Import, long texts, workshop freezes and the CTCN draft stay there. Older links with `#case/stage` open the editor.

- **Add a technology:** one entry in `tool/nsi_tool/data/tipping/technologies.json` (name, sectors, what to measure). No code change.
- **Add uptake data:** `scripts/update_adoption.py` rebuilds solar and wind from Our World in Data (CC BY). `scripts/build_car_data.py` rebuilds electric cars from sources whose terms allow reuse with attribution (Eurostat, KBA, INEGI, JPJ). Check the terms of a source before adding it. A technology without a sourced series shows what to measure and no figure.
- **Tipping check:** four tests, the same for every technology (`web/tipping-check.js`): it pays for the user, it grew two years running, the six conditions are in place, it carries itself without support. The tests and their limits are a working version and need expert review.
- **Conditions** (price, performance, access, acceptance, information, fit with rules and networks) are derived from the F1 to F7 barrier scores until a workshop scores them. The link between conditions and functions is a proposal and needs JRC and TEC review.
- **Bank calculation** for electric cars and buses: value, payback, loan cover, grant needed and four shocks. The preset values are examples.

The practitioner toolkit is at `/toolkit`. Use the browser's print function to get a PDF.

| Module | Role |
|---|---|
| `framework.py` | Single source of truth for vocabulary; unconfirmed JRC vocabulary is flagged `provisional` |
| `model.py` | v2 schema, `validate()` (also accepts legacy v1), migration, snapshots, diff, divergence |
| `tipping.py` | Technologies, uptake stages, six tipping conditions linked to F1 to F7 (provisional) |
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

## Slice 1: TEC NSI accelerator

The municipal SUMP example uses dated public sources for context; all scores and proposed
activities are **Example data** (`meta.illustrative: true`). No pilot or NDE participation is confirmed.
The CTCN request tab provides editable Annex 3 fields, Markdown and JSON audit downloads.
It remains a draft requiring NDE review and signature, even after internal diagnostic review.
National NDC alignment is explicitly left for verification. Contacts are placeholders only.

Function vocabulary is tagged `meta.function_framework: "tec-spm-2023"`. Untagged v1/v2
imports and stored documents use the old numbering and migrate on read without writing.
Saving persists the migrated copy and its `legacy_function_archive`. Old F2 diffusion joins
F1 (higher priority retained; development scores retained for review); old F4/F5/F6/F7
become F2/F4/F5/F6. New F7 is unassessed. Original scores, frozen snapshots and AI drafts
remain in the archive; active snapshots are remapped and old AI/stress outputs invalidated.
Keep the vocabulary marker when exchanging new JSON files.

AI remains optional and server-side only through the existing `NSI_AI_*` adapter.
See `LOCAL_NOTES.md` for local run and validation details. Chile industry is deferred to Slice 2.

### Geographic scope and lightweight SUMP support (28 October addenda)

Assessments use top-level `geo_level` (`national`, `regional`, `city`), `geo_name` and
optional `parent_project_id`. Missing levels migrate to `national`, including previously
TEC-tagged JSON. National IDs stay unchanged; new sub-case IDs add level and place.
Parents must exist, have a broader level and share country/sector. These checks also protect
existing children when a parent is edited. Montenegro national and Podgorica city are seeded
as linked **Example data**, with missing examples added safely to populated stores.

The diagnostic includes editable actors, institutions, networks and technologies; SUMP
baseline → strategies → targets/goals → results/monitoring checklists; assumptions and
function-linked coverage gaps. Gaps feed CTCN problem/barrier fields. Portfolio `tags[]`
accept Directionality, Governance, Resources, Activities, and SUMP. Evidence accepts
actor/activity/risk/gap alongside all prior document types.

AI is optional at only two points: Assessment → **Catalyst Plan (I)** and Stress-test →
**Catalyst Plan (II)**. Each has Markdown/JSON exports; only human-accepted contributions
for that stage appear in its output. Deterministic outputs work with AI unset. All diagnostic,
Catalyst and CTCN outputs are inputs to JRC Workshop 1 / Workshop 2, not replacements.

### Methodological references

Primary: [TEC NSI products](https://unfccc.int/ttclear/tec/NSI.html) and the
[2023 TEC Summary for Policymakers](https://unfccc.int/ttclear/misc_/StaticFiles/gnwoerk_static/TEC_NSI/e916e1987f7a4cc48cc2cf67bbeae2f3/68f819ae06bb4ab5a4b708fc6ed555a9.pdf),
*Good practices and lessons learned on the setup and implementation of National Systems of Innovation*.
The linked TEC case studies are inspiration only; their case content is not copied into Montenegro.
No 2026 needs-identification concept-note link was found on the NSI page during this check.

Workshop layer: TEC 33 Agenda item 4.a.i methodological guide (Oppelt + Matti / JRC),
Bonn Sep 2026; [TT:CLEAR meeting resources](https://unfccc.int/ttclear/tec/meetings.html).
Implementation follows the supplied guide summary and the local TEC33 presentation
(`sources/guidance/TEC33_NSI_mapping_update_JRC.txt`); the full guide was not independently located.
References accessed 2026-10-28. See “TEC vs JRC flags” in `LOCAL_NOTES.md` for ordering nuance.

### Optional follow-on pathways

Catalyst and CTCN exports include an explicitly illustrative follow-on section: EU Global
Gateway, GCF, GEF and Adaptation Fund, plus selected regional examples. Montenegro national
and city cases include Western Balkans EIP/Global Gateway regional transport framing and the
EIB transport story, not a municipal award. Chile cases can select only the two verified
Global Gateway examples (green hydrogen and Chile/Argentina lithium/copper value chains).
All references carry URLs and access date 2026-10-28 in `references.py` and exports.
These are not endorsements, official TEC/CTCN links, eligibility decisions or funding commitments.

Optional policy context: Catalyst I/II exports include a static **Example pathway to climate neutrality**,
using sector-specific European Green Deal elements. Disable it in Results/Catalyst when not relevant.
It is inspiration for non-EU countries, not EU law, an official assessment or a compliance check.
Montenegro and Chile also receive short **Related EU / JRC work** contextual reference panels
in Results/Catalyst and Catalyst/CTCN exports. These imply no JRC operation of a SUMP,
consortium co-ownership or TEC endorsement. URLs and access dates are in each export.
No additional AI step or network request is used to generate these sections.

Local I+ additions: Diagnostic and Results include an F1–F7 radar of **mean 0–3 barrier
severity** (higher means more severe barriers), an accessible data table and source
review status. Missing evidence remains provisional. TIS blocking groupings are explicitly
local workshop hypotheses, not a validated causal diagnosis. CTCN follows **decision →
fields → draft**: select gaps/actions and record an objective before composing assistance.
Manual overrides are preserved; review, including any later Claude review, is not NDE sign-off.

Partner logos (UNFCCC, EU JRC / European Commission, NDE Germany) are intended for this
local prototype for discussion only. Use is **unofficial** and **pending clearance** from
UNFCCC (Bhava) and JRC (Karel) before any wider sharing. The late-arriving cobrand bundle supplied the PDF-extracted TEC wordmark; it now
occupies the UNFCCC slot with a text fallback. It is not the unverified candidate image. See [logo credits](tool/nsi_tool/web/assets/logos/credits.md).
The local server has no authentication and must remain bound to 127.0.0.1.
Photos are contextual, not evidence of project affiliation; exact edited-image credits
are shown in captions and preserved in [photo credits](tool/nsi_tool/web/assets/photos/CREDITS_EXACT.txt).

Based on the [TEC National Systems of Innovation workstream / TT:CLEAR Agenda item 4.a.i — National Systems of Innovation](https://unfccc.int/ttclear/tec/NSI.html)
and the TEC 33 presentation (Oppelt / Matti):
[“Update on the mapping tool to support the set up and implementation of national systems of innovation”](https://unfccc.int/ttclear/misc_/StaticFiles/gnwoerk_static/tn_meetings/fe31d92402b24c24b8e20773a0fcaeb5/2c18bf7ce0184164adad4af0eff5636b.pdf)
/ “National System of Innovation — Mapping process, methods and framing”
(UNFCCC-TEC – European Commission collaboration), TEC 33 & Joint session of the TEC –
CTCN Advisory Board, 15–17 and 18 September 2026, Bonn. TEC SPM 2023 remains primary.

Live optional AI responses must match `tool/nsi_tool/catalyst.schema.json`, with resolvable
source references; malformed responses are rejected before human acceptance. Legacy
text stubs remain supported for offline regression tests, not the live adapter.
Run the offline benchmark with `PYTHONPATH=tool python3 benchmark/evaluate.py`.

Cobrand is applied: NDE white/Open Sans base and red primary actions, EC-blue navigation
and links. Open Sans is self-hosted; the original theme variable names map to the new
values in `web/tokens.css`. See `web/assets/logos/COBRAND_DESIGN.md` and
`COBRAND_SOURCES.md` for the supplied provenance and clearance requirements.
