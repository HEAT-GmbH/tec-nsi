# Review of Claude's NSI Web App MVP (`e3492fc`) against `05-AGREED-SPEC.md`

**Reviewer:** Antigravity (`agy`)  
**Commit reviewed:** `e3492fcaa94320e3aac8a464a65259a436b6f27c` (`Implement NSI web app MVP (claude)`)  
**Reference:** [`docs/design-debate/05-AGREED-SPEC.md`](file:///Users/dietramoppelt/REPOS/nsi/docs/design-debate/05-AGREED-SPEC.md)

---

## Executive Assessment

Claude's MVP implementation is clean, compact (~1,977 lines across 19 files), zero-dependency, and preserves backwards compatibility with `assess.py`, `examples/gambia_energy_storage.json`, and `tests/test_smoke.py`. The core architecture (`framework.py`, `model.py`, `stress.py`, `ai.py`, `render.py`, `server.py`, and vanilla ES6 `web/`) aligns well with the agreed spec.

However, a line-by-line review against `05-AGREED-SPEC.md` and the TEC/JRC guidance surfaced **8 High/Medium issues** (plus 2 Low items) across bugs, spec deviations, and UX/JRC-guidance gaps. All High and Medium issues have been fixed and covered by unit tests.

---

## Findings by Severity

### High Severity

#### 1. [HIGH] Spec Deviation & JRC Guidance Gap — `foresight[]` is in the schema and snapshots, but lacks validation, UI editing, diffing, and report rendering
- **Files:** [`tool/nsi_tool/model.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/model.py), [`tool/nsi_tool/render.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/render.py), [`tool/nsi_tool/web/app.js`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/web/app.js)
- **Spec & JRC Reference:** `05-AGREED-SPEC.md` §3 (`foresight[]`) and `knowledge-base/02-framework.md` (*"A multilevel perspective combined with anticipation (foresight)"*).
- **Details:**
  - `foresight` is populated in `examples/chile_energy_storage.json`, listed in `SNAPSHOT_FIELDS` and `EDITABLE`, and sent to Layer B in `ai.messages()`.
  - Yet `model.validate()` never validates `foresight`, `web/app.js` provides no UI to view or edit `foresight` entries, `render.report_md()` omits `foresight` completely, and `model.diff()` ignores changes to both `foresight` and `multilevel` between `ws1` and `ws2` despite snapshotting them.

#### 2. [HIGH] Bug & Spec Deviation — Layer B citation checker (`ai.resolves`) rejects valid citations and `ai.draft` omits Layer A results if not pre-run
- **File:** [`tool/nsi_tool/ai.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/ai.py), [`tool/nsi_tool/web/app.js`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/web/app.js)
- **Spec Reference:** `05-AGREED-SPEC.md` §5 (*"Its input is only the project JSON, the Layer A results and the attached evidence, with no web access. It challenges assumptions, suggests gaps and drafts the narrative. Every claim must cite a field path or evidence ID"*).
- **Details:**
  1. `ai.messages()` wraps the project payload inside `{"project": ctx, "stress_results": ..., "evidence": ...}`. When an LLM cites `[Source: project.functions.F3]`, `[Source: multilevel.regime.1]`, `[Source: stress_results.single_instrument]`, or direct IDs like `[Source: P1]` / `[Source: PW1]`, `ai.resolves()` returns `False` because:
     - `"project"` is not a root key in `d`;
     - list traversal only matches dicts with `.get("id") == part` and fails on integer indices (`0`, `1`) or `"check"` keys in `stress_results`;
     - only `evidence` IDs (`E1`) were checked as direct IDs, not `portfolio` (`P1`) or `pathways` (`PW1`) IDs;
     - `CITE` regex failed if the LLM placed a period after the bracket (`[Source: E1].`).
  2. `ai.draft()` passed `d.get("stress_results", [])` without running `stress.run(d)` when `stress_results` was empty, leaving Layer B blind to Layer A findings if the user had not clicked *"Run stress test"* first.
  3. `ai.draft()` accepted `kind`, but `ai.messages()` ignored `kind` and the UI only rendered a single *"Ask AI for challenges"* button (missing `gaps` and `narrative`).

#### 3. [HIGH] Bug — Server `500` on null `meta`/`workshops`, `404` on non-ASCII/punctuation country slugs, and unvalidated pathway IDs / list types
- **Files:** [`tool/nsi_tool/model.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/model.py), [`tool/nsi_tool/server.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/server.py)
- **Spec Reference:** `05-AGREED-SPEC.md` §3, §7 (*"Schema: `validate()` rejects more than 2 High, out-of-range barriers, unknown elements or grid cells, and dangling portfolio or pathway references"*).
- **Details:**
  1. `model.slug()` stripped non-ASCII characters (`re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")`). A country name containing only non-Latin characters or punctuation produced `""`, causing `project_id` to start with `"-"` and `store.path(pid)` to raise `Err(404, "no such project")` during `POST /api/projects`.
  2. In `server.py`, `PUT /api/projects/<pid>` checked `if "meta" in body:` and called `body["meta"].items()` and `body["workshops"].get("log")` without checking `isinstance(..., dict)`, raising a `500 AttributeError` if `{"meta": null}` or `{"workshops": null}` was sent.
  3. In `server.py`, `POST /api/projects` with a v2 object used a shallow merge `{**model.new_project(...), **body}`, wiping out default nested keys in `meta`, `workshops`, `maturity`, or `multilevel` if omitted in the payload.
  4. `model.validate()` checked uniqueness of `evidence` and `portfolio` IDs, but never validated that `pathways` items have unique, non-empty `id`s (causing `KeyError: 'id'` in `model.diff()` and `render.report_md()`), nor guarded against string `functions`/`shocks` (e.g. `functions: ""` passed validation because iterating an empty string yields 0 elements).

---

### Medium Severity

#### 4. [MEDIUM] Spec Deviation — Consolidated cross-country report when $\ge 2$ maps are validated is missing
- **Files:** [`tool/nsi_tool/render.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/render.py), [`tool/nsi_tool/server.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/server.py), [`tool/nsi_tool/web/app.js`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/web/app.js)
- **Spec Reference:** `05-AGREED-SPEC.md` §6 (*"Consolidated cross-country report: generated only once 2 or more maps are validated"*) and §8 Resolved Disagreement #10 (*"The cross-country matrix waits for 2 or more validated maps"*).
- **Details:** No function or route existed to generate the cross-country report once 2 or more projects reached `status == "final"`.

#### 5. [MEDIUM] Spec Deviation & JRC Guidance Gap — `render.ctcn_md()` drops Stage 0 evidence excerpts and leaves static placeholders
- **File:** [`tool/nsi_tool/render.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/render.py)
- **Spec Reference:** `05-AGREED-SPEC.md` §4 (Stage 0 & Stage 4) and §6 (*"Catalyst Action Plan and CTCN draft: the existing `plan_md`, extended with the portfolio and pathways"*).
- **Details:** `model.to_legacy(d)` only extracts evidence items whose `title == "Local context"`. As a result, `ctcn_md(d)` omitted all Stage 0 `NDC`, `LT-LEDS`, `TNA`, and `BTR` evidence excerpts and printed static placeholders (`[select portfolio items...]`, `[cite NDC / LT-LEDS / TNA targets...]`) even when proposed portfolio items and evidence were present.

#### 6. [MEDIUM] Bug & JRC Guidance Gap — `stress.check_maturity()` ignores function-level maturity phases
- **File:** [`tool/nsi_tool/stress.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/stress.py)
- **Spec Reference:** `05-AGREED-SPEC.md` §3 (*"`maturity`: one phase for the whole system plus one per function"*) and §5 (*"maturity mismatch, for example heavy F3 market instruments while F1/F4 barriers are ≥2 at an early phase"*).
- **Details:** `check_maturity(d)` returned `[]` whenever `maturity.system != "emergence"`, ignoring `maturity.functions` (for example, in `chile_energy_storage.json`, `maturity.system` is `"acceleration"` while `maturity.functions.F3` is `"emergence"`).

#### 7. [MEDIUM] Bug — `render.md_to_html()` emits bare `<li>` elements without wrapping `<ul>`
- **File:** [`tool/nsi_tool/render.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/render.py)
- **Details:** `md_to_html()` converted `- ` lines directly to `<li>...</li>` without opening or closing a `<ul>` container, producing invalid HTML in `report_html(d)`.

#### 8. [MEDIUM] Bug & UX Gap — Frontend `timer` leak, stale divergence/validation fetches, and Workshop 1 projector mode gaps
- **File:** [`tool/nsi_tool/web/app.js`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/web/app.js)
- **Spec Reference:** `05-AGREED-SPEC.md` §4 (*"Stage 1, Workshop 1 (sensemaking). Projector mode shows one function per screen with inline guidance and the 'max 2 High' rule enforced"*).
- **Details:**
  1. `save()` never cleared `timer = null` when the 600ms debounce fired. Consequently, `if (timer)` in `flush()` stayed truthy forever after the first edit, sending redundant `PUT` requests and bumping `meta.version` on every action or tab switch.
  2. Calling `changed(true)` in Stage 1 immediately called `render()` $\rightarrow$ `loadDivergence()` before the 600ms debounced `PUT` saved, fetching stale divergence data from the server. Similarly, `stage4()` called `/api/projects/${PID}/validate` without `flush()`.
  3. Stage 1 `groupRow` mutated `v.group_scores[g] ||= {}` during `render()`.
  4. Stage 1 projector mode hid the 3 guiding questions (`FW.functions[f].questions`) until a group clicked *"Score barriers"*, and lacked controls for recording the workshop's agreed `barriers` and `notes` alongside `Agreed priority`.
  5. Custom group names starting with digits or punctuation (e.g. `"1st group"`) were turned into `"_1st_group"`, failing `model.validate()`'s `^[a-z][a-z0-9_]*$` regex on save.

---

### Low Severity (Noted, No Breaking Impact)

- **[LOW] Barrier severity scale difference between v1 `assess.py` (0–1 normalized) and v2 `render.py` (0–3 mean):** Addressed by explicitly labelling `(0–3)` in the `report_md` and `consolidated_md` headers while keeping `assess.py` byte-for-byte untouched.
- **[LOW] Single global `LOCK` in `server.py`:** Appropriate for a single-laptop workshop tool as noted in the spec.

---

## Fixes applied

1. **[`tool/nsi_tool/model.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/model.py):**
   - Fallback to `"project"` in `slug()` when a country string has no ASCII alphanumeric characters so `project_id()` never starts with `"-"`.
   - Hardened `validate()` to check non-empty unique pathway IDs, validate `foresight` and `ai_drafts` list-of-object shapes, and guard against non-dict/non-list types across `meta`, `functions`, `group_scores`, `evidence`, `multilevel`, `maturity`, `portfolio`, and `pathways`.
   - Extended `diff(a, b)` to report changes in `multilevel` entry counts and `foresight` between `ws1` and `ws2`.
2. **[`tool/nsi_tool/stress.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/stress.py):**
   - Updated `check_maturity(d)` to flag `maturity_mismatch` when either `maturity.system` or function-level `maturity.functions` (`F1`, `F3`, `F4`) is in the early phase (`emergence`) with `F1`/`F4` barriers $\ge 2$ and `len(f3) > len(f14)`.
3. **[`tool/nsi_tool/ai.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/ai.py):**
   - Enhanced `resolves(d, ref)` to support direct `portfolio` (`P1`) and `pathways` (`PW1`) IDs, optional `project.` prefix, integer list indices (`multilevel.regime.1`, `functions.F3.barriers.0`), and `stress_results.<check>` lookups.
   - Updated `CITE` regex to allow trailing periods after `[Source: ...]`.
   - Updated `draft()` to compute `stress.run(d)` automatically if `d["stress_results"]` is empty, and wired `kind` (`challenge`, `gaps`, `narrative`) into `messages()`.
4. **[`tool/nsi_tool/render.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/render.py):**
   - Rendered `foresight` under Section 3 and `multilevel`/`foresight` diffs under Section 8 of `report_md(d)`.
   - Fixed `md_to_html(md)` to wrap consecutive `<li>` items in `<ul>...</ul>`.
   - Enriched `ctcn_md(d)` Section 8 with the project's proposed portfolio items and attached `NDC`/`LT-LEDS`/`TNA`/`BTR` evidence citations.
   - Added `consolidated_md(projects)` to generate the cross-country synthesis report once $\ge 2$ maps have `status == "final"`.
5. **[`tool/nsi_tool/server.py`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/server.py):**
   - Added `GET /api/consolidated` (returns `200 text/markdown` when $\ge 2$ projects are `final`, or `409` otherwise).
   - Guarded `PUT /api/projects/<pid>` and `POST /api/projects` against `null`/non-dict `meta`, `workshops`, `multilevel`, and `maturity` fields.
6. **[`tool/nsi_tool/web/app.js`](file:///Users/dietramoppelt/REPOS/nsi/tool/nsi_tool/web/app.js):**
   - Reset `timer = null` in `save()` and gated `loadDivergence()` / Stage 4 `validate` on saved state.
   - Avoided mutating `v.group_scores` during `render()`, displayed inline guiding questions and agreed barriers/notes in Stage 1 projector mode, sanitized custom group keys to match `^[a-z][a-z0-9_]*$`, and added the Stage 1 **Foresight & anticipation** editor.
   - Added Layer B buttons for `challenge`, `gaps`, and `narrative`, rendered `multilevel`/`foresight` in the Stage 3 diff view, and added the Consolidated cross-country report link in Stage 4 Exports.
7. **Tests (`tests/test_*.py`):**
   - Added unit tests covering pathway ID/foresight validation, non-ASCII slug fallback, multilevel/foresight diffs, function-level maturity mismatch, expanded AI citation resolution and `kind` tasks, HTML `<ul>` wrapping, CTCN evidence/portfolio population, and `/api/consolidated`.
