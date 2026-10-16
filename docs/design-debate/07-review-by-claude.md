# Review of agy's fixes (`43e6e26`) against `05-AGREED-SPEC.md`

**Reviewer:** Claude
**Commit reviewed:** `43e6e26` (`agy review + fixes`), with agy's review in [`06-review-by-agy.md`](06-review-by-agy.md)
**Checks after my fixes:** `python3 -m unittest discover -s tests` (44 OK) · `python3 tests/test_smoke.py` (ok) · `node --check tool/nsi_tool/web/app.js` (ok)

## Verdict

Most of agy's fixes are correct and worth keeping. The hardening of `validate()` and the server, the `<ul>` wrapping, the debounce `timer = null` fix, the foresight editor and report section, function-level maturity, and the extra citation forms are all real improvements. I found one scope deviation and two bugs that agy's changes introduced or left in place, and I fixed all three (see below). Nothing agy changed breaks `assess.py`, the v1 fixtures or the smoke test.

## Findings in agy's changes

### 1. [MEDIUM, fixed] Spec deviation: the consolidated cross-country report is phase-2 scope
- **Where:** `render.consolidated_md`, `GET /api/consolidated`, the Stage 4 link, and two tests.
- **Why:** §7 of the spec lists "the cross-country synthesis" under **Out (phase 2)**. §6 and resolved disagreement #10 say the matrix *waits for* 2 or more validated maps. That is a gate on future work, not an MVP deliverable. The implementation also counted `illustrative: true` maps, so finalising the two synthetic fixtures would have produced a "cross-country report" from desk-written data. The spec's ownership argument (disagreement #2) exists to prevent exactly that.
- **Fix:** I removed the function, the route, the UI link and the tests. When phase 2 starts, rebuild it with illustrative maps excluded.

### 2. [MEDIUM, fixed] Bug: Layer B was fed stale Layer A results
- **Where:** `ai.draft()` and `ai.resolves()` both used `d.get("stress_results") or stress.run(d)`.
- **Why:** `stress_results` is stored when someone clicks "Run stress test", and it is not refreshed when the portfolio is edited later. After any edit, the LLM saw outdated findings, and citations such as `stress_results.<check>` were checked against checks that no longer apply. The spec (§5) says the input is "the Layer A results" for the current project.
- **Fix:** Both functions now always call `stress.run(d)`. It is deterministic and cheap. A regression test (`test_stale_stress_results_are_ignored`) covers it.

### 3. [MEDIUM, fixed] Bug and inaccurate claim: the CTCN "NDC link" field listed all evidence
- **Where:** `render.ctcn_md()`, the `ev_links` field.
- **Why:** agy's review says this field is enriched with "`NDC`/`LT-LEDS`/`TNA`/`BTR` evidence citations", but the code listed *every* evidence item, including `other` items such as "Local context" notes. It also inserted titles and excerpts without escaping newlines, which could break the Markdown list.
- **Fix:** The field now filters out `type == "other"` and passes the text through `cell()`. A test assertion was added.

### 4. [LOW, fixed] Group-key regex had a stray empty alternative
`/^[^a-z]+|_+$|/g` had a trailing `|` that matches the empty string. It was harmless (replacing empty with empty), but it was confusing, so I removed it.

### 5. [LOW, not fixed] Remaining nits
- The `model.diff` multilevel entry compares counts only. If an entry is edited but the count stays the same, it reports "niche: 2 → 2 entries". The output is correct but uninformative. Add content-level diffs if workshop facilitators ask for them.
- `stage1()` still mutates during render with `P.foresight ||= []`. This is the same pattern agy removed from `group_scores`. It is harmless because `new_project` and the fixtures always include `foresight`.
- `POST /api/projects` with a v2 body can import a document that already has `status: "final"` and `signed_off_by`. This was the case before agy's changes too. It is defensible for re-importing exported JSON, but it bypasses the WS2 gate. Revisit when authentication arrives (phase 2).
- Non-ASCII country names are still slugged by dropping letters (`Côte d'Ivoire` becomes `c-te-d-ivoire`). Two all-non-Latin names in the same sector would both map to `project-<sector>`, and the second POST would get a 409. `unicodedata` NFKD transliteration would fix most cases. This is low priority because no pilot country is affected.

## Where I disagree with agy's review (06)

| # | agy's claim | My view |
|---|---|---|
| 1 | Missing `foresight` editing, rendering and diffing is **High** | I agree it was a gap, but it is **Medium**. Foresight was stored, validated as part of the snapshot and sent to Layer B, so no data was lost. The fix is good. |
| 2 | The citation checker rejecting `project.`-prefixed or index paths is **High** | **Medium.** A rejected citation fails safe: the draft is marked rejected and nothing uncited reaches the report. The new forms are useful. Accepting bare `P1`/`PW1` IDs is fine because they are unique. |
| 3 | Null `meta`/`workshops` returning 500 is **High** | **Low.** The UI never sends these. The handler already returned a JSON 500 rather than dropping the connection, and nothing was persisted. The guards are still worth having. |
| 4 | The consolidated report is a missing MVP deliverable | **Disagree.** It is phase-2 scope (§7) and it included illustrative maps. Removed; see finding 1. |
| 6 | Function-level maturity | I agree. Including F3 in the early-phase trigger is defensible: under the motors-of-innovation logic, knowledge development and experimentation come before market formation. |
| 8.2 | Stale divergence fetch | I agree with the `!timer` gate. It is safe because `save()` already calls `loadDivergence()` on tab 1 after every successful PUT, so the panel always refreshes. |
| Low | `assess.py` 0–1 versus v2 0–3 severity | I agree that labelling is the right fix, and v1 stays byte-identical. |

## Housekeeping
- Added `data/projects/` to `.gitignore`. Workshop data must never be committed, and nothing under `data/` was tracked.
