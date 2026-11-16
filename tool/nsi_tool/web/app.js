// NSI mapping web UI: vanilla ES6, no build step. Talks to the JSON API in server.py.
"use strict";
let PROJECTS = [], FW = null, P = null, PID = null, TAB = -1, FOCUS_F = 0, SEL_ITEM = null, timer = null, saveTask = null;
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
  $("#save").textContent = "unsaved...";
  clearTimeout(timer);
  timer = setTimeout(save, 600);
  if (rerender) render();
  else {
    document.querySelectorAll('[data-radar]').forEach(node=>node.replaceWith(radarSection()));
  }
}
async function save() {
  if (saveTask) await saveTask;
  saveTask = saveNow();
  const ok = await saveTask;
  saveTask = null;
  return ok;
}
async function saveNow() {
  timer = null;
  try {
    const d = await api("PUT", `/api/projects/${PID}`, P);
    P.meta = d.meta;
    $("#save").textContent = `saved v${d.meta.version}`;
    $("#save").className = "";
    showErrors(null);
    if (TAB === 1) loadDivergence();
    return true;
  } catch (e) {
    $("#save").textContent = "not saved";
    $("#save").className = "err";
    showErrors(e);
    return false;
  }
}
async function flush() {
  if (saveTask && !(await saveTask)) throw new Error("Save failed; export cancelled");
  if (timer) { clearTimeout(timer); timer = null; if (!(await save())) throw new Error("Save failed; export cancelled"); }
  if ($("#save").textContent === "not saved") throw new Error("Resolve validation errors before exporting");
}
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
  return h("select", { onchange: (e) => onchange(e.target.value) }, allowEmpty ? opt("", "-", cur || "") : "", ["High", "Medium", "Low"].map((v) => opt(v, v, cur, v === "High" && full)));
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
const TABS = [["0 Evidence pack", stage0], ["1 Workshop 1", stage1], ["2 Portfolio & stress", stage2], ["3 Workshop 2", stage3], ["4 Validation", stage4], ["Results / Catalyst", mapTab], ["CTCN request", ctcnTab]];
function homeTab() {
  return [h("h1", {class:"h1"}, "Choose a geographic case"),
    h("p", {class:"lead"}, "Work from national context to regional and city assessments. Pilot cases contain editable Example data."),
    localDiagram('hierarchy/geo-levels-compact.svg', 'Example hierarchy: national, regional and city'),
    h("div", {class:"case-grid"}, PROJECTS.filter(p => !p.legacy).map((p) => h("article", {class:"card case-card"},
      h("span", {class:"chip-level"}, p.geo_level), hero(p.country),
      h("h2", {}, p.country + (p.geo_name ? " to " + p.geo_name + (p.geo_level === "regional" ? " region" : "") : "")),
      h("p", {}, FW.sectors[p.sector]?.name || p.sector),
      p.illustrative ? h("span", {class:"badge-example"}, "Example data") : "",
      p.parent_project_id ? h("p", {class:"muted"}, "Parent: " + p.parent_project_id) : "",
      h("p", {class:"muted"}, "Status: " + p.status),
      h("button", {class:"btn primary", onclick: async () => {
        try { await flush(); PID = p.id; TAB = 0; $("#project").value = PID; await reload(); }
        catch (err) { showErrors(err); }
      }}, "Open case"))))];
}
function render() {
  const primary = [["Home", -1], ["Diagnostic", 0], ["Action plan", 5], ["CTCN draft", 6]];
  const active = TAB < 0 ? -1 : TAB === 6 ? 6 : [2,3,5].includes(TAB) ? 5 : 0;
  $("#primary-nav").replaceChildren(...primary.map(([label, target]) => h("button", {
    class: active === target ? "on" : "", "aria-current": active === target ? "page" : null,
    onclick: () => { TAB = target; render(); }
  }, label)));
  $("#tabs").hidden = TAB === -1;
  $("#tabs").replaceChildren(...TABS.map(([name], i) => h("button", { role: "tab", "aria-selected": String(i === TAB), onclick: () => { TAB = i; render(); } }, name)));
  const m = P.meta;
  $("#badges").replaceChildren(h("span", { class: "badge" }, `status: ${m.status}`), m.illustrative ? h("span", { class: "badge-example" }, "Example data: illustrative") : "");
  $("#main").replaceChildren(...[].concat(TAB === -1 ? homeTab() : TABS[TAB][1]()));
  if (TAB === 1 && !timer) loadDivergence();
}

function contextSection() {
  const lines = (list) => (list || []).join("\n");
  const split = (text) => text.split("\n").map((v) => v.trim()).filter(Boolean);
  P.structure ||= {};
  const parentOptions = [["", "No parent"], ...PROJECTS.filter((p) => p.id !== PID && p.country === P.meta.country && p.sector === P.meta.sector && ({national:0,regional:1,city:2}[p.geo_level] < {national:0,regional:1,city:2}[P.geo_level])).map((p) => [p.id, `${p.country} ${p.geo_name || ""} [${p.geo_level}]`])];
  return h("section", {}, h("h2", {}, "Geographic scope and structural context"), h("p", {}, FW.workshop_input),
    h("label", {}, "Level ", select(["national", "regional", "city"], P.geo_level, (v) => { P.geo_level=v; P.parent_project_id=null; changed(true); })),
    h("label", {}, " Region / municipality ", input(P.geo_name, (v) => { P.geo_name=v; changed(); })),
    h("label", {}, " Parent assessment ", select(parentOptions, P.parent_project_id || "", (v) => { P.parent_project_id=v || null; changed(); })),
    ["actors", "institutions", "networks", "technologies"].map((k) => h("label", {}, k, textarea(lines(P.structure[k]), (v) => { P.structure[k]=split(v); changed(); }))),
    h("h3", {}, "Editable assumptions: Example data for pilots"), textarea(lines(P.assumptions), (v) => { P.assumptions=split(v); changed(); }),
    ["urban_mobility_sump", "industry"].includes(P.meta.sector) ? h("div", {}, P.meta.sector === "urban_mobility_sump" ? h("h3", {}, "SUMP delivery checklist: Example data") : "",
      (P.sump_stages || []).map((x) => h("div", {}, h("label", {}, h("input", {type:"checkbox", checked:x.done, onchange:(e) => { x.done=e.target.checked; changed(); }}), " " + x.stage), textarea(x.notes, (v) => { x.notes=v; changed(); }))),
      h("h3", {}, (P.meta.sector === "industry" ? "Industry" : "SUMP") + " coverage gaps: Example data hypotheses"),
      (P.sump_gaps || []).map((x, i) => h("div", {}, textarea(x.text, (v) => { x.text=v; changed(); }), input(x.functions.join(", "), (v) => { x.functions=split(v.replaceAll(",", "\n")); changed(); }, {placeholder:"F1, F4"}), h("button", {onclick:() => { P.sump_gaps.splice(i,1); changed(true); }}, "Remove gap"))),
      h("button", {onclick:() => { (P.sump_gaps ||= []).push({text:"Example data: gap to assess", functions:[]}); changed(true); }}, "Add gap")) : "",
    aiSection("catalyst_i"));
}
function contextPanel() {
  const box = h("section", {}, h("h2", {}, "Policy inspiration and related work"));
  const id = PID;
  flush().then(() => api("GET", `/api/projects/${id}/context`)).then((data) => {
    if (id !== PID) return;
    const green = data.climate_neutrality;
    box.append(h("label", {}, h("input", {type:"checkbox", checked:green.enabled, onchange:(e) => { P.climate_neutrality_enabled=e.target.checked; changed(true); }}), " Include Example pathway to climate neutrality in Catalyst exports"));
    for (const section of [green, data.related_eu_jrc]) {
      box.append(h("details", {}, h("summary", {}, section.title + ": Example context"), h("p", {}, section.banner),
        (section.blocks || section.items || []).map((item) => h("div", {}, h("h3", {}, "Example: " + item.title), h("p", {}, item.prompt || item.note),
          item.sources ? h("p", {class:"hint"}, "Case mapping: " + item.sources.join(", ")) : "",
          item.urls.map((url) => h("p", {}, h("a", {href:url,target:"_blank",rel:"noopener"}, url), ": " + (item.accessed ? "accessed " + item.accessed : "supplied, not retrieved")))))));
    }
  }).catch(showErrors);
  return box;
}

function followOnSection() {
  P.follow_on_pathways ||= [];
  const available = Object.entries(FW.follow_on_routes).filter(([k]) => !k.startsWith("chile_") || P.meta.country === "Chile");
  return h("section", {}, h("h2", {}, "Optional follow-on pathways"), h("p", {}, "Illustrative routes after CTCN TA: NOT listed in the JRC/TEC methodological guide. EU Global Gateway (example) is the default illustrative finance label. NOT an endorsement, NOT an official CTCN or TEC link, NOT a funding commitment."),
    available.map(([k, r]) => h("p", {}, h("label", {}, h("input", {type:"checkbox", checked:["global_gateway"].includes(k) || P.follow_on_pathways.includes(k), disabled:false, onchange:(e) => { P.follow_on_pathways = e.target.checked ? [...new Set([...P.follow_on_pathways,k])] : P.follow_on_pathways.filter((x) => x!==k); changed(); }}), " Example: ", h("a", {href:r[1], target:"_blank", rel:"noopener"}, r[0])), ": ", r[2], " Accessed 2026-10-28.")));
}

function stage0() {
  const s = FW.sectors[P.meta.sector];
  return [hero(P.meta.country), publicEvidencePanel(), radarSection(), compareRadarSection(), blockingSection(), contextSection(),
    h("section", {}, h("h2", {}, `${P.meta.country}: ${s.name}`), h("p", {}, h("em", {}, "Why this sector: "), s.why),
      h("label", {}, h("input", { type: "checkbox", checked: !!P.meta.illustrative, disabled: !!P.meta.example_data, onchange: (e) => { P.meta.illustrative = e.target.checked; changed(true); } }), " Example data (illustrative; not validated country data)")),
    h("section", {}, h("h2", {}, "Evidence pack"), h("p", { class: "hint" }, "Excerpts from the NDC, LT-LEDS, TNA and BTR. Cite evidence IDs in the function scores."),
      h("table", {}, h("tr", {}, ["ID", "Type", "Title", "Excerpt", ""].map((x) => h("th", {}, x))),
        P.evidence.map((e, i) => h("tr", {}, h("td", {}, e.id), h("td", {}, select(FW.evidence_types, e.type, (v) => { e.type = v; changed(); })),
          h("td", {}, input(e.title, (v) => { e.title = v; changed(); })), h("td", {}, textarea(e.excerpt, (v) => { e.excerpt = v; changed(); }), input(e.url, (v) => { e.url = v; changed(); }, {placeholder: "Public source URL"}), input(e.accessed, (v) => { e.accessed = v; changed(); }, {placeholder: "Access date YYYY-MM-DD"}), e.locator || ""),
          h("td", {}, h("button", { onclick: () => { P.evidence.splice(i, 1); changed(true); } }, "Remove"))))),
      h("button", { onclick: () => { P.evidence.push({ id: nextId("E", P.evidence), type: "NDC", title: "", excerpt: "" }); changed(true); } }, "Add evidence")),
    h("section", {}, h("h2", {}, "TEC SPM 2023: draft F1-F7 assessment"), h("p", { class: "hint" }, `Max ${FW.max_high} High. Barrier 0 = none ... 3 = severe.`),
      h("table", {}, h("tr", {}, ["Function", "Priority", "Barriers", "Evidence IDs", "Notes"].map((x) => h("th", {}, x))),
        FIDS().map((f) => { const v = P.functions[f]; return h("tr", {}, h("td", {}, h("strong", {}, f), " ", FW.functions[f].name),
          h("td", {}, prioritySelect(v.priority, (g) => P.functions[g].priority, (x) => { v.priority = x; changed(true); })),
          h("td", {}, barrierEditor(f, v.barriers, (l) => (v.barriers = l))),
          h("td", {}, evidenceStatus(f), input(v.evidence.join(", "), (x) => { v.evidence = x.split(",").map((s) => s.trim()).filter(Boolean); changed(); }, { placeholder: "E1, E2" })),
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
    h("p", { class: "hint" }, `Each stakeholder group scores separately. Max ${FW.max_high} High per group. Guiding questions (score 0 = met ... 3 = severe barrier when NOT met):`),
    h("ol", { class: "hint" }, qs.map((q) => h("li", {}, q))),
    v.evidence?.length ? h("p", { class: "hint" }, h("strong", {}, "Stage 0 evidence: "), v.evidence.join(", ")) : "",
    h("table", {}, h("tr", {}, h("th", {}, "Group"), h("th", {}, "Priority"), h("th", {}, "Barriers")), groups().map(groupRow)),
    h("form", { onsubmit: (e) => { e.preventDefault(); const k = e.target.g.value.trim().toLowerCase().replace(/[^a-z0-9_]+/g, "_").replace(/^[^a-z]+|_+$/g, ""); if (k) { v.group_scores[k] ||= {}; changed(true); } } },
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
  const phases = [["", "-"], ...Object.keys(FW.maturity.phases).map((p) => [p, p])];
  return [projector,
    h("section", {}, h("h2", {}, "Divergence between stakeholder groups"), h("div", { id: "divergence" }, "...")),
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
      h("td", {}, Object.entries(r.priorities).map(([g, p]) => `${g}: ${p}`).join(", ") || "-"),
      h("td", {}, Object.entries(r.barrier_means).map(([g, b]) => `${g}: ${b}`).join(", ") || "-"), h("td", {}, r.spread)))),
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
  const chip = (it) => h("span", { class: `chip ${it.status} ${SEL_ITEM === it.id ? "sel" : ""}`, title: `${it.element}; ${it.functions.join(", ")}`, onclick: () => { SEL_ITEM = it.id; render(); } }, `${it.id} ${it.name || ""}: Source: ${it.source || "missing; provisional"}`);
  const add = (cell) => { const id = nextId("P", items); items.push({ id, name: "", element: FW.portfolio[0], cell, functions: [], level: "niche", owner: "", status: "proposed", source: "", shocks: [] }); SEL_ITEM = id; changed(true); };
  const sel = items.find((x) => x.id === SEL_ITEM);
  if (sel) { sel.functions ||= []; sel.shocks ||= []; }  // imported items may omit optional lists
  const checks = (all, list, label = (x) => x) => all.map((x) => h("label", {}, h("input", { type: "checkbox", checked: list.includes(x), onchange: (e) => { const i = list.indexOf(x); if (e.target.checked && i < 0) list.push(x); if (!e.target.checked && i >= 0) list.splice(i, 1); changed(true); } }), ` ${label(x)} `));
  const form = sel && h("div", {}, h("h3", {}, `Edit ${sel.id}`),
    h("p", {}, "Name ", input(sel.name, (x) => { sel.name = x; changed(); })),
    h("p", {}, "Element ", select(FW.portfolio, sel.element, (x) => { sel.element = x; changed(true); }), " Cell ", select(rows.flat(), sel.cell, (x) => { sel.cell = x; changed(true); }),
      " Level ", select(Object.keys(FW.levels.values), sel.level, (x) => { sel.level = x; changed(true); }), " Status ", select(FW.item_statuses, sel.status, (x) => { sel.status = x; changed(true); })),
    h("p", {}, "Functions: ", checks(FIDS(), sel.functions)), sel.functions.map(f=>h("details", {}, h("summary", {}, f+" evidence for lever"), evidenceStatus(f))),
    h("p", {}, "Portfolio dimensions / SUMP tag: ", checks(FW.portfolio_tags, (sel.tags ||= []))),
    h("p", {}, "Owner ", input(sel.owner, (x) => { sel.owner = x; changed(); }), " Source ", input(sel.source, (x) => { sel.source = x; changed(); })),
    h("p", {}, "Exposed to shocks (in addition to the scenario rules): ", checks(Object.keys(FW.scenarios), sel.shocks, (k) => FW.scenarios[k].name)),
    h("button", { onclick: () => { P.portfolio = items.filter((x) => x !== sel); if (P.ctcn_decisions) P.ctcn_decisions.portfolio_ids = (P.ctcn_decisions.portfolio_ids || []).filter(x=>x!==sel.id); P.pathways.forEach((p) => p.phases.forEach((ph) => (ph.items = ph.items.filter((x) => x !== sel.id)))); SEL_ITEM = null; changed(true); } }, `Delete ${sel.id}`));
  const counts = (el, r) => items.filter((x) => x.element === el && rows[r].includes(x.cell)).length;
  return h("section", {}, h("h2", {}, "Portfolio grid ", FW.grid.provisional ? h("span", { class: "prov" }, "(rows unlabelled, as in the JRC deck)") : ""),
    h("p", { class: "hint" }, "Dashed = proposed, solid = existing. Click an item to edit."),
    h("div", { class: "grid" }, rows.flat().map((c) => h("div", { class: "cell" }, h("h3", {}, c), items.filter((x) => x.cell === c).map(chip), h("div", {}, h("button", { onclick: () => add(c) }, "+ item"))))),
    form || "",
    h("h3", {}, "Heatmap: 9 elements × 3 grid rows"),
    h("table", { class: "heat" }, h("tr", {}, h("th", {}, ""), rows.map((r, i) => h("th", {}, `Row ${i + 1}`, h("br", {}), h("span", { class: "hint" }, r.join(" / "))))),
      FW.portfolio.map((el) => h("tr", {}, h("th", {}, el), [0, 1, 2].map((r) => { const n = counts(el, r); return h("td", { class: n ? "heat-filled" : "" }, n || ""); })))));
}
function stressSection() {
  const res = P.stress_results || [];
  return h("section", {}, h("h2", {}, "Stress test (Layer A, deterministic)"),
    h("button", { class: "primary", onclick: async () => { P.stress_results = await action("POST", `/api/projects/${PID}/stress`); render(); } }, "Run stress test"),
    res.length ? h("table", {}, h("tr", {}, ["Check", "Severity", "Items", "Explanation"].map((x) => h("th", {}, x))),
      res.map((r) => h("tr", {}, h("td", {}, r.check), h("td", { class: r.severity }, r.severity), h("td", {}, r.items.join(", ")), h("td", {}, r.explanation)))) : h("p", { class: "hint" }, "Not run yet."));
}
function aiSection(kind) {
  if (!FW.ai_enabled) return "";  // AI buttons are hidden when NSI_AI_URL is unset
  const ask = (kind, label) => h("button", { onclick: async () => { await action("POST", `/api/projects/${PID}/ai`, { kind }); reload(); } }, label);
  return h("section", {}, h("h2", {}, kind === "catalyst_i" ? "Assessment → Catalyst Plan (I)" : "Stress-test → Catalyst Plan (II)"),
    h("p", { class: "hint" }, "Drafts use only this project, the stress results and the evidence pack. Uncited drafts are rejected automatically; a person must accept the rest."),
    h("p", {}, FW.workshop_input, " ", ask(kind, "Draft optional AI contribution: human acceptance required")),
    P.ai_drafts.filter((d) => d.kind === kind).slice().reverse().map((d) => h("div", {}, h("h3", {}, `${d.id} `, h("span", { class: "badge" }, d.kind || "challenge"), " ", h("span", { class: "badge" }, d.status)), h("pre", {}, d.text),
      d.uncited?.length ? h("p", { class: "high" }, `Uncited lines: ${d.uncited.length}`) : "",
      d.status === "pending" ? [h("button", { onclick: async () => { await action("POST", `/api/projects/${PID}/ai/${d.id}/accept`, { by: prompt("Your name") || "" }); reload(); } }, "Accept"), " ",
        h("button", { onclick: async () => { await action("POST", `/api/projects/${PID}/ai/${d.id}/reject`, {}); reload(); } }, "Reject")] : "")));
}
function stage2() { return [blockingSection(), gridEditor(), stressSection(), aiSection("catalyst_ii")]; }

function pathwayBoard() {
  const ids = P.portfolio.map((x) => x.id);
  return h("section", {}, h("h2", {}, "Pathway board"), h("p", { class: "hint" }, "Build 1-2 transition pathways, phase by phase, from portfolio items."),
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
  const box = h("div", {}, "...");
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
  const box = h("ul", {}, h("li", {}, "..."));
  flush().then(() => api("GET", `/api/projects/${PID}/validate`)).then((r) => box.replaceChildren(...(r.errors.length ? r.errors.map((x) => h("li", { class: "high" }, x)) : [h("li", { class: "info" }, "No validation errors.")])));
  const ex = (k, label) => h("li", {}, h("a", { href: `/api/projects/${PID}/export/${k}`, target: "_blank" }, label));
  return [h("section", {}, h("h2", {}, "Validation checklist"), box,
      h("p", {}, `WS1: ${frozen("ws1") ? "frozen" : "not frozen"} · WS2: ${frozen("ws2") ? "frozen" : "not frozen"} · Status: ${P.meta.status}`)),
    h("section", {}, h("h2", {}, "Internal diagnostic review (not an NDE signature)"),
      P.meta.status === "reviewed" ? h("p", {}, `Internal review recorded: ${P.meta.reviewed_by}. Internal review only (not NDE sign-off); the CTCN form remains unsigned.`)
        : h("form", { onsubmit: async (e) => { e.preventDefault(); P = await action("POST", `/api/projects/${PID}/internal_review`, { by: e.target.by.value }); render(); } },
          h("input", { name: "by", placeholder: "Example data: reviewer placeholder", required: true }), " ", h("button", { class: "primary", disabled: !frozen("ws2") }, "Record internal review"))),
    h("section", {}, h("h2", {}, "Exports"), h("ul", {}, ex("ctcn.md", "CTCN Annex 3 draft form (Markdown, editable)"), ex("report.html", "Country report (HTML, print to PDF)"),
      ex("report.md", "Country report (Markdown)"), ex("map.svg", "NSI country map (SVG)"), ex("json", "Project JSON"), ex("csv", "Portfolio CSV"), ex("functions.csv", "Functions CSV")))];
}

function mapTab() {
  const box = h("div", { class: "map" }, "...");
  flush().then(() => api("GET", `/api/projects/${PID}/export/map.svg`)).then((svg) => {
    // Server-generated SVG with all project text XML-escaped.
    box.replaceChildren(new DOMParser().parseFromString(svg, "image/svg+xml").documentElement);
  });
  return [h("section", {}, h("h2", {}, "NSI country map"), box,
    h("p", {}, h("a", { href: `/api/projects/${PID}/export/report.html`, target: "_blank" }, "Open printable country report")), h("h2", {}, "Catalyst outputs: inputs to JRC workshops"),
    h("p", {}, exportButton("catalyst-i.md", "Catalyst Plan (I): Assessment Markdown"), " ", exportButton("catalyst-i.json", "Catalyst I JSON")),
    h("p", {}, exportButton("catalyst-ii.md", "Catalyst Plan (II): Stress-test Markdown"), " ", exportButton("catalyst-ii.json", "Catalyst II JSON"))), followOnSection(), contextPanel(), radarSection(), flowSection(), blockingSection() ];
}

// CTCN values remain editable overrides; generated fields follow the diagnostic until edited.
function ctcnTab() {
  const box = h("section", {}, h("h2", {}, "CTCN Request Submission Form"), h("p", {class: "banner-draft"}, "Draft only; NDE must review and sign; not an official submission."));
  const projectId = PID;
  flush().then(() => api("GET", `/api/projects/${projectId}/ctcn`)).then((form) => {
    if (PID !== projectId || TAB !== 6) return;
    box.append(h("p", {}, FW.workshop_input), h("p", {}, "NDE-signed Request Submission Form per CTCN Operating Manual for NDEs (2026), Annex 3. Contact fields are Example data placeholders; the signature block is intentionally empty."),
      h("p", {}, h("a", {href: form.manual_url, target: "_blank", rel: "noopener"}, "2026 manual (accessed " + form.citation_date + ")")),
      h("p", {}, exportButton("ctcn.md", "Download Markdown"), " ", exportButton("ctcn-audit.json", "Download JSON audit")));
    for (const [key, label] of Object.entries(form.labels)) {
      const locked = key.startsWith("nde.") || key.startsWith("applicant.") || key.startsWith("nde_signature.");
      const editor = textarea(form.fields[key], (value) => { (P.ctcn ||= {})[key] = value; changed(); });
      editor.readOnly = locked;
      const row = form.audit.find((a) => a.field === key);
      box.append(h("div", {class:"ctcn-field card"+(row.decision_active ? " decision-active" : "")}, h("label", {}, label, editor), h("p", {class: "hint"}, `${row.origin}; sources: ${row.sources.join(", ") || "none: review required"}; decision sources: ${(row.decision_sources || []).join(", ") || "none"}`),
        locked ? "" : h("button", {onclick: async () => { delete (P.ctcn ||= {})[key]; changed(); await flush(); render(); }}, "Reset to diagnostic")));
    }
    box.append(h("details", {}, h("summary", {}, "Field-by-field audit (refresh after edits)"), h("pre", {}, JSON.stringify(form.audit, null, 2))));
  }).catch(showErrors);
  return [decisionSection(), publicEvidencePanel(true), box];
}
function exportButton(kind, label) {
  return h("button", {onclick: async () => {
    try {
      await flush();
      const data = await api("GET", `/api/projects/${PID}/export/${kind}`);
      const blob = new Blob([typeof data === "string" ? data : JSON.stringify(data, null, 2)], {type: kind.endsWith("json") ? "application/json" : "text/markdown"});
      const url = URL.createObjectURL(blob), a = h("a", {href: url, download: `${PID}-${kind}`});
      a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (e) { showErrors(e); }
  }}, label);
}

// ---- boot ----
async function loadProjects(select_id) {
  const list = (await api("GET", "/api/projects")).filter(p => !p.legacy);
  PROJECTS = list;
  $("#project").replaceChildren(...list.map((p) => opt(p.id, `${p.parent_project_id ? "↳ " : ""}${p.country}${p.geo_name ? " / " + p.geo_name : ""} [${p.geo_level}], ${FW.sectors[p.sector]?.name || p.sector}${p.illustrative ? " (Example data)" : ""}`, select_id)));
  PID = list.some(p => p.id === select_id) ? select_id : list[0]?.id;
  if (PID) { $("#project").value = PID; await reload(); } else $("#main").replaceChildren(h("p", {}, "No projects yet. Create one under “New / import”."));
}
async function boot() {
  await loadPartnerLogos();
  const stripHost = $("#partner-header");
  if (stripHost) stripHost.replaceChildren(partnerStrip());
  $("#partner-footer").replaceChildren(basedOn());
  $("#about-credits").replaceChildren(partnerStrip(), basedOn(), flowSection());
  FW = await api("GET", "/api/framework");
  $("#about-methods").replaceChildren(h("p", {}, "TEC SPM 2023 is the primary methodology. Structural context and F1-F7 support the diagnostic; the JRC TEC 33 guide is the workshop layer. ", FW.workshop_input), ...FW.methods.map((r) => h("p", {}, h("a", {href:r.url, target:"_blank", rel:"noopener"}, r.title))));
  $("#countries").replaceChildren(...FW.candidate_countries.map((c) => h("option", { value: c })));
  $("#sector").replaceChildren(...Object.entries(FW.sectors).map(([k, s]) => opt(k, s.name)));
  $("#project").addEventListener("change", async (e) => { await flush(); PID = e.target.value; SEL_ITEM = null; await reload(); });
  $("#newform").addEventListener("submit", async (e) => {
    e.preventDefault();
    const r = await action("POST", "/api/projects", { country: e.target.country.value, sector: e.target.sector.value, geo_level: e.target.geo_level.value, geo_name: e.target.geo_name.value, parent_project_id: e.target.parent_project_id.value || null });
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

// Local assets and deterministic visual summaries (no model or CDN).
const HEROES = {
  Montenegro: ['MNE_train-lutovo_jev9.jpg', 'Train near Lutovo, Montenegro; contextual image, not a SUMP project', 'Photo: Kabelleger / David Gubler, CC BY-SA 4.0, via Wikimedia Commons (edited)'],
  Chile: ['CHL_cerro-dominador-plant_jev9.jpg', 'Cerro Dominador plant, Chile; contextual image, not an NSI project', 'Photo: Prensa Presidencial, Gobierno de Chile, CC BY 3.0 CL, via Wikimedia Commons (edited)']
};
function hero(country) {
  const photo = HEROES[country];
  return photo ? h('figure', {class:'hero'}, h('img', {src:'/assets/photos/'+photo[0], alt:photo[1], loading:'lazy'}), h('figcaption', {}, photo[2], ' · Context only; no project affiliation implied.')) : '';
}
let PARTNER_LOGOS = null;
async function loadPartnerLogos() {
  if (PARTNER_LOGOS) return PARTNER_LOGOS;
  try {
    const r = await fetch("/assets/logos/partner-logos.json");
    if (!r.ok) throw new Error("partner-logos missing");
    PARTNER_LOGOS = await r.json();
  } catch (e) {
    PARTNER_LOGOS = {
      partners: {
        unfccc: {
          variant: "plain",
          caption_by_variant: { placeholder: "UNFCCC", plain: "UNFCCC", tec: "UNFCCC / TEC" },
          alt_by_variant: { placeholder: "UNFCCC", plain: "UNFCCC", tec: "UNFCCC / Technology Executive Committee" },
          src_by_variant: {
            placeholder: "/assets/logos/unfccc-mark-placeholder.svg",
            plain: "/assets/logos/unfccc-logo-on-light.svg",
            tec: "/assets/logos/unfccc-tec-wordmark-on-light.png"
          },
          fallback: "/assets/logos/unfccc-logo-on-light.svg"
        },
        ec: { caption: "EU JRC / European Commission", alt: "European Commission", src: "/assets/logos/ec-commission-logo-en.svg" },
        nde: { caption: "NDE Germany", alt: "NDE Germany", src: "/assets/logos/nde-germany.png" }
      },
      unofficial_note: "Unofficial prototype for discussion"
    };
  }
  return PARTNER_LOGOS;
}
function unfcccSlot(u) {
  const variant = (u && u.variant) || "plain";
  const srcMap = (u && u.src_by_variant) || {};
  const capMap = (u && u.caption_by_variant) || {};
  const altMap = (u && u.alt_by_variant) || {};
  return {
    variant,
    src: srcMap[variant] || (u && u.fallback) || "/assets/logos/unfccc-logo-on-light.svg",
    caption: capMap[variant] || "UNFCCC",
    alt: altMap[variant] || "UNFCCC",
    fallback: (u && u.fallback) || "/assets/logos/unfccc-mark-placeholder.svg"
  };
}
function partnerStrip() {
  const cfg = PARTNER_LOGOS || {};
  const Ptn = cfg.partners || {};
  const u = unfcccSlot(Ptn.unfccc || {});
  const ec = Ptn.ec || { caption: "EU JRC / European Commission", alt: "European Commission", src: "/assets/logos/ec-commission-logo-en.svg" };
  const nde = Ptn.nde || { caption: "NDE Germany", alt: "NDE Germany", src: "/assets/logos/nde-germany.png" };
  const note = cfg.unofficial_note || "Unofficial prototype for discussion";
  return h("div", { class: "partner-strip" },
    h("figure", {},
      h("img", { class: "unfccc-logo", src: u.src, alt: u.alt, onerror: (e) => { e.target.onerror = null; e.target.src = u.fallback; } }),
      h("figcaption", {}, u.caption)),
    h("figure", {},
      h("img", { src: ec.src, alt: ec.alt || "European Commission" }),
      h("figcaption", {}, ec.caption || "EU JRC / European Commission")),
    h("figure", {},
      h("img", { class: "nde-logo", src: nde.src, alt: nde.alt || "NDE Germany" }),
      h("figcaption", {}, nde.caption || "NDE Germany")),
    h("div", { class: "nsi-unofficial-inline" }, note));
}
function basedOn() {
  return h('div', {}, h('h3', {}, 'Based on'),
    h('p', {}, h('a', {href:'https://unfccc.int/ttclear/tec/NSI.html'}, 'TEC National Systems of Innovation workstream / TT:CLEAR Agenda item 4.a.i: National Systems of Innovation')),
    h('p', {}, h('a', {href:'https://unfccc.int/ttclear/misc_/StaticFiles/gnwoerk_static/tn_meetings/fe31d92402b24c24b8e20773a0fcaeb5/2c18bf7ce0184164adad4af0eff5636b.pdf'}, 'Update on the mapping tool to support the set up and implementation of national systems of innovation'),
      ' / National System of Innovation: Mapping process, methods and framing. Oppelt / Matti; UNFCCC-TEC, European Commission collaboration. TEC 33 & Joint session of the TEC, CTCN Advisory Board, 15-17 and 18 September 2026, Bonn. TEC SPM 2023 remains the primary methodology.'));
}
function evidenceStatus(f) {
  const refs = P.functions[f].evidence || [];
  const records = refs.map(id => P.evidence.find(e => e.id === id));
  const missing = !refs.length || records.some(e => !e || !e.excerpt || !e.url || !e.accessed);
  return h('div', {}, h('p', {class:missing ? 'evidence-warning' : 'hint'}, missing ? 'Evidence incomplete: provisional score / lever, not signed off.' : 'Sources attached: relevance still requires human review; not NDE sign-off.'),
    records.map((e,i) => e ? h('p', {class:'hint'}, e.id+': '+e.title+': '+e.excerpt+' ',
      e.url && /^https?:\/\//.test(e.url) ? h('a', {href:e.url,target:'_blank',rel:'noopener'}, 'Source') : 'URL missing', ' · '+(e.accessed || 'date missing')) : h('p', {class:'evidence-warning'}, 'Unresolved source: '+refs[i])));
}
function meanBarriers(doc) {
  return FIDS().map(f => {
    const scores = (doc.functions[f].barriers || []);
    const need = FW.functions[f].questions.length;
    return scores.length === need && scores.every(x => typeof x === "number" && Number.isFinite(x))
      ? Math.round(scores.reduce((a,b)=>a+b,0)/scores.length*10)/10 : null;
  });
}
function radarSection() {
  const target = h('div', {});
  const values = meanBarriers(P);
  NsiRadar.mount(target, {title:'F1-F7 mean barrier severity', example:!!P.meta.illustrative || !!P.meta.example_data, showTable:true, shortLabels:true,
    series:[{id:P.geo_level || 'national', label:P.geo_name ? (P.geo_name + ' (' + P.geo_level + ')') : (P.geo_level || 'national'), values}],
    axes:FIDS().map(f=>({id:f,short:f,label:FW.functions[f].name}))});
  const diffBox = h('div', {class:'hint', 'data-differs-national':'true'});
  if (P.parent_project_id) {
    api('GET', `/api/projects/${P.parent_project_id}`).then(parent => {
      const pv = meanBarriers(parent), rows = [];
      FIDS().forEach((f,i) => {
        if (values[i] != null && pv[i] != null && values[i] !== pv[i]) {
          rows.push(`${f}: city ${values[i]} vs national ${pv[i]} - ${P.functions[f].notes.includes('Differs from national') ? 'see function note' : 'differs from national'}`);
        }
      });
      diffBox.replaceChildren(
        h('p', {}, 'Parent: ', P.parent_project_id, ' (national). Example data: city scores are distinct where evidence or municipal delivery constraints warrant it.'),
        rows.length ? h('ul', {}, rows.map(r => h('li', {}, r))) : h('p', {}, 'No mean-score divergence from parent in current data.')
      );
    }).catch(() => { diffBox.textContent = 'Parent project unavailable for divergence note.'; });
  }
  return h('section', {'data-radar':'true'}, h('h2', {}, 'F1-F7 diagnostic radar'),
    h('p', {}, 'Example cases: illustrative scores. Mean of recorded 0-3 barriers; higher means more severe barriers. 0 = no barrier ... 3 = severe. Unassessed functions remain gaps. Axis codes F1-F7; full names in the data table.'),
    h('div', {class:'radar-layout'}, target, h('div', {}, FIDS().map(f=>h('details', {}, h('summary', {}, f+' evidence and review status'), evidenceStatus(f))))),
    diffBox);
}
function compareRadarSection() {
  const COLORS = ['#000000', '#9B1C2E', '#004494'];
  const state = { filter: 'all', selected: [] };
  const mount = h('div', {'data-compare-radar':'true'});
  const picker = h('div', {class:'compare-picker'});
  const note = h('p', {class:'hint'}, 'Compare up to three cases on one radar (series colours A/B/C). Toggle national vs city to filter the picker. Example data only.');

  function projectLabel(p) {
    return `${p.country}${p.geo_name ? ' / ' + p.geo_name : ''} [${p.geo_level}]`;
  }
  function filtered() {
    if (state.filter === 'national') return PROJECTS.filter(p => p.geo_level === 'national' && !p.legacy);
    if (state.filter === 'city') return PROJECTS.filter(p => (p.geo_level === 'city' || p.geo_level === 'regional') && !p.legacy);
    return PROJECTS.filter(p => !p.legacy);
  }
  async function redraw() {
    const ids = state.selected.slice(0, 3);
    if (!ids.length) {
      mount.replaceChildren(h('p', {class:'hint'}, 'Select one to three cases above.'));
      return;
    }
    const docs = [];
    for (const id of ids) {
      try { docs.push({ id, doc: await api('GET', `/api/projects/${id}`) }); }
      catch (e) { /* skip missing */ }
    }
    const target = h('div', {});
    const series = docs.map((row, i) => {
      const p = PROJECTS.find(x => x.id === row.id) || {};
      return {
        id: row.id,
        label: projectLabel({ country: row.doc.meta.country, geo_name: row.doc.geo_name, geo_level: row.doc.geo_level || p.geo_level }),
        values: meanBarriers(row.doc),
        color: COLORS[i % COLORS.length],
        dash: i === 0 ? null : (i === 1 ? '6 4' : '2 3'),
        marker: ['circle', 'square', 'triangle'][i % 3],
        fillOpacity: 0.08
      };
    });
    NsiRadar.mount(target, {
      title: 'F1-F7 comparison (Example data)',
      example: true,
      showTable: true,
      shortLabels: true,
      size: 720,
      series,
      axes: FIDS().map(f => ({ id: f, short: f, label: FW.functions[f].name }))
    });
    mount.replaceChildren(target);
  }
  function renderPicker() {
    const list = filtered();
    picker.replaceChildren(
      h('p', {}, 'Show: ',
        [['all','All levels'],['national','National'],['city','City / regional']].map(([v,lab]) =>
          h('label', {style:'margin-right:12px'}, h('input', {type:'radio', name:'compare-filter', checked: state.filter===v, onchange: () => { state.filter = v; renderPicker(); }}), ' '+lab)
        )
      ),
      h('p', {}, list.map(p => h('label', {style:'display:inline-block;margin:4px 12px 4px 0'},
        h('input', {
          type: 'checkbox',
          checked: state.selected.includes(p.id),
          disabled: !state.selected.includes(p.id) && state.selected.length >= 3,
          onchange: (e) => {
            if (e.target.checked) {
              if (state.selected.length >= 3) return;
              state.selected = [...state.selected, p.id];
            } else state.selected = state.selected.filter(x => x !== p.id);
            renderPicker(); redraw();
          }
        }), ' ', projectLabel(p)
      ))),
      h('p', {},
        h('button', {type:'button', onclick: () => {
          const nat = PROJECTS.find(p => p.id === 'montenegro-urban_mobility_sump');
          const city = PROJECTS.find(p => p.id === 'montenegro-urban_mobility_sump-city-podgorica');
          state.filter = 'all';
          state.selected = [nat, city].filter(Boolean).map(p => p.id);
          renderPicker(); redraw();
        }}, 'Preset: Montenegro national vs Podgorica'),
        ' ',
        h('button', {type:'button', onclick: () => {
          state.filter = 'all';
          state.selected = PROJECTS.filter(p => !p.legacy).slice(0, 3).map(p => p.id);
          renderPicker(); redraw();
        }}, 'Preset: all three example cases')
      )
    );
  }
  renderPicker();
  // default: all three for deck QA
  state.selected = PROJECTS.filter(p => !p.legacy).slice(0, 3).map(p => p.id);
  renderPicker();
  redraw();
  return h('section', {'data-compare':'true'}, h('h2', {}, 'Compare cases (overlay radar)'), note, picker, mount);
}
function localDiagram(path, label, className='local-diagram') {
  const box=h('div', {class:className, 'aria-label':label});
  fetch('/assets/visualize/'+path).then(r=>{if(!r.ok) throw new Error('Diagram unavailable');return r.text();}).then(text=>{
    const svg=new DOMParser().parseFromString(text,'image/svg+xml').documentElement;
    if(svg.localName!=='svg' || svg.querySelector('script,foreignObject')) throw new Error('Invalid local diagram');
    box.append(document.importNode(svg,true));
  }).catch(()=>box.append(h('p', {}, label)));
  return box;
}
function flowSection() {
  return h('section', {}, h('h2', {}, 'Assessment → Co-design → Recommendations'),
    h('p', {class:'process-flow'}, 'Assessment and evidence → Co-design in JRC workshops → Recommendations and NDE-reviewed draft'),
    localDiagram('flow/tool-logic-horizontal.svg', 'Example workflow: assessment, Catalyst I, stress test, Catalyst II, CTCN and optional finance'),
    h('p', {class:'hint'}, 'AI is optional only at Catalyst I and II. Human review is not NDE sign-off. Follow-on finance is illustrative, not a funding commitment.'));
}
function blockingSection() {
  const box=h('section', {}, h('h2', {}, 'TIS blocking and inducing mechanisms: discussion hypotheses'),
    h('p', {}, 'Local heuristics: barriers scored 2 or 3 suggest blocking hypotheses; complete scores of 0 or 1 suggest potential inducing conditions. Hypothesis for workshop review: not established causation. Missing scores do not imply enabling conditions.'));
  const id=PID;
  flush().then(()=>api('GET', `/api/projects/${id}/context`)).then(data=>{
    if (PID!==id) return;
    for (const [key, title] of [['blocking_mechanisms','Blocking hypotheses'], ['inducing_mechanisms','Inducing hypotheses']]) {
      box.append(h('h3', {}, title));
      const items=data[key] || [];
      box.append(...items.map(b=>h('div', {class:'card'},
        h('h3', {}, localDiagram('icons/'+b.icon+'-32.svg', b.title, 'mechanism-icon'), ' '+b.title),
        h('p', {}, b.functions.join(', ')+': '+b.status), h('p', {class:'hint'}, 'Sources: '+b.sources.join(', ')),
        b.functions.map(f=>h('details', {}, h('summary', {}, f+' source evidence'), evidenceStatus(f))))));
      if (!items.length) box.append(h('p', {}, 'No hypothesis triggered. Missing scores are not evidence that barriers are absent.'));
    }
  }).catch(showErrors);
  return box;
}

function decisionSection() {
  const c=P.ctcn_decisions || {objective:'', portfolio_ids:[], gap_indexes:[]};
  const update=()=>{ P.ctcn_decisions=c; changed(); };
  const choose=(key,value,checked)=>{c[key]=checked?[...new Set([...(c[key]||[]),value])]:(c[key]||[]).filter(x=>x!==value);update();};
  return h('section', {}, h('h2', {}, '1. Decide the CTCN request focus'),
    h('p', {class:'banner-draft'}, 'Decision → Annex 3 fields → draft. Reviewer check (human) is not NDE sign-off.'),
    h('label', {}, 'Technical-assistance objective (draft)', textarea(c.objective, v=>{c.objective=v;update();})),
    h('h3', {}, 'Select gaps to prioritize'), (P.sump_gaps||[]).map((g,i)=>h('p', {}, h('label', {}, h('input', {type:'checkbox',checked:(c.gap_indexes||[]).includes(i),onchange:e=>choose('gap_indexes',i,e.target.checked)}), ' '+g.text))),
    h('h3', {}, 'Select Catalyst actions for requested assistance'), P.portfolio.map(p=>h('p', {}, h('label', {}, h('input', {type:'checkbox',checked:(c.portfolio_ids||[]).includes(p.id),onchange:e=>choose('portfolio_ids',p.id,e.target.checked)}), ' '+p.id+': '+(p.name||p.element)))),
    h('button', {class:'primary',onclick:async()=>{await flush();render();}}, 'Apply decisions to fields'),
    h('p', {class:'hint'}, 'Highlighted fields have selected decision sources. Manual field edits are preserved and remain explicitly unverified. Other required fields stay visible for completion.'));
}


// Prd-build snapshots are context only and never write diagnostic scores.
function publicEvidencePanel(peersOnly=false) {
  const box=h('section', {}, h('h2', {}, peersOnly ? 'CTCN public TA benchmark' : 'Public evidence and CTCN peers'));
  const id=PID;
  api('GET', `/api/projects/${id}/public-evidence`).then(data=>{
    if (id!==PID) return;
    const c=data.ctcn;
    box.append(h('p', {}, data.banner), h('p', {class:'hint'}, data.scope_note),
      h('p', {}, `${c.country}: ${c.country_count} TAs in the ${c.snapshot_total}-row snapshot. `,
        h('a', {href:c.source_url,target:'_blank',rel:'noopener'}, 'CTCN/UNEP public CSV'), ` · accessed ${c.accessed}`),
      h('p', {}, c.framing),
      h('div', {class:'case-grid'}, c.items.map(item=>h('article', {class:'card'},
        h('h3', {}, h('a', {href:item.url,target:'_blank',rel:'noopener'}, item.title)),
        h('p', {}, `${item.countries} · ${item.sectors} · ${item.phase}`),
        h('p', {}, `Objective: ${item.objective}. Assistance: ${item.assistance_type || 'Not specified'}.`),
        h('p', {class:'hint'}, `${item.relationship}. Credit: ${item.credit}. Accessed ${item.accessed}.`)))));
    if (!peersOnly) {
      box.append(h('details', {}, h('summary', {}, 'National indicator context: STIP, WDI and GII 2026'),
        data.indicators.map(v=>h('article', {class:'card'}, h('h3', {}, v.label),
          h('p', {}, `Value: ${v.value===null ? 'Not available' : v.value}${v.year ? ' · year '+v.year : ''}. Illustrative association: ${v.functions.join(', ')}.`),
          h('p', {}, v.note), h('p', {class:'hint'}, v.source+' · ',h('a',{href:v.url,target:'_blank',rel:'noopener'},'Source'), ' · accessed '+v.accessed)))),
        h('details', {}, h('summary', {}, 'STIP initiative examples (first three in supplied country seed)'),
          data.stip_examples.map(v=>h('p', {}, h('a',{href:v.url,target:'_blank',rel:'noopener'},v.title),
            ` · SurveyYear ${v.survey_year}. ${v.credit}. Accessed ${v.accessed}.`))),
        data.links.map(v=>h('p', {}, h('a',{href:v.url,target:'_blank',rel:'noopener'},v.title),' · accessed '+v.accessed)));
    }
    box.append(h('p', {class:'hint'}, h('a',{href:'/api/evidence-citations',target:'_blank',rel:'noopener'},'Snapshot citations and reuse boundaries'),
      ' · CTCN/UNEP attribution; no licence claim. Public TA history is not a completed Annex 3 form or approval of this draft.'));
  }).catch(showErrors);
  return box;
}

boot().catch(showErrors);
