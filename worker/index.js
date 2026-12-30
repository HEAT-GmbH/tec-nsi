import { SEED_BUNDLE } from "./_seed_data.js";

const LOGIN_HTML = (err = "") => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TEC NSI Accelerator Preview Login</title><style>body{font-family:system-ui,sans-serif;background:#f3f6f7;color:#17313c;display:grid;place-items:center;min-height:100vh;margin:0}main{background:#fff;border:1px solid #d5e0e4;border-radius:10px;padding:28px;max-width:440px;width:92%;box-shadow:0 6px 24px rgba(0,62,81,.08)}h1{margin:0 0 8px;font-size:20px;color:#003e51}p{margin:0 0 14px;font-size:14px;color:#4a4f5a;line-height:1.5}label{display:block;font-weight:700;font-size:14px;margin-bottom:6px}input{width:100%;box-sizing:border-box;padding:10px;font-size:16px;border:1px solid #4a4f5a;border-radius:6px;margin-bottom:14px}button{background:#003e51;color:#fff;border:0;border-radius:6px;padding:10px 18px;font-size:15px;font-weight:700;cursor:pointer}.err{color:#b42318;font-weight:700;margin-bottom:10px}</style></head><body><main><h1>TEC NSI Accelerator · Gated Preview</h1><p>UNFCCC TEC + EC JRC (CLIMTEC) + NDE Germany discussion prototype. Enter the shared preview access code sent separately (public example data only).</p>${err ? `<p class="err">${err}</p>` : ""}<form method="post" action="/login"><label for="code">Preview access code</label><input id="code" name="code" type="password" required autofocus><button type="submit">Enter preview</button></form></main></body></html>`;

const EXPORTS = {
  json: "application/json",
  csv: "text/csv",
  "functions.csv": "text/csv",
  "report.md": "text/markdown",
  "report.html": "text/html",
  "map.svg": "image/svg+xml",
  "ctcn.md": "text/markdown",
  "ctcn.docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "ctcn-audit.json": "application/json",
  "catalyst-i.md": "text/markdown",
  "catalyst-ii.md": "text/markdown",
  "catalyst-i.json": "application/json",
  "catalyst-ii.json": "application/json",
  "app-ctcn_response.md": "text/markdown",
  "app-ctcn_response.docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "app-gcf_readiness.md": "text/markdown",
  "app-gcf_readiness.docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "app-af_afcia.md": "text/markdown",
  "app-af_afcia.docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "app-gef_pif_cbit.md": "text/markdown",
  "app-gef_pif_cbit.docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "app-eu_global_gateway.md": "text/markdown",
  "app-eu_global_gateway.docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "app-gcf_sap_concept.md": "text/markdown",
  "app-gcf_sap_concept.docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
};

function j(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8" },
  });
}

function getCookie(req, name) {
  const raw = req.headers.get("Cookie") || "";
  for (const part of raw.split(";")) {
    const [k, ...rest] = part.trim().split("=");
    if (k === name) return decodeURIComponent(rest.join("="));
  }
  return "";
}

function computeDivergence(doc) {
  const fmeta = SEED_BUNDLE.framework.functions || {};
  const out = [];
  for (const [fid, f] of Object.entries(doc.functions || {})) {
    const groups = f.group_scores || {};
    const priorities = {};
    const barrier_means = {};
    for (const [g, gs] of Object.entries(groups)) {
      if (gs.priority) priorities[g] = gs.priority;
      const bs = (gs.barriers || []).filter(n => typeof n === "number");
      if (bs.length) barrier_means[g] = +(bs.reduce((a, b) => a + b, 0) / bs.length).toFixed(2);
    }
    const vals = Object.values(barrier_means);
    const spread = vals.length >= 2 ? +(Math.max(...vals) - Math.min(...vals)).toFixed(2) : 0;
    const prioDiff = new Set(Object.values(priorities)).size > 1;
    out.push({ function: fid, name: (fmeta[fid] && fmeta[fid].name) || f.label || fid, priorities, barrier_means, spread, flag: spread >= 1.5 || prioDiff });
  }
  return out;
}

function computeProgressionQA(doc) {
  const fw = SEED_BUNDLE.framework || {};
  const fids = Object.keys(fw.functions || { F1: 1, F2: 1, F3: 1, F4: 1, F5: 1, F6: 1, F7: 1 });
  const fs = doc.functions || {};
  const portfolio = doc.portfolio || [];
  const pathways = doc.pathways || [];
  const ml = doc.multilevel || {};
  const foresight = doc.foresight || [];
  const ws = doc.workshops || {};
  const log = ws.log || [];
  const profiles = fw.goal_profiles || {};
  const gpKey = profiles[doc.goal_profile] ? doc.goal_profile : "balanced";
  const profile = profiles[gpKey] || { weights: { barrier: 3.5, resilience: 2.5, leverage: 2.0, readiness: 2.0 }, boost_functions: [] };
  const w = profile.weights;
  const boost = new Set(profile.boost_functions || []);
  const scenarios = fw.scenarios || {};
  const hitBy = (it, sid) => {
    const s = scenarios[sid] || {};
    return (it.shocks || []).includes(sid) || (s.elements || []).includes(it.element) || (s.cells || []).includes(it.cell);
  };
  const highFns = new Set(fids.filter(f => (fs[f] || {}).priority === "High"));
  const severeFns = new Set(fids.filter(f => ((fs[f] || {}).barriers || []).some(b => typeof b === "number" && b >= 2)));
  const severeOrHigh = fids.filter(f => highFns.has(f) || severeFns.has(f));

  const unval = [];
  for (const lvl of ["landscape", "regime", "niche"]) {
    (ml[lvl] || []).forEach((e, i) => { if (e && e.validation_status === "suggested") unval.push(`multilevel.${lvl}.${i + 1}`); });
  }
  foresight.forEach((e, i) => { if (e && e.validation_status === "suggested") unval.push(`foresight.${i + 1}`); });
  portfolio.forEach(p => { if (p && p.validation_status === "suggested") unval.push(`portfolio.${p.id}`); });
  pathways.forEach(pw => { if (pw && pw.validation_status === "suggested") unval.push(`pathways.${pw.id}`); });

  const checks = [];
  const mk = (id, transition, title, severity, status, items, explanation, fix_hint) => ({ id, transition, title, severity, status, items, explanation, fix_hint });

  const divRows = computeDivergence(doc);
  const flagged = divRows.filter(r => r.flag).map(r => r.function);
  const unexp = flagged.filter(f => !String((fs[f] || {}).notes || "").trim() && !portfolio.some(p => (p.functions || []).includes(f) && ["Intermediation", "Collective agency", "Coordination"].includes(p.element)));
  checks.push(unexp.length
    ? mk("QA-01", "Stage 1 -> Stage 2", "Unresolved stakeholder divergence", "high", "fail", unexp, `Stakeholder groups disagree on ${unexp.join(", ")} without agreed notes or dialogue levers.`, "Record consensus notes in Stage 1 or add an Intermediation / Collective agency item in Stage 2.")
    : mk("QA-01", "Stage 1 -> Stage 2", "Stakeholder divergence addressed", "info", "pass", flagged, flagged.length ? `All ${flagged.length} divergence function(s) addressed.` : "No unresolved divergence flags detected.", ""));

  const uncov = severeOrHigh.filter(f => !portfolio.some(p => (p.functions || []).includes(f)));
  checks.push(uncov.length
    ? mk("QA-02", "Stage 1 -> Stage 2", "Severe barrier coverage gap", "high", "fail", uncov, `High-priority or severe-barrier function(s) ${uncov.join(", ")} have zero Stage 2 items.`, "Map at least one Stage 2 portfolio item to each uncovered function.")
    : mk("QA-02", "Stage 1 -> Stage 2", "Severe barriers covered in Stage 2", "info", "pass", severeOrHigh, `All ${severeOrHigh.length} High/severe function(s) covered.`, ""));

  const resistant = (ml.regime || []).filter(r => r && r.stance === "resistant").map(r => r.actor || "regime actor");
  const hasRegime = portfolio.some(p => p.level === "regime" || (p.functions || []).includes("F6") || p.element === "Coordination");
  checks.push(resistant.length && !hasRegime
    ? mk("QA-03", "Stage 1 -> Stage 2", "Resistant regime actors unaddressed", "medium", "warn", resistant, `Resistant actor(s) (${resistant.join(", ")}) lack regime or F6 legitimation levers.`, "Add a regime-level Instrument, Strategy or F6 process in Stage 2.")
    : mk("QA-03", "Stage 1 -> Stage 2", "Regime alignment check", "info", "pass", resistant, resistant.length ? "Resistant actors paired with regime/F6 levers." : "No unaddressed resistant regime actors.", ""));

  const hasFsLink = portfolio.some(p => (p.shocks || []).length || p.level === "landscape");
  checks.push(foresight.length && !hasFsLink
    ? mk("QA-04", "Stage 1 -> Stage 2", "Foresight drivers unlinked to portfolio shocks", "low", "warn", foresight.slice(0, 4).map(f => f.driver || "driver"), `${foresight.length} foresight driver(s) have no linked Stage 2 shock tags or landscape levers.`, "Tag shock scenarios on exposed Stage 2 items.")
    : mk("QA-04", "Stage 1 -> Stage 2", "Foresight-to-portfolio linkage", "info", "pass", [], foresight.length ? "Foresight drivers linked to portfolio shocks/landscape." : "Add Stage 1 foresight drivers to test future resilience.", ""));

  const highStress = (doc.stress_results || []).filter(r => r.severity === "high").map(r => r.check);
  checks.push(highStress.length && !log.length
    ? mk("QA-05", "Stage 2 -> Stage 3", "High stress-test risks not logged in Workshop 2", "high", "fail", highStress, `${highStress.length} high stress finding(s) (${highStress.join(", ")}) lack a Stage 3 learning log entry.`, "Mitigate or record the room's rationale in Stage 3 learning log.")
    : mk("QA-05", "Stage 2 -> Stage 3", "Stress-test risks tracked", "info", "pass", highStress, highStress.length ? "High stress risks logged in Workshop 2." : "Zero high-severity stress failures.", ""));

  const highItems = portfolio.filter(p => (p.functions || []).some(f => highFns.has(f))).map(p => p.id);
  const inPw = new Set(pathways.flatMap(pw => (pw.phases || []).flatMap(ph => ph.items || [])));
  const unsched = highItems.filter(id => !inPw.has(id));
  checks.push(highItems.length && unsched.length
    ? mk("QA-06", "Stage 2 -> Stage 3", "High-priority portfolio items missing from pathways", "medium", "warn", unsched, `Item(s) ${unsched.join(", ")} cover High functions but sit outside Stage 3 pathways.`, "Place into a Stage 3 phase or log deferral rationale.")
    : mk("QA-06", "Stage 2 -> Stage 3", "High-priority items sequenced in pathways", "info", "pass", highItems, highItems.length ? `All ${highItems.length} High-priority item(s) sequenced.` : "No High-priority items yet.", ""));

  const early = Object.keys((fw.maturity || {}).phases || { emergence: 1 })[0];
  const weak12 = ["F1", "F2"].some(f => Math.max(0, ...((fs[f] || {}).barriers || [0])) >= 2);
  const isEarly = (doc.maturity || {}).system === early || ["F1", "F2", "F3"].some(f => ((doc.maturity || {}).functions || {})[f] === early);
  const byId = Object.fromEntries(portfolio.map(p => [p.id, p]));
  const badPw = (weak12 || isEarly) ? pathways.filter(pw => {
    const p1 = ((pw.phases || [])[0]?.items || []).map(id => byId[id]).filter(Boolean);
    return p1.some(it => (it.functions || []).includes("F3")) && !p1.some(it => (it.functions || []).some(f => f === "F1" || f === "F2"));
  }).map(pw => pw.id) : [];
  checks.push(badPw.length
    ? mk("QA-07", "Stage 2 -> Stage 3", "Premature F3 market scaling in Phase 1", "medium", "warn", badPw, `Pathway(s) ${badPw.join(", ")} scale F3 in Phase 1 before F1/F2 foundations.`, "Add F1/F2 foundation items to Phase 1 or move F3 to Phase 2.")
    : mk("QA-07", "Stage 2 -> Stage 3", "Pathway maturity sequencing coherent", "info", "pass", [], "Phase 1 sequencing respects F1/F2 capability foundations.", ""));

  checks.push(unval.length
    ? mk("QA-08", "Stages 1 -> 3", "Unvalidated pre-filled suggestions pending", "high", "fail", unval, `${unval.length} imported suggestion(s) (${unval.slice(0, 5).join(", ")}) still await workshop validation.`, "Click Validate, Mark adapted, or Reject on every suggested item.")
    : mk("QA-08", "Stages 1 -> 3", "All items workshop-validated (zero pending suggestions)", "info", "pass", [], "No unvalidated pre-filled dropdown suggestions remain.", ""));

  const portfolio_scores = portfolio.filter(it => it && it.id).map(it => {
    const fns = it.functions || [];
    const bRaw = fns.some(f => highFns.has(f)) ? 1.0 : (fns.some(f => severeFns.has(f)) ? 0.75 : (fns.length ? 0.4 : 0.1));
    const bScore = w.barrier * bRaw;
    const hits = Object.keys(scenarios).filter(sid => hitBy(it, sid));
    const shScore = w.resilience * Math.max(0.2, 1.0 - 0.22 * hits.length);
    const levScore = w.leverage * Math.min(1.0, 0.32 * fns.length + (fns.some(f => boost.has(f)) ? 0.25 : 0));
    let rdRaw = it.status === "existing" ? 0.35 : (gpKey === "ctcn_ta" ? 0.35 : 0.2);
    if (String(it.owner || "").trim()) rdRaw += 0.25;
    if (String(it.source || "").trim()) rdRaw += 0.25;
    if (it.validation_status !== "suggested") rdRaw += 0.15;
    const rdScore = w.readiness * Math.min(1.0, rdRaw);
    const total = +Math.max(1.0, Math.min(10.0, bScore + shScore + levScore + rdScore)).toFixed(1);
    const rec_phase = fns.some(f => f === "F1" || f === "F2") ? "Phase 1: Foundation (0-18 mo)" : (fns.some(f => f === "F3" || f === "F5") ? "Phase 2: Scaling & Finance (18-36 mo)" : "Cross-phase Governance / Legitimation");
    return {
      id: it.id, name: it.name || "(unnamed item)", selection_score: total,
      breakdown: { barrier_impact: +bScore.toFixed(1), shock_resilience: +shScore.toFixed(1), leverage: +levScore.toFixed(1), readiness: +rdScore.toFixed(1) },
      shock_count: hits.length, recommended_phase: rec_phase,
      ctcn_candidate: fns.some(f => highFns.has(f) || severeFns.has(f)) && it.status === "proposed",
      validation_status: it.validation_status || "validated",
    };
  }).sort((a, b) => b.selection_score - a.selection_score || a.id.localeCompare(b.id));

  const qaMap = Object.fromEntries(checks.map(c => [c.id, c]));
  const scoredFns = fids.filter(f => ((fs[f] || {}).barriers || []).length).length;
  let p1 = Math.round(14 * (scoredFns / 7)) + (Object.values(fs).some(v => Object.keys(v.group_scores || {}).length >= 2) ? 6 : 0) + (["landscape", "regime", "niche"].some(k => (ml[k] || []).length) ? 5 : 0) + (ws.ws1 ? 5 : 0);
  let p2 = Math.min(15, 3 * portfolio.length) + ((doc.stress_results || []).length ? 8 : 0) + (qaMap["QA-02"].status === "pass" ? 7 : 0) + (qaMap["QA-03"].status === "pass" ? 5 : 0);
  const dec = doc.ctcn_decisions || {};
  let p3 = (inPw.size ? 12 : 0) + (qaMap["QA-06"].status === "pass" && qaMap["QA-07"].status === "pass" ? 8 : 0) + (qaMap["QA-08"].status === "pass" ? 5 : 0) + (ws.ws2 ? 5 : 0) + ((String(dec.objective || "").trim() || (dec.portfolio_ids || []).length) ? 5 : 0);
  const readiness = Math.min(100, p1 + p2 + p3);

  const stageMap = { "QA-01": 1, "QA-02": 2, "QA-03": 2, "QA-04": 2, "QA-05": 3, "QA-06": 3, "QA-07": 3, "QA-08": 2 };
  const actions = checks.filter(c => c.status !== "pass").map(c => ({
    id: c.id, impact_score: c.severity === "high" ? 9.5 : (c.severity === "medium" ? 8.4 : 7.2),
    target_stage: stageMap[c.id] || 2, title: c.title, why: c.explanation, next_step: c.fix_hint,
  }));
  if (!ws.ws1) actions.push({ id: "GOAL-WS1", impact_score: 8.8, target_stage: 1, title: "Freeze Workshop 1 baseline snapshot", why: "Locks the diagnosis for WS1 -> WS2 tracking.", next_step: "Review Stage 1 and press Freeze WS1." });
  if (portfolio.length && !(doc.stress_results || []).length) actions.push({ id: "GOAL-STRESS", impact_score: 8.7, target_stage: 2, title: "Run deterministic Stage 2 stress test", why: "Checks single-instrument traps, maturity fit and shocks.", next_step: "Open Stage 2 and press Run stress test." });
  if (!pathways.length) actions.push({ id: "GOAL-PW", impact_score: 8.6, target_stage: 3, title: "Sequence top-scored items into a Stage 3 pathway", why: "Builds an actionable 12-36 month national transition roadmap.", next_step: "Open Stage 3 and insert a phase template or add items." });
  if (!(String(dec.objective || "").trim() && (dec.portfolio_ids || []).length)) actions.push({ id: "GOAL-CTCN", impact_score: 8.3, target_stage: 6, title: "Select priority levers for the editable CTCN Annex 3 request", why: "Connects validated priorities to international technical assistance.", next_step: "Open CTCN request tab and select priority items." });
  actions.sort((a, b) => b.impact_score - a.impact_score || a.id.localeCompare(b.id));

  // CTCN 0-100 readiness rubric
  const datedEv = (doc.evidence || []).filter(e => String(e.url || "").startsWith("http") && (e.accessed || e.date)).length;
  const c1 = Math.min(20, Math.round(10 * (scoredFns / 7)) + Math.min(10, 3 * datedEv));
  const selIds = new Set(dec.portfolio_ids || []);
  const objStr = String(dec.objective || "").trim();
  const c2 = (objStr.length >= 20 ? 10 : (objStr ? 4 : 0)) + Math.min(10, 5 * selIds.size);
  const tgt = selIds.size ? portfolio.filter(p => selIds.has(p.id)) : portfolio;
  const owned = tgt.filter(p => String(p.owner || "").trim()).length;
  const c3 = Math.min(20, Math.round(14 * (tgt.length ? owned / tgt.length : 0)) + (tgt.some(p => p.level === "regime" || (p.functions || []).includes("F6")) ? 6 : 0));
  const c4 = (inPw.size ? 8 : 0) + ((doc.stress_results || []).length ? 6 : 0) + (log.length ? 6 : 0);
  const c5 = (ws.ws1 ? 7 : 0) + (ws.ws2 ? 7 : 0) + (!unval.length ? 6 : 0);
  const cScore = Math.min(100, c1 + c2 + c3 + c4 + c5);
  const ctcn_readiness = {
    score: cScore,
    grade: cScore >= 80 ? "Submission-ready draft (awaiting NDE review)" : (cScore >= 60 ? "Strong working draft" : "Early scoping draft"),
    criteria: [
      { name: "Problem-to-barrier traceability", score: c1, max: 20, status: c1 >= 16 ? "pass" : "warn", hint: c1 < 16 ? "Cite dated public URLs in Stage 0 and complete F1-F7 scoring." : "Traced to dated public sources." },
      { name: "Prioritized TA objective & selected actions", score: c2, max: 20, status: c2 >= 15 ? "pass" : "warn", hint: c2 < 15 ? "Draft a TA objective (>=20 chars) and select 2+ actions on CTCN tab." : "Objective and actions selected." },
      { name: "National institutional owners & governance", score: c3, max: 20, status: c3 >= 16 ? "pass" : "warn", hint: c3 < 16 ? "Assign national owners and include a regime/F6 lever." : "Owners and governance covered." },
      { name: "Sequenced pathway & stress-test backing", score: c4, max: 20, status: c4 >= 14 ? "pass" : "warn", hint: c4 < 14 ? "Schedule Stage 3 phases, run stress test and log Workshop 2 decisions." : "Backed by pathway and stress test." },
      { name: "Workshop validation & NDE safeguards", score: c5, max: 20, status: c5 >= 14 ? "pass" : "warn", hint: c5 < 14 ? "Freeze WS1/WS2 and validate all pre-filled suggestions." : "Validated; NDE signature kept blank." },
    ],
    advisory_note: "Deterministic readiness rubric for workshop quality assurance; never constitutes NDE sign-off or CTCN eligibility approval.",
  };

  const fails = checks.filter(c => c.status === "fail").length;
  const warns = checks.filter(c => c.status === "warn").length;
  return {
    goal_profile: gpKey,
    summary: { overall: fails ? "action_required" : (warns ? "review_warnings" : "coherent"), passed: checks.length - fails - warns, warnings: warns, failures: fails, total: checks.length, stage1_to_2_ready: !checks.some(c => c.transition === "Stage 1 -> Stage 2" && c.status === "fail"), stage2_to_3_ready: !checks.some(c => c.transition === "Stage 2 -> Stage 3" && c.status === "fail"), unvalidated_suggestions: unval.length, readiness_score: readiness, ctcn_readiness_score: cScore },
    checks,
    goal_guidance: {
      readiness_score: readiness,
      pillars: { diagnosis: { score: p1, max: 30, label: "Stage 1 Diagnosis" }, portfolio: { score: p2, max: 35, label: "Stage 2 Portfolio & Stress" }, pathway_ctcn: { score: p3, max: 35, label: "Stage 3-4 Pathway & CTCN" } },
      top_actions: actions.slice(0, 4),
      advisory_note: "Goal-seeking guidance and 1-10 selection scores are transparent deterministic workshop aids; final selection and sign-off remain strictly with the NDE and national stakeholders.",
    },
    portfolio_scores,
    ctcn_readiness,
  };
}

function recomputeGoodPractices(doc, baseGP) {
  const fw = SEED_BUNDLE.framework || {};
  const fs = doc.functions || {};
  const portfolio = doc.portfolio || [];
  const ml = doc.multilevel || {};
  const rows = ((fw.grid || {}).rows) || [["Instruments", "Strategies", "Programmes"], ["Investment", "Action plans", "Projects"], ["Processes", "Intermediation", "Services"]];
  const cellRow = {};
  rows.forEach((r, idx) => r.forEach(c => { cellRow[c] = idx; }));
  const highFns = new Set(Object.keys(fs).filter(f => (fs[f] || {}).priority === "High"));
  const severeFns = new Set(Object.keys(fs).filter(f => ((fs[f] || {}).barriers || []).some(b => typeof b === "number" && b >= 2)));
  const severeOrHigh = new Set([...highFns, ...severeFns]);
  const coveredNow = new Set(portfolio.flatMap(p => p.functions || []));
  const uncovNow = new Set([...severeOrHigh].filter(f => !coveredNow.has(f)));
  const rowsNow = new Set(portfolio.map(p => cellRow[p.cell]).filter(r => r !== undefined));
  const resistant = (ml.regime || []).some(r => r && r.stance === "resistant");
  const hasRegimeNow = portfolio.some(p => p.level === "regime" || (p.functions || []).includes("F6") || p.element === "Coordination");
  const profiles = fw.goal_profiles || {};
  const gpKey = profiles[doc.goal_profile] ? doc.goal_profile : "balanced";
  const boost = new Set((profiles[gpKey] || {}).boost_functions || []);
  const rowLabels = ["Row 1 (Rules/Strategies)", "Row 2 (Investment/Projects)", "Row 3 (Processes/Services)"];

  const out = structuredClone(baseGP);
  if (out.stage2 && Array.isArray(out.stage2.portfolio)) {
    out.stage2.portfolio = out.stage2.portfolio.map(cand => {
      const cfns = new Set(cand.functions || []);
      const newly = [...cfns].filter(f => uncovNow.has(f)).sort();
      const coversHigh = [...cfns].filter(f => highFns.has(f)).sort();
      const cRow = cellRow[cand.cell];
      const fillsRow = cRow !== undefined && !rowsNow.has(cRow);
      const fixesQa02 = uncovNow.size > 0 && [...uncovNow].every(f => cfns.has(f));
      const fixesQa03 = resistant && !hasRegimeNow && (cand.level === "regime" || cfns.has("F6") || cand.element === "Coordination");
      const p2Gain = (Math.min(15, 3 * (portfolio.length + 1)) - Math.min(15, 3 * portfolio.length)) + (fixesQa02 ? 7 : 0) + (fixesQa03 ? 5 : 0);
      const qaResolved = [];
      if (fixesQa02) qaResolved.push("QA-02");
      if (fixesQa03) qaResolved.push("QA-03");
      const parts = [];
      if (p2Gain > 0) parts.push(`+${p2Gain} Readiness pts`);
      if (qaResolved.length) parts.push("Closes " + qaResolved.join(", "));
      if (newly.length) parts.push("Closes severe gap: " + newly.join(", "));
      else if (coversHigh.length) parts.push("Reinforces High: " + coversHigh.join(", "));
      if (fillsRow) parts.push(`Fills empty grid row (${rowLabels[cRow] || "Row " + (cRow + 1)})`);
      if (!parts.length) parts.push(`Broadens portfolio diversity (${[...cfns].sort().join(", ") || "cross-cutting"})`);
      const bonus = [...cfns].some(f => boost.has(f)) ? 0.5 : 0;
      const baseScore = typeof cand.selection_score === "number" ? cand.selection_score : 7.0;
      return {
        ...cand,
        selection_score: +Math.max(1.0, Math.min(10.0, baseScore + bonus)).toFixed(1),
        what_if: { readiness_delta: p2Gain, qa_resolved: qaResolved, newly_covered: newly, covers_high: coversHigh, fills_empty_row: fillsRow, summary: parts.join(" | ") },
      };
    }).sort((a, b) => b.selection_score - a.selection_score || a.id.localeCompare(b.id));
  }
  return out;
}

function recomputeCtcn(doc, baseCtcn) {
  const out = structuredClone(baseCtcn);
  const dec = doc.ctcn_decisions || {};
  const overrides = doc.ctcn || {};
  const fields = out.fields;
  if (dec.climate_objective) fields.climate_objective = dec.climate_objective + " (pre-filled from selection; NDE to confirm)";
  if (dec.pow_area || (dec.enablers && dec.enablers.length)) {
    const area = dec.pow_area || "National Systems of Innovation";
    const enab = (dec.enablers && dec.enablers.length ? dec.enablers : ["National Systems of Innovation (NSI)"]).join(", ");
    fields.pow_contribution = `${area} transformation area; Enabler(s): ${enab}. NDE to validate.`;
  }
  if (dec.objective && dec.objective.trim()) fields["assistance.objective"] = dec.objective.trim();
  const selIds = new Set(dec.portfolio_ids || []);
  const selItems = (doc.portfolio || []).filter(p => selIds.has(p.id));
  const actLines = [];
  if (dec.ta_modalities && dec.ta_modalities.length) actLines.push("Assistance modalities: " + dec.ta_modalities.join("; "));
  if (selItems.length) actLines.push(selItems.map(i => `${i.id} (${i.name || i.element})`).join("\n"));
  if (actLines.length) fields["assistance.activities"] = actLines.join("\n");
  if (dec.deliverables && dec.deliverables.length) fields["assistance.deliverables"] = dec.deliverables.join("\n");
  if (dec.timeframe) fields.timeframe = dec.timeframe;
  if (dec.gender_measures && dec.gender_measures.length) fields.gender_cobenefits = "Gender and inclusiveness commitments (NDE to confirm):\n" + dec.gender_measures.map(g => "- " + g).join("\n");
  if (typeof dec.incubator_needed === "boolean") fields.incubator_support = dec.incubator_needed ? "Requested: CTCN Request Incubator scoping support recommended for early-stage design (NDE to confirm)." : "Not requested at this stage (NDE to confirm).";
  if (dec.nda_coordination) fields.gcf_readiness = `Readiness and NDA coordination status: ${dec.nda_coordination}. See Readiness Programme overview: https://www.greenclimate.fund/readiness (accessed 2026-12-05). No funding commitment implied.`;
  const atts = (doc.attachments || []).filter(a => a && a.filename);
  if (atts.length) {
    const extra = atts.map((a, i) => `Attachment A${i + 1} [${a.category || "Supporting file"}]: ${a.filename} (linked: ${(a.linked_functions || []).join(", ") || "general"}). ${(a.summary || a.excerpt || "").slice(0, 220)}`).join("\n");
    if (!String(fields.background_documents || "").includes("Attachment A1")) {
      fields.background_documents = (fields.background_documents || "") + "\n" + extra;
    }
  }
  for (const [k, v] of Object.entries(overrides)) {
    if (k in fields && !k.startsWith("nde.") && !k.startsWith("applicant.") && !k.startsWith("nde_signature.")) fields[k] = v;
  }
  return out;
}

function recomputeApplications(doc, baseApps) {
  const out = structuredClone(baseApps);
  const dec = doc.ctcn_decisions || {};
  const atts = (doc.attachments || []).filter(a => a && a.filename);
  const gp = doc.goal_profile || "balanced";
  const sector = (doc.meta || {}).sector || "";
  const isAdapt = (dec.climate_objective === "Adaptation") || sector === "water_resilience" || sector === "ews";
  if (Array.isArray(out.fit_matrix)) {
    out.fit_matrix = out.fit_matrix.map(r => {
      let score = r.fit_score;
      if (r.id === "ctcn_response") score = gp === "ctcn_ta" ? 9.6 : 9.3;
      if (r.id === "af_afcia") score = isAdapt ? 9.1 : 5.8;
      if (r.id === "gcf_sap_concept" && gp === "ndc_investment") score = 8.5;
      return { ...r, fit_score: score };
    }).sort((a, b) => b.fit_score - a.fit_score || a.id.localeCompare(b.id));
  }
  const objText = (dec.objective || "").trim();
  const attText = atts.map((a, i) => `- **Attachment A${i + 1} (${a.category || "Supporting file"})**: ${a.filename} (linked: ${(a.linked_functions || []).join(", ") || "general"})`).join("\n");
  for (const draft of Object.values(out.drafts || {})) {
    if (objText && draft.sections && draft.sections[0]) {
      draft.sections[0].body = draft.sections[0].body.replace(/(Objective: )[^\n]+/, `$1${objText}`);
      draft.markdown = draft.markdown.replace(/(Objective: )[^\n]+/, `$1${objText}`);
    }
    if (attText && draft.sections && draft.sections.length) {
      const last = draft.sections[draft.sections.length - 1];
      if (!last.body.includes("Attachment A1")) {
        last.body += "\n" + attText;
        draft.markdown += "\n### Attached National Supporting Files\n\n" + attText + "\n";
      }
    }
  }
  return out;
}

async function handleApi(request, parts) {
  const method = request.method;
  if (method === "GET" && parts.length === 1 && parts[0] === "framework") return j(SEED_BUNDLE.framework);
  if (method === "GET" && parts.length === 1 && parts[0] === "technologies") return j(SEED_BUNDLE.technologies);
  if (method === "GET" && parts.length === 1 && parts[0] === "evidence-citations") {
    return new Response(SEED_BUNDLE.evidence_citations, { headers: { "Content-Type": "text/plain; charset=utf-8" } });
  }
  if (parts.length === 1 && parts[0] === "projects") {
    if (method === "GET") return j(SEED_BUNDLE.projects_list);
    return j({ error: "Preview staging is read-only for new project creation; run locally for multi-case persistence." }, 403);
  }
  if (parts[0] !== "projects" || parts.length < 2) return j({ error: "not found" }, 404);

  const pid = parts[1];
  const rest = parts.slice(2);
  const doc = SEED_BUNDLE.projects[pid];
  const comp = SEED_BUNDLE.computed[pid];
  if (!doc || !comp) return j({ error: "no such project" }, 404);

  if (rest.length === 0) {
    if (method === "GET") return j(doc);
    if (method === "PUT") {
      const body = await request.json().catch(() => ({}));
      const merged = { ...doc, ...body, meta: { ...doc.meta, version: (doc.meta.version || 1) + 1 } };
      return j(merged);
    }
  }
  if (method === "GET" && rest.length === 1) {
    if (rest[0] === "public-evidence") return j(comp.public_evidence);
    if (rest[0] === "good-practices") return j(comp.good_practices);
    if (rest[0] === "progression-qa") return j(comp.progression_qa);
    if (rest[0] === "context") return j(comp.context);
    if (rest[0] === "ctcn") return j(comp.ctcn);
    if (rest[0] === "applications") return j(comp.applications);
    if (rest[0] === "divergence") return j(computeDivergence(doc));
    if (rest[0] === "validate") return j({ errors: [] });
  }
  if (method === "POST" && rest.length === 1) {
    if (rest[0] === "progression-qa") {
      const body = await request.json().catch(() => null);
      return j(computeProgressionQA(body && body.functions ? body : doc));
    }
    if (rest[0] === "good-practices") {
      const body = await request.json().catch(() => null);
      return j(body && body.functions ? recomputeGoodPractices(body, comp.good_practices) : comp.good_practices);
    }
    if (rest[0] === "divergence") {
      const body = await request.json().catch(() => null);
      return j(computeDivergence(body && body.functions ? body : doc));
    }
    if (rest[0] === "ctcn") {
      const body = await request.json().catch(() => null);
      return j(body && body.functions ? recomputeCtcn(body, comp.ctcn) : comp.ctcn);
    }
    if (rest[0] === "applications") {
      const body = await request.json().catch(() => null);
      return j(body && body.functions ? recomputeApplications(body, comp.applications) : comp.applications);
    }
  }
  if (method === "POST" && rest.length === 1 && rest[0] === "stress") return j(comp.stress);
  if (method === "POST" && rest.length === 2 && rest[0] === "snapshot") {
    const ws = rest[1];
    const snap = structuredClone(doc);
    snap.meta.status = ws;
    snap.workshops[ws] = { at: new Date().toISOString(), note: "Preview snapshot", data: {} };
    return j(snap);
  }
  if (method === "GET" && rest.length === 2 && rest[0] === "export" && EXPORTS[rest[1]]) {
    const kind = rest[1];
    if (kind.endsWith(".docx")) {
      const bin = Uint8Array.from(atob(comp.exports[kind]), c => c.charCodeAt(0));
      return new Response(bin, {
        headers: { "Content-Type": EXPORTS[kind], "Content-Disposition": `attachment; filename="${pid}-${kind}"` },
      });
    }
    return new Response(comp.exports[kind], {
      headers: { "Content-Type": EXPORTS[kind] + "; charset=utf-8" },
    });
  }
  if (method === "POST" && rest.length === 1 && rest[0] === "ai") {
    return j({ error: "AI layer is off in gated staging preview (deterministic mode)." }, 404);
  }
  return j({ error: "not found" }, 404);
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/healthz") {
      return j({ ok: true, mode: "cloudflare-worker-gated" });
    }

    // 1. Cloudflare Access Email OTP verification (edge-injected headers)
    const cfEmail = (request.headers.get("Cf-Access-Authenticated-User-Email") || "").trim().toLowerCase();
    const cfJwt = (request.headers.get("Cf-Access-Jwt-Assertion") || "").trim();
    const allowRaw = (env.NSI_ACCESS_ALLOWLIST || "").trim();
    if (allowRaw) {
      const allow = allowRaw.split(",").map(s => s.trim().toLowerCase()).filter(Boolean);
      if (!cfEmail || !allow.includes(cfEmail)) {
        return j({ error: "Access restricted to allowlisted CLIMTEC review emails" }, 403);
      }
    }
    const cfAuthed = Boolean(cfEmail && cfJwt);

    // 2. Fallback shared access code gate (skipped when Cloudflare Access OTP already verified the user)
    const expected = (env.NSI_ACCESS_CODE || "").trim();
    // Signed-in visitors who open or bookmark /login go to the app instead of a missing page or a second form
    const hasCode = Boolean(expected) && getCookie(request, "nsi_access") === expected;
    if (url.pathname === "/login" && request.method === "GET" && (cfAuthed || hasCode || !expected)) {
      return Response.redirect(url.origin + "/?logos=text", 302);
    }
    if (expected && !cfAuthed) {
      if (url.pathname === "/login") {
        if (request.method === "GET") {
          return new Response(LOGIN_HTML(), { headers: { "Content-Type": "text/html; charset=utf-8" } });
        }
        if (request.method === "POST") {
          const ctype = request.headers.get("Content-Type") || "";
          let supplied = "";
          if (ctype.includes("application/json")) {
            try { supplied = String((await request.json()).code || "").trim(); } catch {}
          } else {
            const fd = await request.formData();
            supplied = String(fd.get("code") || "").trim();
          }
          if (supplied && supplied === expected) {
            const cookie = `nsi_access=${encodeURIComponent(expected)}; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=86400`;
            return new Response(null, { status: 302, headers: { Location: "/?logos=text", "Set-Cookie": cookie } });
          }
          return new Response(LOGIN_HTML("Invalid access code. Please check the code shared separately."), {
            status: 401,
            headers: { "Content-Type": "text/html; charset=utf-8" },
          });
        }
      }
      const hdr = (request.headers.get("X-NSI-Access") || "").trim();
      const ck = getCookie(request, "nsi_access");
      if (hdr !== expected && ck !== expected) {
        if (url.pathname.startsWith("/api/")) return j({ error: "Access code required" }, 401);
        return Response.redirect(url.origin + "/login", 302);
      }
    }

    // Default to neutral text-only institutional header until UNFCCC & EC JRC clear partner logos
    if (cfAuthed && url.pathname === "/" && !url.searchParams.has("logos")) {
      return Response.redirect(url.origin + "/?logos=text", 302);
    }

    if (url.pathname.startsWith("/api/")) {
      const parts = url.pathname.slice(5).split("/").filter(Boolean);
      return handleApi(request, parts);
    }
    if (url.pathname === "/toolkit") {
      return env.ASSETS.fetch(new Request(url.origin + "/toolkit/index.html", request));
    }
    // The workbench is the start page, the full editor (index.html) lives at /editor
    if (url.pathname === "/") return env.ASSETS.fetch(new Request(url.origin + "/workbench", request));
    if (url.pathname === "/editor") return env.ASSETS.fetch(new Request(url.origin + "/", request));
    return env.ASSETS.fetch(request);
  },
};
