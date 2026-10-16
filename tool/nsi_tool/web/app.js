// NSI mapping web UI: vanilla ES6, no build step. Talks to the JSON API in server.py.
"use strict";
let FW = null, P = null, PID = null, TAB = 0, FOCUS_F = 0, SEL_ITEM = null, timer = null;
const $ = (s) => document.querySelector(s);
const FIDS = () => Object.keys(FW.functions);

// h("tag", {attrs/on*}, ...children) builds DOM without innerHTML (no injection from project data).
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (v === true) el.setAttribute(k, "");
    else if (v !== false && v != null) el.setAttribute(k, v);
  }
  for (const c of kids.flat(Infinity)) if (c != null && c !== false) el.append(c.nodeType ? c : String(c));
  return el;
}
const opt = (v, label, sel, dis) => h("option", { value: v, selected: v === sel, disabled: dis }, label ?? v);
function select(values, cur, onchange, attrs) {
  return h("select", { ...attrs, onchange: (e) => onchange(e.target.value) }, values.map((v) => (Array.isArray(v) ? opt(v[0], v[1], cur) : opt(v, v, cur))));
}
function input(cur, onchange, attrs) {
  return h("input", { type: "text", value: cur ?? "", ...attrs, oninput: (e) => onchange(e.target.value) });
}
function textarea(cur, onchange) {
  const t = h("textarea", { oninput: (e) => onchange(e.target.value) });
  t.value = cur ?? "";
  return t;
}

async function api(method, path, body) {
  const r = await fetch(path, { method, headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  const ct = r.headers.get("Content-Type") || "";
  const data = ct.startsWith("application/json") ? await r.json() : await r.text();
  if (!r.ok) throw Object.assign(new Error(data.error || r.statusText), { data });
  return data;
}
function showErrors(e) {
  const box = $("#errors");
  box.replaceChildren();
  if (!e) return;
  box.append(h("strong", {}, e.message), h("ul", {}, (e.data?.errors || []).map((x) => h("li", {}, x))));
}

// ---- save ----
function changed(rerender = false) {
  $("#save").textContent = "unsaved…";
  clearTimeout(timer);
  timer = setTimeout(save, 600);
  if (rerender) render();
}
async function save() {
  timer = null;
  try {
    const d = await api("PUT", `/api/projects/${PID}`, P);
    P.meta = d.meta;
    $("#save").textContent = `saved v${d.meta.version}`;
    $("#save").className = "";
    showErrors(null);
    if (TAB === 1) loadDivergence();
  } catch (e) {
    $("#save").textContent = "not saved";
    $("#save").className = "err";
    showErrors(e);
  }
}
async function flush() { if (timer) { clearTimeout(timer); timer = null; await save(); } }
async function action(method, path, body) {
  await flush();
  try { const r = await api(method, path, body); showErrors(null); return r; } catch (e) { showErrors(e); throw e; }
}
async function reload() { P = await api("GET", `/api/projects/${PID}`); render(); }

// ---- helpers ----
const highCount = (getter) => FIDS().filter((f) => getter(f) === "High").length;
function prioritySelect(cur, getter, onchange, allowEmpty = false) {
  // Max-2-High rule enforced live: High is disabled once two other functions are High.
  const full = highCount(getter) >= FW.max_high && cur !== "High";
  return h("select", { onchange: (e) => onchange(e.target.value) }, allowEmpty ? opt("", "–", cur || "") : "", ["High", "Medium", "Low"].map((v) => opt(v, v, cur, v === "High" && full)));
}
function barrierEditor(f, list, setList) {
  const qs = FW.functions[f].questions;
  if (!list || !list.length) return h("button", { onclick: () => { setList(qs.map(() => 0)); changed(true); } }, "Score barriers");
  return h("div", {}, qs.map((q, i) => h("div", {}, select([0, 1, 2, 3].map((v) => [String(v), String(v)]), String(list[i] ?? 0), (v) => { list[i] = +v; changed(); }), " ", h("span", { class: "hint" }, `not met: ${q}`))),
    h("button", { onclick: () => { setList([]); changed(true); } }, "Clear"));
}
const nextId = (prefix, arr) => prefix + (Math.max(0, ...arr.map((x) => +String(x.id).replace(/\D/g, "") || 0)) + 1);
const groups = () => [...new Set([...FW.stakeholder_groups, ...FIDS().flatMap((f) => Object.keys(P.functions[f].group_scores || {}))])];
const frozen = (ws) => !!P.workshops[ws];

// ---- tabs ----
const TABS = [["0 Evidence pack", stage0], ["1 Workshop 1", stage1], ["2 Portfolio & stress", stage2], ["3 Workshop 2", stage3], ["4 Validation", stage4], ["Map & report", mapTab]];
function render() {
  $("#tabs").replaceChildren(...TABS.map(([name], i) => h("button", { role: "tab", "aria-selected": String(i === TAB), onclick: () => { TAB = i; render(); } }, name)));
  const m = P.meta;
  $("#badges").replaceChildren(h("span", { class: "badge" }, `status: ${m.status}`), m.illustrative ? h("span", { class: "badge ill" }, "ILLUSTRATIVE") : "");
  $("#main").replaceChildren(...[].concat(TABS[TAB][1]()));
  if (TAB === 1 && !timer) loadDivergence();
}

function stage0() {
  const s = FW.sectors[P.meta.sector];
  return [
    h("section", {}, h("h2", {}, `${P.meta.country}: ${s.name}`), h("p", {}, h("em", {}, "Why this sector: "), s.why),
      h("label", {}, h("input", { type: "checkbox", checked: !!P.meta.illustrative, onchange: (e) => { P.meta.illustrative = e.target.checked; changed(true); } }), " Illustrative (not country data)")),
    h("section", {}, h("h2", {}, "Evidence pack"), h("p", { class: "hint" }, "Excerpts from the NDC, LT-LEDS, TNA and BTR. Cite evidence IDs in the function scores."),
      h("table", {}, h("tr", {}, ["ID", "Type", "Title", "Excerpt", ""].map((x) => h("th", {}, x))),
        P.evidence.map((e, i) => h("tr", {}, h("td", {}, e.id), h("td", {}, select(FW.evidence_types, e.type, (v) => { e.type = v; changed(); })),
          h("td", {}, input(e.title, (v) => { e.title = v; changed(); })), h("td", {}, textarea(e.excerpt, (v) => { e.excerpt = v; changed(); })),
          h("td", {}, h("button", { onclick: () => { P.evidence.splice(i, 1); changed(true); } }, "Remove"))))),
      h("button", { onclick: () => { P.evidence.push({ id: nextId("E", P.evidence), type: "NDC", title: "", excerpt: "" }); changed(true); } }, "Add evidence")),
    h("section", {}, h("h2", {}, "Draft F1–F7 scores"), h("p", { class: "hint" }, `Max ${FW.max_high} High. Barrier 0 = none … 3 = severe.`),
      h("table", {}, h("tr", {}, ["Function", "Priority", "Barriers", "Evidence IDs", "Notes"].map((x) => h("th", {}, x))),
        FIDS().map((f) => { const v = P.functions[f]; return h("tr", {}, h("td", {}, h("strong", {}, f), " ", FW.functions[f].name),
          h("td", {}, prioritySelect(v.priority, (g) => P.functions[g].priority, (x) => { v.priority = x; changed(true); })),
          h("td", {}, barrierEditor(f, v.barriers, (l) => (v.barriers = l))),
          h("td", {}, input(v.evidence.join(", "), (x) => { v.evidence = x.split(",").map((s) => s.trim()).filter(Boolean); changed(); }, { placeholder: "E1, E2" })),
          h("td", {}, textarea(v.notes, (x) => { v.notes = x; changed(); }))); }))),
  ];
}

function stage1() {
  const f = FIDS()[FOCUS_F], v = P.functions[f], qs = FW.functions[f].questions;
  const groupRow = (g) => {
    const gs = v.group_scores[g] || {};
    return h("tr", {}, h("th", {}, g),
      h("td", {}, prioritySelect(gs.priority, (x) => P.functions[x].group_scores?.[g]?.priority, (x) => { (v.group_scores[g] ||= {}).priority = x || null; changed(true); }, true)),
      h("td", {}, barrierEditor(f, gs.barriers, (l) => ((v.group_scores[g] ||= {}).barriers = l))));
  };
  const projector = h("section", { class: "projector" },
    h("div", {}, h("button", { disabled: FOCUS_F === 0, onclick: () => { FOCUS_F--; render(); } }, "◀ Prev"), ` ${FOCUS_F + 1} / 7 `,
      h("button", { disabled: FOCUS_F === 6, onclick: () => { FOCUS_F++; render(); } }, "Next ▶")),
    h("h2", {}, `${f} ${FW.functions[f].name}`),
    h("p", { class: "hint" }, `Each stakeholder group scores separately. Max ${FW.max_high} High per group. Guiding questions (score 0 = met … 3 = severe barrier when NOT met):`),
    h("ol", { class: "hint" }, qs.map((q) => h("li", {}, q))),
    v.evidence?.length ? h("p", { class: "hint" }, h("strong", {}, "Stage 0 evidence: "), v.evidence.join(", ")) : "",
    h("table", {}, h("tr", {}, h("th", {}, "Group"), h("th", {}, "Priority"), h("th", {}, "Barriers")), groups().map(groupRow)),
    h("form", { onsubmit: (e) => { e.preventDefault(); const k = e.target.g.value.trim().toLowerCase().replace(/[^a-z0-9_]+/g, "_").replace(/^[^a-z]+|_+$|/g, ""); if (k) { v.group_scores[k] ||= {}; changed(true); } } },
      h("input", { name: "g", placeholder: "add group, e.g. finance" }), h("button", {}, "Add group")),
    h("div", {}, h("p", {}, h("strong", {}, "Agreed priority: "), prioritySelect(v.priority, (x) => P.functions[x].priority, (x) => { v.priority = x; changed(true); })),
      h("div", {}, h("strong", {}, "Agreed barriers: "), barrierEditor(f, v.barriers, (l) => (v.barriers = l))),
      h("p", {}, h("strong", {}, "Agreed notes: "), input(v.notes, (x) => { v.notes = x; changed(); }, { placeholder: "Workshop consensus notes" }))));
  const ml = P.multilevel, L = (name, fields, make) => h("div", {}, h("h3", {}, name[0].toUpperCase() + name.slice(1)), h("p", { class: "hint" }, FW.levels.values[name]),
    ml[name].map((e, i) => h("div", {}, fields.map(([k, kind]) => kind === "text" ? input(e[k], (x) => { e[k] = x; changed(); }, { placeholder: k }) : select(kind, e[k], (x) => { e[k] = x; changed(); })),
      h("button", { onclick: () => { ml[name].splice(i, 1); changed(true); } }, "Remove"))),
    h("button", { onclick: () => { ml[name].push(make()); changed(true); } }, `Add ${name} item`));
  const fsList = (P.foresight ||= []);
  const foresightSec = h("section", {}, h("h2", {}, "Foresight & anticipation"),
    h("p", { class: "hint" }, "External drivers, time horizons and implications for the sector."),
    fsList.map((e, i) => h("div", { class: "cols" },
      input(e.driver, (x) => { e.driver = x; changed(); }, { placeholder: "driver / trend" }),
      input(e.horizon, (x) => { e.horizon = x; changed(); }, { placeholder: "horizon (e.g. 2030)" }),
      input(e.implication, (x) => { e.implication = x; changed(); }, { placeholder: "implication for portfolio" }),
      h("button", { onclick: () => { fsList.splice(i, 1); changed(true); } }, "Remove"))),
    h("button", { onclick: () => { fsList.push({ driver: "", horizon: "2030", implication: "" }); changed(true); } }, "Add foresight driver"));
  const phases = [["", "–"], ...Object.keys(FW.maturity.phases).map((p) => [p, p])];
  return [projector,
    h("section", {}, h("h2", {}, "Divergence between stakeholder groups"), h("div", { id: "divergence" }, "…")),
    h("section", {}, h("h2", {}, "Multilevel perspective"), h("div", { class: "cols" },
      L("landscape", [["trend", "text"], ["direction", "text"], ["horizon", "text"]], () => ({ trend: "", direction: "", horizon: "" })),
      L("regime", [["actor", "text"], ["role", "text"], ["stance", FW.stances]], () => ({ actor: "", role: "", stance: "neutral" })),
      L("niche", [["initiative", "text"], ["function", FIDS()]], () => ({ initiative: "", function: "F4" })))),
    foresightSec,
    h("section", {}, h("h2", {}, "Maturity phase ", FW.maturity.provisional ? h("span", { class: "prov" }, "(provisional vocabulary)") : ""),
      h("ul", { class: "hint" }, Object.entries(FW.maturity.phases).map(([k, t]) => h("li", {}, h("strong", {}, k), ": ", t))),
      h("p", {}, "System: ", select(phases, P.maturity.system || "", (x) => { P.maturity.system = x || null; changed(); })),
      h("p", {}, FIDS().map((g) => h("label", {}, ` ${g} `, select(phases, P.maturity.functions[g] || "", (x) => { if (x) P.maturity.functions[g] = x; else delete P.maturity.functions[g]; changed(); }))))),
    freezeSection("ws1"),
  ];
}
async function loadDivergence() {
  const box = $("#divergence");
  if (!box) return;
  const rows = await api("GET", `/api/projects/${PID}/divergence`);
  box.replaceChildren(h("table", {}, h("tr", {}, ["Function", "Priorities", "Mean barrier", "Spread"].map((x) => h("th", {}, x))),
    rows.map((r) => h("tr", { class: r.flag ? "flag" : "" }, h("td", {}, r.flag ? "⚠ " : "", r.function, " ", r.name),
      h("td", {}, Object.entries(r.priorities).map(([g, p]) => `${g}: ${p}`).join(", ") || "–"),
      h("td", {}, Object.entries(r.barrier_means).map(([g, b]) => `${g}: ${b}`).join(", ") || "–"), h("td", {}, r.spread)))),
    h("p", { class: "hint" }, "⚠ = groups disagree on priority, or mean barrier spread ≥ 1.5. Discuss why before agreeing."));
}
function freezeSection(ws) {
  const done = frozen(ws);
  return h("section", {}, h("h2", {}, `Freeze ${ws.toUpperCase()} snapshot`),
    done ? h("p", {}, `Frozen at ${P.workshops[ws].frozen_at}. ${P.workshops[ws].note || ""}`)
      : h("form", { onsubmit: async (e) => { e.preventDefault(); P = await action("POST", `/api/projects/${PID}/snapshot/${ws}`, { note: e.target.note.value }); render(); } },
        h("input", { name: "note", placeholder: "note (optional)" }), " ", h("button", { class: "primary", disabled: ws === "ws2" && !frozen("ws1") }, `Freeze ${ws.toUpperCase()}`)));
}

function gridEditor() {
  const rows = FW.grid.rows, items = P.portfolio;
  const chip = (it) => h("span", { class: `chip ${it.status} ${SEL_ITEM === it.id ? "sel" : ""}`, title: `${it.element}; ${it.functions.join(", ")}`, onclick: () => { SEL_ITEM = it.id; render(); } }, `${it.id} ${it.name || ""}`);
  const add = (cell) => { const id = nextId("P", items); items.push({ id, name: "", element: FW.portfolio[0], cell, functions: [], level: "niche", owner: "", status: "proposed", source: "", shocks: [] }); SEL_ITEM = id; changed(true); };
  const sel = items.find((x) => x.id === SEL_ITEM);
  if (sel) { sel.functions ||= []; sel.shocks ||= []; }  // imported items may omit optional lists
  const checks = (all, list, label = (x) => x) => all.map((x) => h("label", {}, h("input", { type: "checkbox", checked: list.includes(x), onchange: (e) => { const i = list.indexOf(x); if (e.target.checked && i < 0) list.push(x); if (!e.target.checked && i >= 0) list.splice(i, 1); changed(true); } }), ` ${label(x)} `));
  const form = sel && h("div", {}, h("h3", {}, `Edit ${sel.id}`),
    h("p", {}, "Name ", input(sel.name, (x) => { sel.name = x; changed(); })),
    h("p", {}, "Element ", select(FW.portfolio, sel.element, (x) => { sel.element = x; changed(true); }), " Cell ", select(rows.flat(), sel.cell, (x) => { sel.cell = x; changed(true); }),
      " Level ", select(Object.keys(FW.levels.values), sel.level, (x) => { sel.level = x; changed(true); }), " Status ", select(FW.item_statuses, sel.status, (x) => { sel.status = x; changed(true); })),
    h("p", {}, "Functions: ", checks(FIDS(), sel.functions)),
    h("p", {}, "Owner ", input(sel.owner, (x) => { sel.owner = x; changed(); }), " Source ", input(sel.source, (x) => { sel.source = x; changed(); })),
    h("p", {}, "Exposed to shocks (in addition to the scenario rules): ", checks(Object.keys(FW.scenarios), sel.shocks, (k) => FW.scenarios[k].name)),
    h("button", { onclick: () => { P.portfolio = items.filter((x) => x !== sel); P.pathways.forEach((p) => p.phases.forEach((ph) => (ph.items = ph.items.filter((x) => x !== sel.id)))); SEL_ITEM = null; changed(true); } }, `Delete ${sel.id}`));
  const counts = (el, r) => items.filter((x) => x.element === el && rows[r].includes(x.cell)).length;
  return h("section", {}, h("h2", {}, "Portfolio grid ", FW.grid.provisional ? h("span", { class: "prov" }, "(rows unlabelled, as in the JRC deck)") : ""),
    h("p", { class: "hint" }, "Dashed = proposed, solid = existing. Click an item to edit."),
    h("div", { class: "grid" }, rows.flat().map((c) => h("div", { class: "cell" }, h("h3", {}, c), items.filter((x) => x.cell === c).map(chip), h("div", {}, h("button", { onclick: () => add(c) }, "+ item"))))),
    form || "",
    h("h3", {}, "Heatmap: 9 elements × 3 grid rows"),
    h("table", { class: "heat" }, h("tr", {}, h("th", {}, ""), rows.map((r, i) => h("th", {}, `Row ${i + 1}`, h("br", {}), h("span", { class: "hint" }, r.join(" / "))))),
      FW.portfolio.map((el) => h("tr", {}, h("th", {}, el), [0, 1, 2].map((r) => { const n = counts(el, r); return h("td", { style: `background: rgba(43,108,176,${n ? 0.15 + 0.2 * n : 0})` }, n || ""); })))));
}
function stressSection() {
  const res = P.stress_results || [];
  return h("section", {}, h("h2", {}, "Stress test (Layer A, deterministic)"),
    h("button", { class: "primary", onclick: async () => { P.stress_results = await action("POST", `/api/projects/${PID}/stress`); render(); } }, "Run stress test"),
    res.length ? h("table", {}, h("tr", {}, ["Check", "Severity", "Items", "Explanation"].map((x) => h("th", {}, x))),
      res.map((r) => h("tr", {}, h("td", {}, r.check), h("td", { class: r.severity }, r.severity), h("td", {}, r.items.join(", ")), h("td", {}, r.explanation)))) : h("p", { class: "hint" }, "Not run yet."));
}
function aiSection() {
  if (!FW.ai_enabled) return "";  // AI buttons are hidden when NSI_AI_URL is unset
  const ask = (kind, label) => h("button", { onclick: async () => { await action("POST", `/api/projects/${PID}/ai`, { kind }); reload(); } }, label);
  return h("section", {}, h("h2", {}, "AI challenges & synthesis (Layer B, optional)"),
    h("p", { class: "hint" }, "Drafts use only this project, the stress results and the evidence pack. Uncited drafts are rejected automatically; a person must accept the rest."),
    h("p", {}, ask("challenge", "Ask AI to challenge assumptions"), " ", ask("gaps", "Suggest portfolio gaps"), " ", ask("narrative", "Draft narrative")),
    P.ai_drafts.slice().reverse().map((d) => h("div", {}, h("h3", {}, `${d.id} `, h("span", { class: "badge" }, d.kind || "challenge"), " ", h("span", { class: "badge" }, d.status)), h("pre", {}, d.text),
      d.uncited?.length ? h("p", { class: "high" }, `Uncited lines: ${d.uncited.length}`) : "",
      d.status === "pending" ? [h("button", { onclick: async () => { await action("POST", `/api/projects/${PID}/ai/${d.id}/accept`, { by: prompt("Your name") || "" }); reload(); } }, "Accept"), " ",
        h("button", { onclick: async () => { await action("POST", `/api/projects/${PID}/ai/${d.id}/reject`, {}); reload(); } }, "Reject")] : "")));
}
function stage2() { return [gridEditor(), stressSection(), aiSection()]; }

function pathwayBoard() {
  const ids = P.portfolio.map((x) => x.id);
  return h("section", {}, h("h2", {}, "Pathway board"), h("p", { class: "hint" }, "Build 1–2 transition pathways, phase by phase, from portfolio items."),
    P.pathways.length > 2 ? h("p", { class: "medium" }, "More than 2 pathways: consider focusing.") : "",
    P.pathways.map((p, pi) => h("div", {}, h("p", {}, h("strong", {}, p.id), " ", input(p.name, (x) => { p.name = x; changed(); }, { placeholder: "pathway name", style: "width:auto" }),
      " ", h("button", { onclick: () => { P.pathways.splice(pi, 1); changed(true); } }, "Delete pathway")),
      h("div", { class: "board" }, p.phases.map((ph, i) => [i ? h("span", { class: "arrow" }, "→") : "", h("div", { class: "phase" },
        input(ph.name, (x) => { ph.name = x; changed(); }, { placeholder: "phase name" }),
        h("div", {}, ph.items.map((it, k) => h("span", { class: "chip", title: "remove", onclick: () => { ph.items.splice(k, 1); changed(true); } }, `${it} ×`))),
        select([["", "+ add item"], ...ids.filter((x) => !ph.items.includes(x)).map((x) => [x, x])], "", (x) => { if (x) { ph.items.push(x); changed(true); } }),
        h("button", { onclick: () => { p.phases.splice(i, 1); changed(true); } }, "×"))]),
        h("button", { onclick: () => { p.phases.push({ name: "", items: [] }); changed(true); } }, "+ phase")))),
    h("button", { onclick: () => { P.pathways.push({ id: nextId("PW", P.pathways), name: "", phases: [{ name: "", items: [] }] }); changed(true); } }, "Add pathway"));
}
function learningLog() {
  const log = P.workshops.log;
  return h("section", {}, h("h2", {}, "Learning log"), h("p", { class: "hint" }, "What changed since Workshop 1, and why."),
    h("ul", {}, log.map((e) => h("li", {}, h("em", {}, e.at), " ", h("strong", {}, e.what), ": ", e.why))),
    h("form", { onsubmit: (e) => { e.preventDefault(); const f = e.target; log.push({ at: new Date().toISOString().slice(0, 10), what: f.what.value, why: f.why.value }); changed(true); } },
      h("input", { name: "what", placeholder: "what changed", required: true }), " ", h("input", { name: "why", placeholder: "why" }), " ", h("button", {}, "Add")));
}
function diffSection() {
  if (!(frozen("ws1") && frozen("ws2"))) return "";
  const box = h("div", {}, "…");
  api("GET", `/api/projects/${PID}/diff`).then((df) => {
    const li = [...df.functions.map((c) => `${c.function} ${c.field}: ${JSON.stringify(c.from)} → ${JSON.stringify(c.to)}`),
      ...df.maturity.map((c) => `maturity ${c.scope}: ${c.from} → ${c.to}`),
      ...["portfolio", "pathways"].flatMap((k) => ["added", "removed", "changed"].filter((c) => df[k][c].length).map((c) => `${k} ${c}: ${df[k][c].join(", ")}`)),
      ...(df.multilevel || []).map((m) => `multilevel ${m.level}: ${m.from_count} → ${m.to_count} entries`),
      ...(df.foresight ? ["foresight updated between WS1 and WS2"] : [])];
    box.replaceChildren(h("ul", {}, li.length ? li.map((x) => h("li", {}, x)) : h("li", {}, "No changes")));
  });
  return h("section", {}, h("h2", {}, "Impact and learning: WS1 → WS2"), box);
}
function stage3() { return [gridEditor(), stressSection(), pathwayBoard(), learningLog(), freezeSection("ws2"), diffSection()]; }

function stage4() {
  const box = h("ul", {}, h("li", {}, "…"));
  flush().then(() => api("GET", `/api/projects/${PID}/validate`)).then((r) => box.replaceChildren(...(r.errors.length ? r.errors.map((x) => h("li", { class: "high" }, x)) : [h("li", { class: "info" }, "No validation errors.")])));
  const ex = (k, label) => h("li", {}, h("a", { href: `/api/projects/${PID}/export/${k}`, target: "_blank" }, label));
  return [h("section", {}, h("h2", {}, "Validation checklist"), box,
      h("p", {}, `WS1: ${frozen("ws1") ? "frozen" : "not frozen"} · WS2: ${frozen("ws2") ? "frozen" : "not frozen"} · Status: ${P.meta.status}`)),
    h("section", {}, h("h2", {}, "NDE sign-off"),
      P.meta.status === "final" ? h("p", {}, `Signed off by ${P.meta.signed_off_by}.`)
        : h("form", { onsubmit: async (e) => { e.preventDefault(); P = await action("POST", `/api/projects/${PID}/finalize`, { by: e.target.by.value }); render(); } },
          h("input", { name: "by", placeholder: "NDE name", required: true }), " ", h("button", { class: "primary", disabled: !frozen("ws2") }, "Sign off and finalise"))),
    h("section", {}, h("h2", {}, "Exports"), h("ul", {}, ex("ctcn.md", "Catalyst Action Plan + CTCN draft (Markdown, editable)"), ex("report.html", "Country report (HTML, print to PDF)"),
      ex("report.md", "Country report (Markdown)"), ex("map.svg", "NSI country map (SVG)"), ex("json", "Project JSON"), ex("csv", "Portfolio CSV"), ex("functions.csv", "Functions CSV"),
      h("li", {}, h("a", { href: "/api/consolidated", target: "_blank" }, "Consolidated cross-country report (Markdown, requires ≥2 final maps)"))))];
}

function mapTab() {
  const box = h("div", { class: "map" }, "…");
  flush().then(() => api("GET", `/api/projects/${PID}/export/map.svg`)).then((svg) => {
    // Server-generated SVG with all project text XML-escaped.
    box.replaceChildren(new DOMParser().parseFromString(svg, "image/svg+xml").documentElement);
  });
  return [h("section", {}, h("h2", {}, "NSI country map"), box,
    h("p", {}, h("a", { href: `/api/projects/${PID}/export/report.html`, target: "_blank" }, "Open printable country report"))) ];
}

// ---- boot ----
async function loadProjects(select_id) {
  const list = await api("GET", "/api/projects");
  $("#project").replaceChildren(...list.map((p) => opt(p.id, `${p.country} – ${FW.sectors[p.sector]?.name || p.sector}${p.illustrative ? " (illustrative)" : ""}`, select_id)));
  PID = select_id || list[0]?.id;
  if (PID) { $("#project").value = PID; await reload(); } else $("#main").replaceChildren(h("p", {}, "No projects yet. Create one under “New / import”."));
}
async function boot() {
  FW = await api("GET", "/api/framework");
  $("#countries").replaceChildren(...FW.candidate_countries.map((c) => h("option", { value: c })));
  $("#sector").replaceChildren(...Object.entries(FW.sectors).map(([k, s]) => opt(k, s.name)));
  $("#project").addEventListener("change", async (e) => { await flush(); PID = e.target.value; SEL_ITEM = null; await reload(); });
  $("#newform").addEventListener("submit", async (e) => {
    e.preventDefault();
    const r = await action("POST", "/api/projects", { country: e.target.country.value, sector: e.target.sector.value });
    TAB = 0; await loadProjects(r.id);
  });
  $("#import").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try { const r = await action("POST", "/api/projects", JSON.parse(await file.text())); await loadProjects(r.id); }
    catch (err) { if (!err.data) showErrors(new Error("Not valid JSON")); }
  });
  document.addEventListener("keydown", (e) => {
    if (TAB !== 1 || ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) return;
    if (e.key === "ArrowRight" && FOCUS_F < 6) { FOCUS_F++; render(); }
    if (e.key === "ArrowLeft" && FOCUS_F > 0) { FOCUS_F--; render(); }
  });
  await loadProjects();
}
boot().catch(showErrors);
