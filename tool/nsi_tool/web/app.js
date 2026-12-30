// NSI mapping web UI: vanilla ES6, no build step. Talks to the JSON API in server.py.
"use strict";
let PROJECTS = [], FW = null, P = null, PID = null, TAB = -1, FOCUS_F = 0, SEL_ITEM = null, timer = null, saveTask = null;
let PROJECTOR = false, NEUTRAL_HEADER = false, LANG = "en", FOCUS_GROUP = "", LAST_VIEW = "", toastTimer = null;
let MIX_B_IDS = null, MENU = false;
const EMOB = -2;  // TAB value of the e-mobility case, which has its own page
const DONE = {};  // per project: guide steps ticked at the last render, so only new ticks animate
const tr = (en, es) => (LANG === "es" && es ? es : en);
const ES_GROUPS = { government: "Gobierno", industry: "Industria", academia: "Academia", civil_society: "Sociedad civil" };
const ES_FN_NAMES = {
  F1: "Desarrollo y difusion de conocimiento", F2: "Experimentacion emprendedora", F3: "Formacion de mercados",
  F4: "Orientacion de la busqueda", F5: "Movilizacion de recursos", F6: "Legitimacion", F7: "Externalidades positivas",
};
const ES_FN_EXPLAIN = {
  F1: "Tienen universidades, agencias y empresas los datos, I+D y acceso abierto para mejorar la tecnologia localmente?",
  F2: "Existen pilotos reales, bancos de prueba o sandboxes donde empresas y servicios prueban soluciones?",
  F3: "Crean las tarifas, compras publicas y normas una demanda estable para la tecnologia climatica?",
  F4: "Dan las leyes, NDC, planes hidricos y hojas de ruta una senal clara y predecible a largo plazo?",
  F5: "Son accesibles el financiamiento asequible, el personal tecnico calificado y la infraestructura habilitante?",
  F6: "Confian la ciudadania, municipios y actores establecidos en la transicion, o existe resistencia?",
  F7: "Ayudan plataformas compartidas, clusters de proveedores y redes regionales a escalar el aprendizaje?",
};
const ES_EXPLAINERS = {
  goal_profile: "Elija el resultado nacional principal. La herramienta ajusta los pesos 1-10 a su mandato, manteniendo la decision final en el pais.",
  benchmark: "Compare su sistema local, regional o nacional con una metodologia global reconocida (0 = brecha, 3 = cumplido). Puntajes 0 o 1 destacan prioridades para Etapas 1 y 2.",
  priority_rule: "Por que maximo 2 prioridades Altas? Evita listas donde todo es urgente y enfoca el taller en los mayores cuellos de botella.",
  barrier_scale: "Escala simple de barreras: 0 = funciona bien; 1 = friccion menor; 2 = barrera importante; 3 = bloqueo severo.",
  mlp_levels: "Perspectiva multinivel simple: Paisaje = fuerzas externas (sequia, precios); Regimen = leyes, ministerios y empresas actuales; Nicho = pilotos y nuevas iniciativas.",
  maturity: "La madurez indica que construir primero: en Emergencia priorice datos y pilotos (F1/F2) antes de escalar mercado (F3); en Aceleracion enfoque normas y financiamiento (F3/F5).",
  portfolio_grid: "La matriz 3x3 equilibra su cartera: Fila 1 = Reglas y programas; Fila 2 = Inversion y proyectos; Fila 3 = Procesos, intermediacion y servicios.",
  selection_score: "Puntaje 1-10 transparente (Ajuste a barreras + Contexto local + Cierre de brechas + Evidencia) para guiar la seleccion en taller.",
  cff_drawer: "Por que esta plegado el menu de sugerencias? Para que el pais exprese primero sus propias prioridades sin sesgo de anclaje. Todo elemento elegido inicia como 'Sugerido' hasta validarlo.",
  pathways: "Una ruta ordena las acciones en el tiempo: Fase 1 (0-18 meses) construye capacidades y pilotos; Fase 2 (18-36 meses) escala tarifas y financiamiento.",
  ctcn_rubric: "Puntaje 0-100 de preparacion CTCN verifica trazabilidad, responsables nacionales y validacion. Solo la NDE del pais firma y envia oficialmente.",
  attachments: "Adjunte documentos nacionales opcionales (NDC, BTR, TNA/TAP, NAP, SUMP, planes hidricos o listas de actores). Se mantienen localmente y alimentan la evidencia y las solicitudes.",
  applications: "No todas las ventanas publicas encajan igual: los borradores editables aplican a asistencia tecnica y preparacion; las ventanas de inversion generan esqueletos de nota conceptual con brechas humanas explicitas.",
};
function explainer(key, fnId = null) {
  if (fnId) {
    const txt = LANG === "es" ? ES_FN_EXPLAIN[fnId] : FW?.field_explainers?.functions?.[fnId];
    return txt ? h("p", { class: "field-explainer" }, h("strong", {}, tr("In plain English: ", "En lenguaje claro: ")), txt) : "";
  }
  const txt = LANG === "es" ? ES_EXPLAINERS[key] : FW?.field_explainers?.[key];
  return txt ? h("p", { class: "field-explainer" }, h("strong", {}, tr("Plain-English guide: ", "Guia clara: ")), txt) : "";
}
const SESSION_KEY = (id) => `nsi-session-v1:${id}`;
function saveLocalSession(id, doc) {
  try { if (id && doc) localStorage.setItem(SESSION_KEY(id), JSON.stringify({ saved_at: new Date().toISOString(), doc })); } catch (e) {}
}
function loadLocalSession(id) {
  try { const raw = localStorage.getItem(SESSION_KEY(id)); return raw ? JSON.parse(raw) : null; } catch (e) { return null; }
}
function clearLocalSession(id) {
  try { localStorage.removeItem(SESSION_KEY(id)); } catch (e) {}
}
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
  // A placeholder alone is not a label: reuse it as the accessible name.
  return h("input", { type: "text", value: cur ?? "", "aria-label": attrs?.placeholder, ...attrs, oninput: (e) => onchange(e.target.value) });
}
function textarea(cur, onchange, label) {
  const t = h("textarea", { "aria-label": label, oninput: (e) => onchange(e.target.value) });
  t.value = cur ?? "";
  return t;
}
const arrow = () => h("span", { class: "arrow", "aria-hidden": "true" }, "→");
const cap = (s) => s[0].toUpperCase() + s.slice(1);
// Friendly empty state: says what is missing and what to do about it.
const empty = (title, hint, action) => h("div", { class: "empty" }, h("span", { class: "empty-art", "aria-hidden": "true" }, "+"),
  h("p", { class: "empty-title" }, title), h("p", { class: "empty-hint" }, hint), action || "");
function progressBar(done, total, label) {
  return h("span", { class: "bar", role: "progressbar", "aria-label": label, "aria-valuemin": 0, "aria-valuemax": total, "aria-valuenow": done },
    h("span", { style: `width:${total ? Math.round(done / total * 100) : 0}%` }));
}
function toast(msg, party = false) {
  const t = $("#toast");
  t.replaceChildren(h("span", { class: "tick", "aria-hidden": "true" }, "✓"), h("span", {}, msg));
  t.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove("show"), 4500);
  // Small celebration; skipped when the user prefers reduced motion.
  if (party && !$(".confetti") && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
    const c = h("div", { class: "confetti", "aria-hidden": "true" }, Array.from({ length: 18 }, (_, i) =>
      h("i", { style: `--dx:${Math.round(Math.cos(i / 18 * 6.28) * (90 + (i % 4) * 45))}px;--dy:${Math.round(-110 - Math.abs(Math.sin(i * 1.7)) * 170)}px` })));
    document.body.append(c);
    setTimeout(() => c.remove(), 1200);
  }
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
function setSave(text, cls) { $("#save").textContent = text; $("#save").className = cls; }
function changed(rerender = false) {
  setSave("Saving...", "");
  clearTimeout(timer);
  timer = setTimeout(save, 600);
  if (rerender) render();
  else {
    document.querySelectorAll('[data-radar]').forEach(node=>node.replaceWith(radarSection()));
    progressUI();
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
  saveLocalSession(PID, P);
  try {
    const d = await api("PUT", `/api/projects/${PID}`, P);
    P.meta = d.meta;
    saveLocalSession(PID, P);
    setSave(tr(`Saved (v${d.meta.version})`, `Guardado (v${d.meta.version})`), "ok");
    showErrors(null);
    if (TAB === 1) loadDivergence();
    return true;
  } catch (e) {
    setSave(tr("Saved in browser", "Guardado en navegador"), "ok");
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
async function reload(ignoreLocal = false) {
  const srvDoc = await api("GET", `/api/projects/${PID}`);
  const local = !ignoreLocal && loadLocalSession(PID);
  if (local && local.doc && local.doc.meta?.country === srvDoc.meta?.country && local.doc.meta?.sector === srvDoc.meta?.sector && (local.doc.meta?.version || 1) >= (srvDoc.meta?.version || 1)) {
    P = local.doc;
    setSave(tr("Restored browser session", "Sesion local restaurada"), "ok");
  } else {
    P = srvDoc;
  }
  MIX_B_IDS = null;
  Object.keys(GP_CACHE).forEach((ck) => { if (ck.startsWith(PID + ":")) delete GP_CACHE[ck]; });
  render();
}

// ---- helpers ----
const highCount = (getter) => FIDS().filter((f) => getter(f) === "High").length;
function prioritySelect(cur, getter, onchange, allowEmpty = false, label = "Priority") {
  // Max-2-High rule enforced live: High is disabled once two other functions are High.
  const full = highCount(getter) >= FW.max_high && cur !== "High";
  return h("select", { "aria-label": label, onchange: (e) => onchange(e.target.value) }, allowEmpty ? opt("", "-", cur || "") : "", ["High", "Medium", "Low"].map((v) => opt(v, v, cur, v === "High" && full)));
}
// Segmented 0-3 score: one big target per value, arrow keys move the choice.
function seg(label, cur, onpick) {
  const box = h("span", { class: "seg", role: "radiogroup", "aria-label": `Barrier score from 0 (none) to 3 (severe) if not met: ${label}` });
  const pick = (v, focus) => {
    onpick(v);
    [...box.children].forEach((b, k) => { b.setAttribute("aria-checked", String(k === v)); b.tabIndex = k === v ? 0 : -1; });
    if (focus) box.children[v].focus();
  };
  box.append(...[0, 1, 2, 3].map((v) => h("button", { type: "button", role: "radio", class: "s" + v, "aria-checked": String(v === cur), tabindex: v === cur ? 0 : -1, onclick: () => pick(v),
    onkeydown: (e) => { const d = { ArrowRight: 1, ArrowUp: 1, ArrowLeft: -1, ArrowDown: -1 }[e.key]; if (d) { e.preventDefault(); e.stopPropagation(); pick(Math.max(0, Math.min(3, v + d)), true); } } }, String(v))));
  return box;
}
function barrierEditor(f, list, setList) {
  const qs = FW.functions[f].questions;
  if (!list || !list.length) return h("button", { type: "button", onclick: () => { setList(qs.map(() => 0)); changed(true); } }, "Score barriers");
  return h("div", { class: "barriers" }, qs.map((q, i) => h("div", { class: "barrier-row" }, seg(q, list[i] ?? 0, (v) => { list[i] = v; changed(); }), h("span", { class: "q" }, `not met: ${q}`))),
    h("div", {}, h("button", { type: "button", class: "quiet", onclick: () => { setList([]); changed(true); } }, "Clear scores")));
}
const nextId = (prefix, arr) => prefix + (Math.max(0, ...arr.map((x) => +String(x.id).replace(/\D/g, "") || 0)) + 1);
const groups = () => [...new Set([...FW.stakeholder_groups, ...FIDS().flatMap((f) => Object.keys(P.functions[f].group_scores || {}))])];
const frozen = (ws) => !!P.workshops[ws];
const caseName = (d) => d.meta.country + (d.geo_name ? " / " + d.geo_name : "");

// ---- journey: plain-English stage info and a progress guide (a prompt, never a validation) ----
const STEPS_ES = ["Evidencia", "Taller 1", "Cartera y pruebas", "Taller 2", "Revision y cierre", "Resultados", "Borrador CTCN"];
const stepShort = (i) => (LANG === "es" && STEPS_ES[i] ? STEPS_ES[i] : STEPS[i].short);
const STEPS = [
  { short: "Evidence pack", title: "Evidence pack", how: "Collect documents and draft first scores.",
    lead: "Gather what the country already knows. Add excerpts from key documents, then draft a first score for each of the 7 functions." },
  { short: "Workshop 1", title: "Workshop 1: making sense of the system", how: "Groups score the 7 functions and compare views.",
    lead: "Put this on the projector. Each stakeholder group scores one function at a time, then the room looks at where the groups disagree." },
  { short: "Portfolio", title: "Portfolio and stress test", how: "Map actions on the grid and test the mix.",
    lead: "Between the workshops, place existing and proposed actions on the grid, then test how well the mix holds up." },
  { short: "Workshop 2", title: "Workshop 2: transition pathways", how: "Build 1 or 2 pathways together.",
    lead: "Refine the portfolio together, line actions up into 1 or 2 pathways, and note what changed and why." },
  { short: "Review and sign-off", title: "Review and sign-off", how: "Check, export and hand over to the NDE.",
    lead: "Check the work is complete, record the internal review and download the outputs. The NDE signature happens outside this tool." },
  { short: "Results", title: "Results and Catalyst outputs",
    lead: "See the country map and download the plans that feed the JRC workshops." },
  { short: "CTCN draft", title: "CTCN draft",
    lead: "Decide what to ask for, then tidy the Annex 3 draft fields. The NDE reviews and signs outside this tool." },
];
// Each guide step: [label, done?, start of the heading of the section where it is done].
function stageChecks(d) {
  const fs = FIDS().map((f) => d.functions[f] || {}), ws = d.workshops || {}, ml = d.multilevel || {}, dec = d.ctcn_decisions || {};
  const highs = FIDS().filter((f) => d.functions[f]?.priority === "High");
  const scoring = new Set(fs.flatMap((v) => Object.entries(v.group_scores || {}).filter(([, g]) => g.priority || (g.barriers || []).length).map(([k]) => k)));
  return [
    [["Add at least one evidence excerpt", (d.evidence || []).length > 0, "Evidence excerpts"],
      ["Score the barriers for all 7 functions", fs.every((v) => (v.barriers || []).length), "Draft scores"],
      ["Cite evidence for every function", fs.every((v) => (v.evidence || []).length), "Draft scores"]],
    [["Record scores from at least 2 stakeholder groups", scoring.size >= 2, "F"],
      ["Place items on all 3 levels of the multilevel map", ["landscape", "regime", "niche"].every((k) => (ml[k] || []).length), "Multilevel"],
      ["Agree the maturity phase of the system", !!d.maturity?.system, "Maturity"],
      ["Freeze the Workshop 1 snapshot", !!ws.ws1, "Freeze"]],
    [["Add actions to the portfolio grid", (d.portfolio || []).length > 0, "Portfolio grid"],
      ["Cover every High function with an action", highs.length > 0 && highs.every((f) => (d.portfolio || []).some((i) => (i.functions || []).includes(f))), "Portfolio grid"],
      ["Run the stress test", (d.stress_results || []).length > 0, "Stress test"]],
    [["Build a pathway with at least one action", (d.pathways || []).some((p) => (p.phases || []).some((ph) => (ph.items || []).length)), "Pathway board"],
      ["Note what changed in the learning log", (ws.log || []).length > 0, "Learning log"],
      ["Freeze the Workshop 2 snapshot", !!ws.ws2, "Freeze"]],
    [["Freeze both workshop snapshots", !!ws.ws1 && !!ws.ws2, "Validation checklist"],
      ["Record the internal review", d.meta.status === "reviewed", "Internal diagnostic review"]],
    [],
    [["Write the technical-assistance objective", !!(dec.objective || "").trim(), "1. Decide"],
      ["Select at least one gap or action", (dec.gap_indexes || []).length + (dec.portfolio_ids || []).length > 0, "1. Decide"]],
  ];
}
const headings = () => [...document.querySelectorAll("#main section > h2")];
function jumpTo(hd) {
  if (!hd) return;
  hd.tabIndex = -1;
  hd.scrollIntoView({ block: "start" });
  hd.focus({ preventScroll: true });
}
function go(tab) {
  TAB = tab;
  history.pushState(null, "", TAB === EMOB ? "#e-mobility" : TAB < 0 || !PID ? location.pathname : `#${PID}/${TAB}`);
  render();
}
function setProjector(on) {
  PROJECTOR = !!on;
  document.documentElement.classList.toggle("projector-mode", PROJECTOR);
  try { localStorage.setItem("nsi-projector", PROJECTOR ? "1" : ""); } catch (e) { /* private mode: not remembered */ }
  render();
}
function setNeutralHeader(on) {
  NEUTRAL_HEADER = !!on;
  try { localStorage.setItem("nsi-neutral-header", NEUTRAL_HEADER ? "1" : ""); } catch (e) {}
  const stripHost = $("#partner-header");
  if (stripHost) stripHost.replaceChildren(partnerStrip());
  renderNav();
}
function setLang(l) {
  LANG = l === "es" ? "es" : "en";
  try { localStorage.setItem("nsi-lang", LANG); } catch (e) {}
  document.documentElement.lang = LANG;
  render();
}
function renderNav() {
  $("#primary-nav").replaceChildren(
    h("button", { id: "nav-home", class: TAB === -1 ? "on" : "", "aria-current": TAB === -1 ? "page" : null, onclick: () => go(-1) }, tr("All cases", "Todos los casos")),
    h("button", { id: "nav-emob", class: TAB === EMOB ? "on" : "", "aria-current": TAB === EMOB ? "page" : null, onclick: () => go(EMOB) }, tr("E-mobility", "Electromovilidad")),
    h("a", { href: "/toolkit", target: "_blank", rel: "noopener" }, tr("Toolkit", "Guia practica")),
    h("details", { class: "nav-more", open: MENU, ontoggle: (e) => { MENU = e.target.open; } }, h("summary", {}, tr("View", "Vista")), h("div", { onclick: () => { MENU = false; $(".nav-more").open = false; } },
    h("button", { id: "nav-lang", "aria-pressed": String(LANG === "es"), title: "Switch interface language between English and Spanish", onclick: () => setLang(LANG === "es" ? "en" : "es") },
      LANG === "es" ? "EN / ES: Espanol" : "EN / ES: English"),
    h("button", { id: "nav-logos", "aria-pressed": String(NEUTRAL_HEADER), title: "Hide partner logos for external calls until official clearance is confirmed", onclick: () => setNeutralHeader(!NEUTRAL_HEADER) },
      NEUTRAL_HEADER ? tr("Show partner logos", "Mostrar logos") : tr("Text-only header", "Solo texto")),
    h("button", { id: "nav-projector", "aria-pressed": String(PROJECTOR), title: "Bigger type and less clutter for the room. Shortcut: P", onclick: () => setProjector(!PROJECTOR) },
      PROJECTOR ? tr("Exit projector mode", "Salir proyector") : tr("Projector mode", "Modo proyector")))));
}
// Stepper, breadcrumb and stage header all read the same guide steps. Runs on every edit.
function progressUI() {
  const nav = $("#tabs"), crumbs = $("#crumbs");
  nav.hidden = !P || TAB < 0;
  if (nav.hidden) { nav.replaceChildren(); crumbs.replaceChildren(); return; }
  const checks = stageChecks(P), now = checks.map((list) => list.map((c) => c[1])), before = DONE[PID];
  const just = (i, k) => !!before && now[i][k] && !before[i]?.[k];
  const full = (flags) => flags.length > 0 && flags.every(Boolean);
  const flat = now.flat(), got = flat.filter(Boolean).length;
  nav.replaceChildren(h("div", { class: "journey-inner" }, h("ol", { class: "steps" }, STEPS.map((s, i) => {
    const n = now[i].length, d = now[i].filter(Boolean).length;
    return h("li", { class: i <= TAB ? "reached" : "" }, h("button", { id: "step-" + i, type: "button",
      class: "step" + (full(now[i]) ? " done" : "") + (full(now[i]) && before && !full(before[i] || []) ? " just" : ""), "aria-current": i === TAB ? "step" : null, onclick: () => go(i) },
      h("span", { class: "ring", "aria-hidden": "true", style: `--p:${n ? d / n * 100 : 0}` }, h("span", { class: "dot" }, full(now[i]) ? "✓" : String(i))),
      h("span", { class: "step-name" }, stepShort(i)), h("span", { class: "sr-only" }, n ? `, ${d} of ${n} guide steps done` : ", outputs")));
  }))));
  crumbs.replaceChildren(h("button", { id: "crumb-home", type: "button", onclick: () => go(-1) }, tr("All cases", "Todos los casos")), h("span", { "aria-hidden": "true" }, "›"),
    h("span", {}, caseName(P)), h("span", { "aria-hidden": "true" }, "›"), h("span", { "aria-current": "page" }, stepShort(TAB)),
    P.meta.illustrative ? h("span", { class: "badge-example" }, "Example data") : "",
    h("span", { class: "overall" }, "Overall progress", progressBar(got, flat.length, "Overall progress"), `${got} of ${flat.length} steps`));
  const old = $(".stage-head");
  if (old) {
    const s = STEPS[TAB], list = checks[TAB], d = now[TAB].filter(Boolean).length, todo = list.find((c) => !c[1]), next = TAB < STEPS.length - 1 ? TAB + 1 : -1;
    const cta = todo ? h("button", { id: "cta", type: "button", class: "cta", onclick: () => jumpTo(headings().find((x) => x.textContent.startsWith(todo[2]))) }, "Next: " + todo[0], arrow())
      : h("button", { id: "cta", type: "button", class: "cta", onclick: () => go(next) }, next < 0 ? "Back to all cases" : "Continue to " + STEPS[next].short, arrow());
    old.replaceWith(h("header", { class: "stage-head" },
      h("div", {}, h("p", { class: "stage-kicker" }, TAB <= 4 ? "Stage " + TAB : "Outputs"), h("h1", {}, s.title), h("p", { class: "lead" }, s.lead),
        FW.stages[TAB] ? h("p", { class: "stage-who" }, "Who: " + FW.stages[TAB].who) : "", h("div", { class: "stage-next" }, cta)),
      list.length ? h("div", {}, h("p", { class: "checklist-title" }, "Progress guide (a prompt, not a validation)"),
        h("ul", { class: "checklist" }, list.map(([label, ok], k) => h("li", { class: (ok ? "done" : "") + (just(TAB, k) ? " just" : "") },
          h("span", { class: "tick", "aria-hidden": "true" }, "✓"), h("span", {}, label, h("span", { class: "sr-only" }, ok ? " (done)" : " (to do)"))))),
        h("div", { class: "stage-progress" }, progressBar(d, list.length, "Stage progress"), `${d} of ${list.length} done`))
        : h("div", {}, h("p", { class: "checklist-title" }, "Nothing to tick here"), h("p", {}, "These outputs update by themselves as you work through the stages.")),
      TAB === 0 || TAB === 1 || TAB === 5 ? h("div", { class: "head-strip" }, functionStrip(P, true), stripKey()) : "",
      h("nav", { class: "jump", "aria-label": "On this page" }, "On this page:",
        headings().map((hd, i) => h("button", { type: "button", onclick: () => jumpTo(headings()[i]) }, hd.firstChild.textContent.split(/[:(]/)[0].trim())))));
  }
  DONE[PID] = now;
  if (before) now.forEach((flags, i) => { if (full(flags) && !full(before[i] || [])) toast(`${STEPS[i].short}: every guide step is ticked. Nice work!`, true); });
}

// ---- tabs ----
const TABS = [["0 Evidence pack", stage0], ["1 Workshop 1", stage1], ["2 Portfolio & stress", stage2], ["3 Workshop 2", stage3], ["4 Validation", stage4], ["Results / Catalyst", mapTab], ["CTCN request", ctcnTab]];
// The seven functions as one strip, coloured by mean barrier. Same reading on home, stage and results pages.
function functionStrip(doc, names = false) {
  const means = meanBarriers(doc);
  return h("ul", { class: "fn-strip" + (names ? " named" : ""), "aria-label": "Mean barrier per function, 0 works well, 3 severe" }, FIDS().map((f, i) =>
    h("li", { class: "sev-" + (means[i] == null ? "none" : Math.min(3, Math.round(means[i]))), title: `${f} ${FW.functions[f].name}: ${means[i] == null ? "not scored" : means[i] + " of 3"}` },
      h("b", {}, f), h("span", {}, means[i] == null ? "open" : means[i].toFixed(1)), names ? h("small", {}, FW.functions[f].name) : "")));
}
const stripKey = () => h("p", { class: "strip-key" }, "Barriers per function: ", ["works well", "small", "clear", "severe"].map((x, i) => h("span", {}, h("i", { class: "sev-" + i, "aria-hidden": "true" }), x)));
function homeTab() {
  const cases = PROJECTS.filter(p => !p.legacy), lead = cases.filter((p) => p === (cases.find((q) => q.country === p.country && q.geo_level === "national") || cases.find((q) => q.country === p.country)));
  const startNew = () => { const d = $("#new"); d.open = true; d.scrollIntoView({ block: "center" }); d.querySelector("input").focus({ preventScroll: true }); };
  const place = (p) => p.geo_name ? p.geo_name + (p.geo_level === "regional" ? " region" : "") : p.country;
  const body = (p, sub) => {
    const live = h("div", { class: "case-live" }, h("p", { class: "case-progress" }, "Loading..."));
    api("GET", `/api/projects/${p.id}`).then((d) => {
      const flat = stageChecks(d).flat(), got = flat.filter((c) => c[1]).length;
      live.replaceChildren(functionStrip(d), h("p", { class: "case-progress" }, `${got} of ${flat.length} steps done`, progressBar(got, flat.length, "Case progress")));
    }).catch(() => live.replaceChildren(h("p", { class: "case-progress" }, "Progress not available")));
    return [h("div", { class: "case-meta" }, h("span", { class: "chip-level" }, p.geo_level), p.illustrative ? h("span", { class: "badge-example" }, "Example data") : ""),
      h(sub ? "h3" : "h2", {}, place(p)), h("p", { class: "case-sector" }, FW.sectors[p.sector]?.name || p.sector), live,
      h("button", { class: sub ? "btn" : "btn primary", "aria-label": "Open case " + place(p), onclick: async () => {
        try { await flush(); PID = p.id; $("#project").value = PID; P = await api("GET", `/api/projects/${PID}`); go(0); }
        catch (err) { showErrors(err); }
      } }, "Open case", arrow())];
  };
  const block = (p) => h("article", { class: "country case-card" + (HEROES[p.country] ? "" : " plain") }, hero(p.country), h("div", { class: "country-main" }, body(p, false)),
    cases.filter((q) => q.country === p.country && q !== p).map((q) => h("div", { class: "country-sub" }, body(q, true))));
  return [h("header", { class: "home-head" }, h("div", {}, h("h1", { class: "h1" }, "See what holds a climate technology back, and plan the way forward"),
      h("p", { class: "lead" }, "One case is one place and one sector. Score seven functions of the innovation system, choose actions and carry the result into a support request."),
      h("p", { class: "home-actions" }, h("button", { type: "button", class: "cta", onclick: startNew }, "Start a new case", arrow()))),
      h("ol", { class: "home-fns", "aria-label": "The seven functions" }, FIDS().map((f) => h("li", {}, h("b", {}, f), FW.functions[f].name)))),
    h("div", { class: "home-title" }, h("h2", {}, "Country cases"), stripKey()),
    cases.length ? h("div", { class: "countries" }, lead.map(block))
      : empty("No cases yet", "Create your first case to begin. You only need a country and a sector."),
    h("article", { class: "feature" }, h("div", {}, h("p", { class: "stage-kicker" }, "New case"), h("h2", {}, "E-mobility: when does the change carry itself?"),
        h("p", {}, "Choose a country. The tool draws the path to electric vehicles, checks the tipping point with four tests, calculates bankability and writes the summary."),
        h("button", { type: "button", class: "cta", onclick: () => go(EMOB) }, "Open the e-mobility case", arrow())), EM.teaser()),
    h("section", { class: "flat" }, h("h2", {}, "How it works"),
      h("ol", { class: "how" }, FW.stages.map((s) => h("li", {}, h("strong", {}, STEPS[s.id].short), STEPS[s.id].how, h("span", { class: "hint" }, "Who: " + s.who))))),
    h("details", { class: "geo" }, h("summary", {}, "How national, regional and city cases fit together"),
      localDiagram('hierarchy/geo-levels-compact.svg', 'Example hierarchy: national, regional and city'))];
}
// Remember which control had focus so a re-render does not throw keyboard users back to the top.
function focusKey() {
  const a = document.activeElement, m = $("#main");
  if (!a || a === document.body) return null;
  if (a.id) return { id: a.id };
  if (!m.contains(a)) return null;
  const path = [];
  for (let n = a; n !== m; n = n.parentNode) path.unshift([...n.parentNode.children].indexOf(n));
  return { path, tag: a.tagName };
}
function refocus(k) {
  if (!k) return;
  const n = k.id ? document.getElementById(k.id) : k.path.reduce((x, i) => x?.children[i], $("#main"));
  if (n && (k.id || n.tagName === k.tag) && n !== document.activeElement) n.focus({ preventScroll: true });
}
function sessionTools() {
  const imp = h("input", { type: "file", accept: ".json,application/json", style: "display:none", onchange: async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    try {
      const parsed = JSON.parse(await f.text());
      if (!parsed || !parsed.functions || !parsed.meta) throw new Error("Missing project functions or meta");
      P = parsed;
      saveLocalSession(PID, P);
      MIX_B_IDS = null;
      toast(tr("Session JSON loaded into browser.", "Sesion JSON cargada en el navegador."));
      changed(true);
    } catch (err) {
      showErrors(new Error("Invalid session JSON: " + err.message));
    } finally { e.target.value = ""; }
  } });
  return h("span", { class: "session-tools" },
    h("button", { type: "button", class: "quiet", title: "Download your live working session as JSON", onclick: () => {
      const blob = new Blob([JSON.stringify(P, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob), a = h("a", { href: url, download: `${PID}-session.json` });
      a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
      toast(tr(`Exported ${PID}-session.json`, `Exportado ${PID}-session.json`));
    } }, tr("Export session .json", "Exportar sesion .json")),
    h("label", { class: "btn quiet", role: "button", tabindex: "0", title: "Load a previously exported session JSON" }, tr("Import session .json", "Importar sesion .json"), imp),
    h("button", { type: "button", class: "quiet", title: "Discard local browser edits and reload baseline", onclick: async () => {
      clearLocalSession(PID);
      await reload(true);
      toast(tr("Reset to server baseline.", "Restablecido a la linea base."));
    } }, tr("Reset baseline", "Restablecer")));
}
function render() {
  const view = PID + ":" + TAB, moved = view !== LAST_VIEW, key = focusKey(), main = $("#main");
  LAST_VIEW = view;
  renderNav();
  const want = TAB === EMOB ? "#e-mobility" : !P || TAB < 0 ? "" : `#${PID}/${TAB}`;
  if (location.hash !== want) history.replaceState(null, "", want || location.pathname);
  document.body.dataset.view = TAB === EMOB ? "emobility" : TAB < 0 ? "home" : "stage";
  if (TAB === EMOB) main.replaceChildren(...EM.page());
  else if (!P) {
    $("#badges").replaceChildren();
    main.replaceChildren(...homeTab());
  } else {
    const m = P.meta;
    $("#badges").replaceChildren(
      h("span", { class: "badge" }, `status: ${m.status}`),
      m.illustrative ? h("span", { class: "badge-example" }, tr("Example data: illustrative", "Datos de ejemplo: ilustrativos")) : "",
      sessionTools());
    main.replaceChildren(...[].concat(TAB === -1 ? homeTab() : [h("header", { class: "stage-head" }), ...[].concat(TABS[TAB][1]()), stageFoot()]));
  }
  progressUI();
  main.classList.toggle("enter", moved);
  if (moved) window.scrollTo({ top: 0, behavior: "instant" });
  // New screen: put focus on its title so screen readers announce it. Stepper keys keep their place.
  const title = moved && !(key?.id || "").startsWith("step-") && main.querySelector("h1");
  if (title) { title.tabIndex = -1; title.focus({ preventScroll: true }); } else refocus(key);
  if (P && TAB === 1 && !timer) loadDivergence();
  if (TAB >= 0 && P) $(".stage-head")?.classList.add("ready");
}
function stageFoot() {
  const prev = TAB - 1, next = TAB < STEPS.length - 1 ? TAB + 1 : -1;
  return h("div", { class: "stage-foot" },
    h("button", { type: "button", onclick: () => go(prev) }, "← Back: " + (prev < 0 ? "All cases" : STEPS[prev].short)),
    h("button", { type: "button", class: "primary", onclick: () => go(next) }, next < 0 ? "Finish: back to all cases" : "Next: " + STEPS[next].short, arrow()));
}

function contextSection() {
  const lines = (list) => (list || []).join("\n");
  const split = (text) => text.split("\n").map((v) => v.trim()).filter(Boolean);
  P.structure ||= {};
  const parentOptions = [["", "No parent"], ...PROJECTS.filter((p) => p.id !== PID && p.country === P.meta.country && p.sector === P.meta.sector && ({national:0,regional:1,city:2}[p.geo_level] < {national:0,regional:1,city:2}[P.geo_level])).map((p) => [p.id, `${p.country} ${p.geo_name || ""} [${p.geo_level}]`])];
  return h("section", {}, h("h2", {}, "Geographic scope and structural context"), h("p", {}, FW.workshop_input),
    h("div", {class:"cols"}, h("label", {}, "Level ", select(["national", "regional", "city"], P.geo_level, (v) => { P.geo_level=v; P.parent_project_id=null; changed(true); })),
      h("label", {}, " Region / municipality ", input(P.geo_name, (v) => { P.geo_name=v; changed(); })),
      h("label", {}, " Parent assessment ", select(parentOptions, P.parent_project_id || "", (v) => { P.parent_project_id=v || null; changed(); }))),
    h("p", {class:"hint"}, "One entry per line."),
    ["actors", "institutions", "networks", "technologies"].map((k) => h("label", {}, cap(k), textarea(lines(P.structure[k]), (v) => { P.structure[k]=split(v); changed(); }))),
    h("h3", {}, "Editable assumptions: Example data for pilots"), textarea(lines(P.assumptions), (v) => { P.assumptions=split(v); changed(); }, "Editable assumptions, one per line"),
    ["urban_mobility_sump", "industry"].includes(P.meta.sector) ? h("div", {}, P.meta.sector === "urban_mobility_sump" ? h("h3", {}, "SUMP delivery checklist: Example data") : "",
      (P.sump_stages || []).map((x) => h("div", {}, h("label", {}, h("input", {type:"checkbox", checked:x.done, onchange:(e) => { x.done=e.target.checked; changed(); }}), " " + x.stage), textarea(x.notes, (v) => { x.notes=v; changed(); }, "Notes for " + x.stage))),
      h("h3", {}, (P.meta.sector === "industry" ? "Industry" : "SUMP") + " coverage gaps: Example data hypotheses"),
      (P.sump_gaps || []).map((x, i) => h("div", {class:"card"}, textarea(x.text, (v) => { x.text=v; changed(); }, "Gap " + (i + 1)), h("div", {class:"field-row"}, input(x.functions.join(", "), (v) => { x.functions=split(v.replaceAll(",", "\n")); changed(); }, {placeholder:"F1, F4", "aria-label":"Functions for gap " + (i + 1)}), h("button", {onclick:() => { P.sump_gaps.splice(i,1); changed(true); }}, "Remove gap")))),
      h("button", {onclick:() => { (P.sump_gaps ||= []).push({text:"Example data: gap to assess", functions:[]}); changed(true); }}, "+ Add gap")) : "",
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

function waterSteepSection() {
  if (P.meta.sector !== "water_resilience" || !FW.water_resilience_steep) return "";
  const w = FW.water_resilience_steep;
  return h("section", {},
    h("h2", {}, "JRC Water Resilience Horizon Scanning (15 STEEP factors)"),
    h("p", { class: "hint" }, w.source, ". Mapped to TEC SPM 2023 functions F1-F7 as discussion prompts for Phase 0 and Workshop 1."),
    h("details", { open: true },
      h("summary", {}, "View 15 contextual factors and 3 transformative narratives"),
      h("table", {},
        h("tr", {}, ["Dimension", "Contextual factor", "TEC functions", "Implication"].map((x) => h("th", {}, x))),
        w.factors.map((f) => h("tr", {}, h("td", {}, h("strong", {}, f.dim)), h("td", {}, f.name), h("td", {}, f.functions.join(", ")), h("td", {}, f.note)))),
      h("ul", {}, w.narratives.map((n) => h("li", {}, n)))));
}

function goalProfileSection() {
  const profiles = FW.goal_profiles || {};
  const keys = Object.keys(profiles);
  if (!keys.length) return "";
  const curKey = profiles[P.goal_profile] ? P.goal_profile : "balanced";
  const cur = profiles[curKey];
  const w = cur.weights || {};
  return h("section", {},
    h("h2", {}, tr("Goal profile: what outcome are we aiming for?", "Perfil de objetivo: que resultado buscamos?")),
    explainer("goal_profile"),
    h("div", { class: "gp-controls" },
      h("label", {}, h("strong", {}, tr("Primary national goal ", "Objetivo nacional principal ")),
        select(keys.map((k) => [k, profiles[k].name]), curKey, (v) => {
          P.goal_profile = v;
          Object.keys(GP_CACHE).forEach((ck) => { if (ck.startsWith(PID + ":")) delete GP_CACHE[ck]; });
          toast(tr(`Goal profile switched to ${profiles[v].name}.`, `Objetivo cambiado a ${profiles[v].name}.`));
          changed(true);
        }, { "aria-label": "Primary national goal profile" }))),
    h("p", {}, cur.description),
    h("p", { class: "hint" },
      `Active 1-10 weights: Barrier fit ${w.barrier} | Shock resilience ${w.resilience} | Leverage ${w.leverage} | Readiness ${w.readiness}`,
      (cur.boost_functions || []).length ? ` | Mandate focus: ${cur.boost_functions.join(", ")}` : ""));
}

function benchmarkSection() {
  const bm = (FW.methodology_benchmarks || {})[P.meta.sector];
  if (!bm) return "";
  const levels = FW.benchmark_levels || [["not_started", "0 - Not started (gap)"], ["early", "1 - Early / ad-hoc"], ["developing", "2 - In place"], ["established", "3 - Established"]];
  const scoreMap = { not_started: 0, early: 1, developing: 2, established: 3 };
  const scores = (P.benchmark_scores ||= {});
  const criteria = bm.criteria || [];
  const rated = criteria.filter((c) => scores[c.id] in scoreMap);
  const pts = rated.reduce((s, c) => s + scoreMap[scores[c.id]], 0);
  const maxPts = criteria.length * 3;
  const pct = maxPts ? Math.round((pts / maxPts) * 100) : 0;
  const gaps = criteria.filter((c) => scores[c.id] === "not_started" || scores[c.id] === "early");
  return h("section", {},
    h("h2", {}, bm.title),
    explainer("benchmark"),
    h("p", { class: "hint" }, bm.explainer, " Source: ", h("a", { href: bm.url, target: "_blank", rel: "noopener" }, bm.source)),
    h("div", { class: "stage-progress", style: "margin-bottom:12px" },
      h("strong", {}, tr(`Benchmark maturity: ${pct}% (${rated.length}/${criteria.length} rated)`, `Madurez del referente: ${pct}% (${rated.length}/${criteria.length} evaluados)`)),
      progressBar(pts, maxPts, "Global methodology benchmark score"),
      gaps.length ? h("span", { class: "val-pill suggested" }, `${gaps.length} gap(s) scored 0-1`) : ""),
    h("table", {},
      h("tr", {}, [tr("Phase / Pillar", "Fase / Pilar"), tr("Global criterion & plain-English question", "Criterio global y pregunta clara"), tr("TEC functions", "Funciones TEC"), tr("Local / national status", "Estado actual")].map((x) => h("th", {}, x))),
      criteria.map((c) => {
        const curVal = scores[c.id] || "";
        const isGap = curVal === "not_started" || curVal === "early";
        return h("tr", { class: isGap ? "bench-row-gap" : "" },
          h("td", {}, h("strong", {}, c.id), h("div", { class: "hint" }, c.phase)),
          h("td", {}, h("strong", {}, c.name), h("div", { class: "hint" }, c.plain)),
          h("td", {}, (c.functions || []).join(", ")),
          h("td", {}, select([["", tr("- Choose level -", "- Elegir nivel -")], ...levels], curVal, (v) => {
            if (v) scores[c.id] = v; else delete scores[c.id];
            changed(true);
          }, { "aria-label": `Benchmark status for ${c.id} ${c.name}` })));
      })),
    h("p", { style: "margin-top:12px" },
      h("button", { type: "button", class: gaps.length ? "primary" : "quiet", disabled: !gaps.length, onclick: () => {
        let added = 0;
        for (const c of gaps) {
          const tag = `[Benchmark gap ${c.id}: ${c.name}]`;
          for (const f of (c.functions || [])) {
            if (!P.functions[f]) continue;
            const cur = P.functions[f].notes || "";
            if (!cur.includes(c.id)) {
              P.functions[f].notes = (cur ? cur + " " : "") + tag;
              added++;
            }
          }
        }
        toast(added ? tr(`Flagged ${gaps.length} benchmark gap(s) into Stage 1 function notes.`, `${gaps.length} brecha(s) registradas en las notas de Etapa 1.`) : tr("All 0-1 benchmark gaps are already flagged in notes.", "Las brechas 0-1 ya estan en las notas."));
        changed(true);
      } }, tr("Flag 0-1 benchmark gaps into Stage 1 notes", "Enviar brechas 0-1 a notas de Etapa 1"))));
}

function attachmentsSection() {
  const list = (P.attachments ||= []);
  const cats = FW.attachment_categories || ["NDC / Updated NDC", "TNA / TAP Report", "SUMP / Basin / Municipal Plan", "Stakeholder Roster / Focal Point Letter"];
  let pickedCat = cats[0];
  let linkedFns = [];
  const fileInput = h("input", { type: "file", accept: ".pdf,.docx,.doc,.txt,.md,.csv,.json", style: "display:none", onchange: async (e) => {
    const f = e.target.files[0];
    if (!f) return;
    let excerpt = "";
    const low = f.name.toLowerCase();
    if (low.endsWith(".txt") || low.endsWith(".md") || low.endsWith(".csv") || low.endsWith(".json")) {
      try { excerpt = (await f.text()).slice(0, 1500); } catch (err) {}
    }
    list.push({
      id: nextId("A", list),
      filename: f.name,
      category: pickedCat,
      mime: f.type || "application/octet-stream",
      size_bytes: f.size,
      linked_functions: [...linkedFns],
      summary: `${pickedCat} (${Math.max(1, Math.round(f.size / 1024))} KB)`,
      excerpt,
      uploaded_at: new Date().toISOString().slice(0, 10),
    });
    e.target.value = "";
    toast(tr(`Attached ${f.name} locally.`, `Adjuntado ${f.name} localmente.`));
    changed(true);
  } });
  return h("section", {},
    h("h2", {}, tr("Optional supporting national files (NDC, BTR, TNA, SUMP, basin plans)", "Archivos nacionales de respaldo opcionales (NDC, BTR, TNA, SUMP, planes)")),
    explainer("attachments"),
    h("div", { class: "gp-controls" },
      h("label", {}, tr("Category ", "Categoria "), select(cats, pickedCat, (v) => { pickedCat = v; })),
      h("span", { class: "hint" }, tr("Link functions: ", "Funciones: ")),
      FIDS().map((fid) => h("label", { style: "margin-right:6px" }, h("input", { type: "checkbox", onchange: (e) => {
        if (e.target.checked) linkedFns = [...new Set([...linkedFns, fid])];
        else linkedFns = linkedFns.filter((x) => x !== fid);
      } }), " " + fid)),
      h("label", { class: "btn primary", role: "button", tabindex: "0" }, tr("+ Attach local file", "+ Adjuntar archivo local"), fileInput)),
    list.length ? h("table", {},
      h("tr", {}, ["ID", tr("File & Category", "Archivo y categoria"), tr("Linked F1-F7", "Funciones"), tr("Key excerpt / notes", "Extracto clave"), ""].map((x) => h("th", {}, x))),
      list.map((a, i) => h("tr", {},
        h("td", {}, h("strong", {}, a.id || ("A" + (i + 1)))),
        h("td", {}, h("strong", {}, a.filename), h("div", { class: "hint" }, `${a.category} · ${Math.max(1, Math.round((a.size_bytes || 1024) / 1024))} KB · ${a.uploaded_at || ""}`)),
        h("td", {}, (a.linked_functions || []).join(", ") || "general"),
        h("td", {}, textarea(a.excerpt || a.summary || "", (v) => { a.excerpt = v; changed(); }, "Excerpt for " + a.filename)),
        h("td", {},
          h("button", { type: "button", class: "quiet", onclick: () => {
            const eid = nextId("E", P.evidence);
            const etype = a.category.includes("NDC") ? "NDC" : (a.category.includes("BTR") ? "BTR" : (a.category.includes("TNA") ? "TNA" : (a.category.includes("NAP") ? "NAP" : (a.category.includes("SUMP") ? "SUMP" : "other"))));
            P.evidence.push({ id: eid, type: etype, title: a.filename, excerpt: a.excerpt || a.summary || a.category, url: a.source_url || "", accessed: a.uploaded_at || new Date().toISOString().slice(0, 10) });
            for (const fid of (a.linked_functions || [])) {
              if (P.functions[fid]) P.functions[fid].evidence = [...new Set([...(P.functions[fid].evidence || []), eid])];
            }
            toast(`Promoted ${a.filename} to Evidence ${eid}.`);
            changed(true);
          } }, tr("+ Promote to Evidence", "+ Promover a Evidencia")), " ",
          h("button", { type: "button", class: "quiet", onclick: () => { list.splice(i, 1); changed(true); } }, tr("Remove", "Quitar"))))))
      : h("p", { class: "hint" }, tr("No optional files attached yet. Attached files stay inside your browser session / local JSON and automatically populate Annex 3 background documents and application packs.", "Sin archivos adjuntos aun. Se guardan localmente y se citan automaticamente en Anexo 3 y las solicitudes.")));
}

function stage0() {
  const s = FW.sectors[P.meta.sector];
  // Main tasks first (evidence, then scores); context and comparisons follow.
  return [hero(P.meta.country),
    h("section", {}, h("h2", {}, `${tr("Sector", "Sector")}: ${s.name}`), h("p", {}, h("strong", {}, `${P.meta.country}. ${tr("Why this sector: ", "Por que este sector: ")}`), s.why),
      h("label", {}, h("input", { type: "checkbox", checked: !!P.meta.illustrative, disabled: !!P.meta.example_data, onchange: (e) => { P.meta.illustrative = e.target.checked; changed(true); } }), " Example data (illustrative; not validated country data)")),
    goalProfileSection(),
    benchmarkSection(),
    waterSteepSection(),
    h("section", {}, h("h2", {}, tr("Evidence excerpts", "Extractos de evidencia")), h("p", { class: "hint" }, "Excerpts from the NDC, LT-LEDS, TNA and BTR. Cite evidence IDs in the function scores."),
      P.evidence.length ? h("table", {}, h("tr", {}, ["ID", "Type", "Title", "Excerpt, source URL and access date", ""].map((x) => h("th", {}, x))),
        P.evidence.map((e, i) => h("tr", {}, h("td", {}, h("strong", {}, e.id)), h("td", {}, select(FW.evidence_types, e.type, (v) => { e.type = v; changed(); }, {"aria-label": "Type of " + e.id})),
          h("td", {}, input(e.title, (v) => { e.title = v; changed(); }, {"aria-label": "Title of " + e.id})), h("td", {}, textarea(e.excerpt, (v) => { e.excerpt = v; changed(); }, "Excerpt of " + e.id), input(e.url, (v) => { e.url = v; changed(); }, {placeholder: "Public source URL"}), input(e.accessed, (v) => { e.accessed = v; changed(); }, {placeholder: "Access date YYYY-MM-DD"}), e.locator || ""),
          h("td", {}, h("button", { "aria-label": "Remove " + e.id, onclick: () => { P.evidence.splice(i, 1); changed(true); } }, "Remove")))))
        : empty("No evidence yet", "Start with one excerpt from the NDC or the TNA. Each excerpt gets an ID such as E1 that you can cite in the scores below."),
      h("button", { class: "primary", onclick: () => { P.evidence.push({ id: nextId("E", P.evidence), type: "NDC", title: "", excerpt: "" }); changed(true); } }, "+ Add evidence")),
    attachmentsSection(),
    h("section", {}, h("h2", {}, tr("Draft scores for functions F1 to F7 (TEC SPM 2023)", "Puntajes preliminares para funciones F1 a F7 (TEC SPM 2023)")),
      explainer("priority_rule"), explainer("barrier_scale"),
      h("p", { class: "hint" }, `Max ${FW.max_high} High. Barrier 0 = none ... 3 = severe.`),
      h("table", {}, h("tr", {}, ["Function", "Priority", "Barriers", "Evidence IDs", "Notes"].map((x) => h("th", {}, x))),
        FIDS().map((f) => { const v = P.functions[f]; const fnTitle = LANG === "es" && ES_FN_NAMES[f] ? ES_FN_NAMES[f] : FW.functions[f].name; const fnHelp = LANG === "es" ? ES_FN_EXPLAIN[f] : FW.field_explainers?.functions?.[f]; return h("tr", {}, h("td", {}, h("strong", {}, f), " ", fnTitle, fnHelp ? h("div", { class: "hint" }, fnHelp) : ""),
          h("td", {}, prioritySelect(v.priority, (g) => P.functions[g].priority, (x) => { v.priority = x; changed(true); }, false, "Priority of " + f)),
          h("td", {}, barrierEditor(f, v.barriers, (l) => (v.barriers = l))),
          h("td", {}, evidenceStatus(f), input(v.evidence.join(", "), (x) => { v.evidence = x.split(",").map((s) => s.trim()).filter(Boolean); changed(); }, { placeholder: "E1, E2", "aria-label": "Evidence IDs for " + f })),
          h("td", {}, textarea(v.notes, (x) => { v.notes = x; changed(); }, "Notes for " + f))); }))),
    radarSection(), contextSection(), blockingSection(), compareRadarSection(), publicEvidencePanel(),
  ];
}

function groupScorecardSection() {
  const gList = groups();
  let picked = FOCUS_GROUP && gList.includes(FOCUS_GROUP) ? FOCUS_GROUP : gList[0];
  const fileIn = h("input", { type: "file", accept: ".json,application/json", multiple: true, style: "display:none", onchange: async (e) => {
    const files = [...(e.target.files || [])];
    if (!files.length) return;
    let mergedGroups = [];
    try {
      for (const fl of files) {
        const obj = JSON.parse(await fl.text());
        const grp = obj.group;
        const scores = obj.scores || {};
        if (!grp || typeof scores !== "object") throw new Error(`${fl.name}: missing group or scores`);
        for (const fid of FIDS()) {
          if (scores[fid]) (P.functions[fid].group_scores ||= {})[grp] = scores[fid];
        }
        mergedGroups.push(grp);
      }
      if (mergedGroups.length) {
        (P.workshops.log ||= []).push({ at: new Date().toISOString().slice(0, 10), what: `Merged breakout group scorecard(s): ${mergedGroups.join(", ")}`, why: "Workshop 1 async/breakout group input" });
        toast(tr(`Merged ${mergedGroups.length} group scorecard(s) into Divergence table.`, `${mergedGroups.length} hoja(s) de grupo fusionadas en la tabla de divergencia.`));
        changed(true);
        loadDivergence();
      }
    } catch (err) {
      showErrors(new Error("Group scorecard import failed: " + err.message));
    } finally { e.target.value = ""; }
  } });
  return h("details", { class: "gp-drawer" },
    h("summary", {}, tr("Async & breakout group scorecards (export per group & merge into Divergence)", "Hojas por grupo de trabajo (exportar por grupo y fusionar en Divergencia)")),
    h("p", { class: "hint" }, tr("Run parallel breakout tables or pre-workshop async scoring: give each group a focused link or download their JSON scorecard, then merge all returned JSON files here without overwriting other groups.", "Para mesas paralelas o trabajo previo: comparta un enlace enfocado o descargue la hoja JSON del grupo y luego fusione aqui los archivos recibidos.")),
    h("div", { class: "gp-controls" },
      h("label", {}, tr("Group ", "Grupo "), select(gList.map((g) => [g, LANG === "es" && ES_GROUPS[g] ? ES_GROUPS[g] : g]), picked, (v) => { picked = v; })),
      h("button", { type: "button", onclick: () => {
        const u = new URL(location.href);
        u.searchParams.set("group", picked);
        u.hash = `#${PID}/1`;
        navigator.clipboard?.writeText(u.toString()).catch(() => {});
        toast(`Copied breakout link for ${picked}: ${u.pathname}?group=${picked}#${PID}/1`);
      } }, tr("Copy breakout link", "Copiar enlace de grupo")),
      h("button", { type: "button", onclick: () => {
        const payload = { project_id: PID, country: P.meta.country, sector: P.meta.sector, group: picked, exported_at: new Date().toISOString(), scores: Object.fromEntries(FIDS().map((fid) => [fid, P.functions[fid].group_scores?.[picked] || {}])) };
        const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
        const url = URL.createObjectURL(blob), a = h("a", { href: url, download: `${PID}-group-${picked}.json` });
        a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
        toast(`Downloaded ${PID}-group-${picked}.json`);
      } }, tr("Download group scorecard .json", "Descargar hoja de grupo .json")),
      h("label", { class: "btn primary", role: "button", tabindex: "0" }, tr("Merge returned group JSON(s)", "Fusionar JSON de grupos"), fileIn)));
}

function stage1() {
  const f = FIDS()[FOCUS_F], v = P.functions[f], qs = FW.functions[f].questions;
  const groupLabel = (g) => (LANG === "es" && ES_GROUPS[g] ? `${ES_GROUPS[g]} (${g})` : g);
  const allGroups = groups();
  const visibleGroups = FOCUS_GROUP && allGroups.includes(FOCUS_GROUP) ? [FOCUS_GROUP, ...allGroups.filter((x) => x !== FOCUS_GROUP)] : allGroups;
  const groupRow = (g) => {
    const gs = v.group_scores[g] || {};
    return h("tr", { class: FOCUS_GROUP === g ? "bench-row-gap" : "" }, h("th", {}, groupLabel(g), FOCUS_GROUP === g ? h("span", { class: "val-pill validated", style: "margin-left:6px" }, "Focus") : ""),
      h("td", {}, prioritySelect(gs.priority, (x) => P.functions[x].group_scores?.[g]?.priority, (x) => { (v.group_scores[g] ||= {}).priority = x || null; changed(true); }, true, "Priority from " + g)),
      h("td", {}, barrierEditor(f, gs.barriers, (l) => ((v.group_scores[g] ||= {}).barriers = l))));
  };
  const fnTitle = LANG === "es" && ES_FN_NAMES[f] ? `${FW.functions[f].name} (${ES_FN_NAMES[f]})` : FW.functions[f].name;
  const projector = h("section", { class: "projector" },
    h("div", { class: "fn-nav" }, h("button", { disabled: FOCUS_F === 0, onclick: () => { FOCUS_F--; render(); } }, "← Previous"),
      FIDS().map((g, i) => { const scored = (P.functions[g].barriers || []).length > 0; return h("button", { class: "fn" + (scored ? " scored" : ""), "aria-current": i === FOCUS_F ? "true" : null,
        "aria-label": `${g} ${FW.functions[g].name}${scored ? ", agreed barriers scored" : ""}`, onclick: () => { FOCUS_F = i; render(); } }, g); }),
      h("button", { disabled: FOCUS_F === 6, onclick: () => { FOCUS_F++; render(); } }, "Next →"),
      h("span", { class: "spacer" }), h("span", { class: "hint" }, `Function ${FOCUS_F + 1} of 7. Tip: the `, h("span", { class: "kbd" }, "←"), " ", h("span", { class: "kbd" }, "→"), " keys also move between functions.")),
    FOCUS_GROUP ? h("div", { class: "val-bar", style: "margin-bottom:10px" }, h("strong", {}, `Breakout group focus: ${groupLabel(FOCUS_GROUP)}`), h("button", { type: "button", onclick: () => { FOCUS_GROUP = ""; render(); } }, "Clear group focus")) : "",
    h("h2", {}, `${f} ${fnTitle}`),
    explainer(null, f),
    explainer("priority_rule"),
    explainer("barrier_scale"),
    h("p", { class: "hint" }, `Each stakeholder group scores separately. Max ${FW.max_high} High per group. Guiding questions (score 0 = met ... 3 = severe barrier when NOT met):`),
    h("ol", {}, qs.map((q) => h("li", {}, q))),
    v.evidence?.length ? h("p", { class: "hint" }, h("strong", {}, "Stage 0 evidence: "), v.evidence.join(", ")) : "",
    h("table", {}, h("tr", {}, h("th", {}, tr("Group", "Grupo")), h("th", {}, tr("Priority", "Prioridad")), h("th", {}, tr("Barriers", "Barreras"))), visibleGroups.map(groupRow)),
    h("form", { class: "inline-form", onsubmit: (e) => { e.preventDefault(); const k = e.target.g.value.trim().toLowerCase().replace(/[^a-z0-9_]+/g, "_").replace(/^[^a-z]+|_+$/g, ""); if (k) { v.group_scores[k] ||= {}; changed(true); } } },
      h("input", { name: "g", placeholder: "add group, e.g. finance", "aria-label": "New stakeholder group" }), h("button", {}, "+ Add group")),
    h("h3", {}, tr("What the room agrees", "Acuerdo de la sala")),
    h("div", {}, h("p", {}, h("strong", {}, tr("Agreed priority: ", "Prioridad acordada: ")), prioritySelect(v.priority, (x) => P.functions[x].priority, (x) => { v.priority = x; changed(true); }, false, "Agreed priority")),
      h("div", {}, h("p", {}, h("strong", {}, tr("Agreed barriers: ", "Barreras acordadas: "))), barrierEditor(f, v.barriers, (l) => (v.barriers = l))),
      h("p", {}, h("strong", {}, tr("Agreed notes: ", "Notas acordadas: ")), input(v.notes, (x) => { v.notes = x; changed(); }, { placeholder: "Workshop consensus notes" }))));
  const ml = P.multilevel, L = (name, fields, make) => h("div", { class: "level" }, h("h3", {}, cap(name)), h("p", { class: "hint" }, FW.levels.values[name]),
    ml[name].length ? "" : h("p", {}, "Nothing here yet. Add the first one below."),
    ml[name].map((e, i) => h("div", {}, h("div", { class: "field-row" }, fields.map(([k, kind]) => kind === "text" ? input(e[k], (x) => { e[k] = x; if (e.validation_status === "suggested") e.validation_status = "adapted"; changed(); }, { placeholder: k }) : select(kind, e[k], (x) => { e[k] = x; if (e.validation_status === "suggested") e.validation_status = "adapted"; changed(); }, { "aria-label": k })),
      h("button", { "aria-label": `Remove ${name} item ${i + 1}`, onclick: () => { ml[name].splice(i, 1); changed(true); } }, "Remove")), validationBar(e, () => { ml[name].splice(i, 1); changed(true); }, `${name}: ${e.trend || e.actor || e.initiative || "item"}`))),
    h("button", { onclick: () => { ml[name].push(make()); changed(true); } }, `+ Add ${name} item`),
    stage1GoodPracticeDrawer(name, (item) => {
      if (name === "landscape") ml.landscape.push({ trend: item.trend, direction: item.direction, horizon: item.horizon, source: item.source_url, badge: item.badge, validation_status: "suggested" });
      if (name === "regime") ml.regime.push({ actor: item.actor, role: item.role, stance: item.stance || "neutral", source: item.source_url, badge: item.badge, validation_status: "suggested" });
      if (name === "niche") ml.niche.push({ initiative: item.initiative, function: item.function || "F2", source: item.source_url, badge: item.badge, validation_status: "suggested" });
      toast("Inserted as suggested: validate or adapt with the room.");
      changed(true);
    }));
  const fsList = (P.foresight ||= []);
  const foresightSec = h("section", {}, h("h2", {}, "Foresight & anticipation"),
    h("p", { class: "hint" }, "External drivers, time horizons and implications for the sector."),
    fsList.length ? "" : empty("No drivers yet", "Think 5 to 15 years ahead. What outside trend could change the game for this sector? Add one driver to start."),
    fsList.map((e, i) => h("div", {}, h("div", { class: "field-row" },
      input(e.driver, (x) => { e.driver = x; if (e.validation_status === "suggested") e.validation_status = "adapted"; changed(); }, { placeholder: "driver / trend" }),
      input(e.horizon, (x) => { e.horizon = x; if (e.validation_status === "suggested") e.validation_status = "adapted"; changed(); }, { placeholder: "horizon (e.g. 2030)" }),
      input(e.implication, (x) => { e.implication = x; if (e.validation_status === "suggested") e.validation_status = "adapted"; changed(); }, { placeholder: "implication for portfolio" }),
      h("button", { "aria-label": "Remove driver " + (i + 1), onclick: () => { fsList.splice(i, 1); changed(true); } }, "Remove")), validationBar(e, () => { fsList.splice(i, 1); changed(true); }, `foresight: ${e.driver || "driver"}`))),
    h("button", { onclick: () => { fsList.push({ driver: "", horizon: "2030", implication: "" }); changed(true); } }, "+ Add foresight driver"),
    stage1GoodPracticeDrawer("foresight", (item) => {
      fsList.push({ driver: item.driver, horizon: item.horizon || "2026-2035", implication: item.implication, source: item.source_url, badge: item.badge, validation_status: "suggested" });
      toast("Inserted JRC/public foresight driver as suggested: validate in workshop.");
      changed(true);
    }));
  const phases = [["", "-"], ...Object.keys(FW.maturity.phases).map((p) => [p, p])];
  return [projector,
    stage1BarrierPromptDrawer(f),
    h("section", {}, h("h2", {}, tr("Where the groups disagree", "Donde difieren los grupos")), h("p", { class: "hint" }, "Divergence between stakeholder groups, per function. Disagreement is useful: it shows what to talk about."), h("div", { id: "divergence" }, "Loading..."), groupScorecardSection()),
    h("section", {}, h("h2", {}, tr("Multilevel perspective", "Perspectiva multinivel")), explainer("mlp_levels"), h("div", { class: "cols" },
      L("landscape", [["trend", "text"], ["direction", "text"], ["horizon", "text"]], () => ({ trend: "", direction: "", horizon: "" })),
      L("regime", [["actor", "text"], ["role", "text"], ["stance", FW.stances]], () => ({ actor: "", role: "", stance: "neutral" })),
      L("niche", [["initiative", "text"], ["function", FIDS()]], () => ({ initiative: "", function: "F4" })))),
    foresightSec,
    h("section", {}, h("h2", {}, tr("Maturity phase ", "Fase de madurez "), FW.maturity.provisional ? h("span", { class: "prov" }, "(provisional vocabulary)") : ""),
      explainer("maturity"),
      h("ul", {}, Object.entries(FW.maturity.phases).map(([k, t]) => h("li", {}, h("strong", {}, k), ": ", t))),
      h("p", {}, h("label", {}, "System: ", select(phases, P.maturity.system || "", (x) => { P.maturity.system = x || null; changed(); }))),
      h("p", { class: "maturity-grid" }, FIDS().map((g) => h("label", {}, ` ${g} `, select(phases, P.maturity.functions[g] || "", (x) => { if (x) P.maturity.functions[g] = x; else delete P.maturity.functions[g]; changed(); }))))),
    progressionQASection(1),
    aiSection("catalyst_i"),
    freezeSection("ws1"),
  ];
}
async function loadDivergence() {
  const box = $("#divergence");
  if (!box) return;
  const rows = await api("POST", `/api/projects/${PID}/divergence`, P).catch(() => api("GET", `/api/projects/${PID}/divergence`));
  const chips = (obj, show) => Object.keys(obj).length ? h("div", { class: "div-groups" }, Object.entries(obj).map(([g, x]) => h("span", { class: "gchip" }, g + ":", show(x)))) : h("span", { class: "hint" }, "No scores yet");
  if (!rows.some((r) => Object.keys(r.priorities).length || Object.keys(r.barrier_means).length))
    return box.replaceChildren(empty("No group scores yet", "Score at least two stakeholder groups above. This view then shows, function by function, where they agree and where they do not."));
  box.replaceChildren(h("table", {}, h("tr", {}, ["Function", "Priority by group", "Mean barrier by group (0 to 3)", "Spread"].map((x) => h("th", {}, x))),
    rows.map((r) => h("tr", { class: r.flag ? "flag" : "" }, h("td", {}, h("strong", {}, r.function), " ", r.name, r.flag ? h("span", { class: "discuss" }, "⚠ Discuss") : ""),
      h("td", {}, chips(r.priorities, (p) => h("b", { class: p }, p))),
      h("td", {}, chips(r.barrier_means, (b) => [h("span", { class: "meter", "aria-hidden": "true" }, h("span", { style: `width:${Math.round(b / 3 * 100)}%` })), h("b", {}, String(b))])),
      h("td", {}, h("strong", {}, String(r.spread)))))),
    h("p", { class: "hint" }, "⚠ = groups disagree on priority, or mean barrier spread ≥ 1.5. Discuss why before agreeing."));
}
function freezeSection(ws) {
  const done = frozen(ws), n = ws === "ws1" ? 1 : 2, blocked = ws === "ws2" && !frozen("ws1");
  return h("section", {}, h("h2", {}, `Freeze the Workshop ${n} snapshot`),
    h("p", { class: "hint" }, `Freezing keeps a copy of today's ${ws.toUpperCase()} result so later changes can be compared with it. You can keep editing afterwards.`),
    done ? h("p", { class: "info" }, `✓ Frozen at ${P.workshops[ws].frozen_at}. ${P.workshops[ws].note || ""}`)
      : h("form", { class: "inline-form", onsubmit: async (e) => { e.preventDefault(); P = await action("POST", `/api/projects/${PID}/snapshot/${ws}`, { note: e.target.note.value }); toast(`Workshop ${n} snapshot frozen. Well done, everyone!`, true); render(); } },
        h("input", { name: "note", placeholder: "note (optional)", "aria-label": "Snapshot note (optional)" }), h("button", { class: "primary", disabled: blocked }, `Freeze ${ws.toUpperCase()}`),
        blocked ? h("span", { class: "hint" }, "Freeze Workshop 1 first.") : ""));
}

function gridEditor() {
  const rows = FW.grid.rows, items = P.portfolio;
  const chip = (it) => h("button", { type: "button", class: `chip ${it.status} ${it.validation_status === "suggested" ? "suggested" : ""} ${SEL_ITEM === it.id ? "sel" : ""}`, "aria-pressed": String(SEL_ITEM === it.id), title: `${it.element}; ${it.functions.join(", ")}`,
    onclick: () => { SEL_ITEM = it.id; render(); requestAnimationFrame(() => $(".item-form")?.scrollIntoView({ block: "nearest" })); } }, `${it.id} ${it.name || ""}${it.validation_status === "suggested" ? " [Suggested]" : ""}: Source: ${it.source || "missing; provisional"}`);
  const add = (cell) => { const id = nextId("P", items); items.push({ id, name: "", element: FW.portfolio[0], cell, functions: [], level: "niche", owner: "", status: "proposed", source: "", shocks: [] }); SEL_ITEM = id; changed(true); };
  const sel = items.find((x) => x.id === SEL_ITEM);
  if (sel) { sel.functions ||= []; sel.shocks ||= []; }  // imported items may omit optional lists
  const checks = (all, list, label = (x) => x) => all.map((x) => h("label", {}, h("input", { type: "checkbox", checked: list.includes(x), onchange: (e) => { const i = list.indexOf(x); if (e.target.checked && i < 0) list.push(x); if (!e.target.checked && i >= 0) list.splice(i, 1); changed(true); } }), ` ${label(x)} `));
  const form = sel && h("div", { class: "item-form" }, h("h3", {}, `Edit ${sel.id}`, sel.validation_status ? h("span", { class: "val-pill " + sel.validation_status, style: "margin-left:8px" }, sel.validation_status) : ""),
    validationBar(sel, () => { P.portfolio = items.filter((x) => x !== sel); SEL_ITEM = null; changed(true); }, `portfolio ${sel.id}: ${sel.name || sel.element}`),
    h("p", {}, h("label", {}, "Name ", input(sel.name, (x) => { sel.name = x; if (sel.validation_status === "suggested") sel.validation_status = "adapted"; changed(); }))),
    h("p", {}, h("label", {}, "Element ", select(FW.portfolio, sel.element, (x) => { sel.element = x; changed(true); })), h("label", {}, " Cell ", select(rows.flat(), sel.cell, (x) => { sel.cell = x; changed(true); })),
      h("label", {}, " Level ", select(Object.keys(FW.levels.values), sel.level, (x) => { sel.level = x; changed(true); })), h("label", {}, " Status ", select(FW.item_statuses, sel.status, (x) => { sel.status = x; changed(true); }))),
    h("p", {}, h("strong", {}, "Functions: "), checks(FIDS(), sel.functions)), sel.functions.map(f=>h("details", {}, h("summary", {}, f+" evidence for lever"), evidenceStatus(f))),
    h("p", {}, h("strong", {}, "Portfolio dimensions / SUMP tag: "), checks(FW.portfolio_tags, (sel.tags ||= []))),
    (FW.barrier_categories || []).length ? h("p", {}, h("label", {}, "TNA BAEF barrier category ", select([["", "- Optional BAEF category -"], ...FW.barrier_categories], sel.barrier_category || "", (x) => { sel.barrier_category = x || ""; changed(); }))) : "",
    h("p", {}, h("label", {}, "Owner ", input(sel.owner, (x) => { sel.owner = x; changed(); })), h("label", {}, " Source ", input(sel.source, (x) => { sel.source = x; changed(); }))),
    h("p", {}, h("strong", {}, "Exposed to shocks (in addition to the scenario rules): "), checks(Object.keys(FW.scenarios), sel.shocks, (k) => FW.scenarios[k].name)),
    h("button", { class: "danger", onclick: () => { P.portfolio = items.filter((x) => x !== sel); if (P.ctcn_decisions) P.ctcn_decisions.portfolio_ids = (P.ctcn_decisions.portfolio_ids || []).filter(x=>x!==sel.id); P.pathways.forEach((p) => p.phases.forEach((ph) => (ph.items = ph.items.filter((x) => x !== sel.id)))); SEL_ITEM = null; changed(true); } }, `Delete ${sel.id}`));
  const counts = (el, r) => items.filter((x) => x.element === el && rows[r].includes(x.cell)).length;
  return h("section", {}, h("h2", {}, tr("Portfolio grid ", "Matriz de cartera "), FW.grid.provisional ? h("span", { class: "prov" }, "(rows unlabelled, as in the JRC deck)") : ""),
    explainer("portfolio_grid"),
    h("p", { class: "hint" }, "Dashed = proposed, amber dashed = pre-filled suggestion awaiting validation, solid = existing. Add national items first, or expand Good Practices below."),
    items.length ? "" : empty("The grid is empty", "Pick the cell that fits your first action and press + Add item. Existing and proposed actions both belong here."),
    h("div", { class: "grid" }, rows.flat().map((c) => h("div", { class: "cell" }, h("h3", {}, c), items.filter((x) => x.cell === c).map(chip), h("button", { type: "button", class: "add", "aria-label": "Add item to " + c, onclick: () => add(c) }, "+ Add item")))),
    stage2GoodPracticeDrawer((gp) => {
      const id = nextId("P", items);
      items.push({ id, name: gp.name, element: gp.element || FW.portfolio[0], cell: gp.cell || rows[0][0], functions: [...(gp.functions || [])], level: gp.level || "regime", owner: gp.owner || "", status: gp.status || "proposed", source: gp.source_url || gp.source_label || "", shocks: [...(gp.shocks || [])], scope: gp.scope, badge: gp.badge, validation_status: "suggested" });
      SEL_ITEM = id;
      toast(`${id} inserted as suggested (${gp.selection_score}/10). Validate or adapt below.`);
      changed(true);
    }),
    form || "",
    h("h3", {}, "Heatmap: 9 elements × 3 grid rows"),
    h("table", { class: "heat" }, h("tr", {}, h("th", {}, ""), rows.map((r, i) => h("th", {}, `Row ${i + 1}`, h("br", {}), h("span", { class: "hint" }, r.join(" / "))))),
      FW.portfolio.map((el) => h("tr", {}, h("th", {}, el), [0, 1, 2].map((r) => { const n = counts(el, r); return h("td", { class: n ? "heat-filled" : "" }, n || ""); })))));
}
function stressSection() {
  const res = P.stress_results || [];
  return h("section", {}, h("h2", {}, "Stress test"), h("p", { class: "hint" }, "Layer A, deterministic: the same checks every time, no AI. Coverage, single-instrument trap, maturity fit, balance and 6 shock scenarios."),
    h("p", {}, h("button", { class: "primary", onclick: async () => { P.stress_results = await action("POST", `/api/projects/${PID}/stress`); toast(`Stress test done: ${P.stress_results.length} results to look at.`); render(); } }, res.length ? "Run stress test again" : "Run stress test")),
    res.length ? h("table", {}, h("tr", {}, ["Check", "Severity", "Items", "Explanation"].map((x) => h("th", {}, x))),
      res.map((r) => h("tr", {}, h("td", {}, h("strong", {}, r.check)), h("td", {}, h("span", { class: "sev " + r.severity }, r.severity)), h("td", {}, r.items.join(", ")), h("td", {}, r.explanation))))
      : empty("Not run yet.", "Press Run stress test to see how the portfolio copes with gaps and shocks. It takes about a second and you can run it as often as you like."));
}
function aiSection(kind) {
  if (!FW.ai_enabled) return "";  // AI buttons are hidden when NSI_AI_URL is unset
  const titles = { catalyst_i: "Assessment -> Catalyst Plan (I)", catalyst_ii: "Stress-test -> Catalyst Plan (II)", progression_qa: "Layer B AI Semantic Progression QA (Stage 1 -> 2 -> 3)" };
  const ask = (kind, label) => h("button", { onclick: async () => { await action("POST", `/api/projects/${PID}/ai`, { kind }); reload(); } }, label);
  return h("section", {}, h("h2", {}, titles[kind] || kind),
    h("p", { class: "hint" }, "Drafts use only this project, the stress/QA results and the evidence pack. Uncited drafts are rejected automatically; a person must accept the rest."),
    h("p", {}, FW.workshop_input, " ", ask(kind, "Draft optional AI contribution: human acceptance required")),
    P.ai_drafts.filter((d) => d.kind === kind).slice().reverse().map((d) => h("div", {}, h("h3", {}, `${d.id} `, h("span", { class: "badge" }, d.kind || "challenge"), " ", h("span", { class: "badge" }, d.status)), h("pre", {}, d.text),
      d.uncited?.length ? h("p", { class: "high" }, `Uncited lines: ${d.uncited.length}`) : "",
      d.status === "pending" ? [h("button", { onclick: async () => { await action("POST", `/api/projects/${PID}/ai/${d.id}/accept`, { by: prompt("Your name") || "" }); reload(); } }, "Accept"), " ",
        h("button", { onclick: async () => { await action("POST", `/api/projects/${PID}/ai/${d.id}/reject`, {}); reload(); } }, "Reject")] : "")));
}
function stage2() { return [gridEditor(), stressSection(), progressionQASection(2), blockingSection(), aiSection("catalyst_ii")]; }

function pathwayBoard() {
  const ids = P.portfolio.map((x) => x.id);
  return h("section", {}, h("h2", {}, tr("Pathway board", "Tablero de rutas")), explainer("pathways"), h("p", { class: "hint" }, "Build 1-2 transition pathways, phase by phase, from portfolio items."),
    P.pathways.length > 2 ? h("p", { class: "medium" }, "More than 2 pathways: consider focusing.") : "",
    P.pathways.length ? "" : empty("No pathways yet", "A pathway lines up portfolio items in the order they should happen. Add one manually, or expand Good-Practice Phase Templates below."),
    P.pathways.map((p, pi) => h("div", { class: "pathway" }, h("div", { class: "field-row" }, h("strong", {}, p.id), input(p.name, (x) => { p.name = x; if (p.validation_status === "suggested") p.validation_status = "adapted"; changed(); }, { placeholder: "pathway name" }),
      h("button", { class: "danger", "aria-label": "Delete pathway " + p.id, onclick: () => { P.pathways.splice(pi, 1); changed(true); } }, "Delete pathway")),
      validationBar(p, () => { P.pathways.splice(pi, 1); changed(true); }, `pathway ${p.id}: ${p.name || "pathway"}`),
      h("div", { class: "board" }, p.phases.map((ph, i) => [i ? h("span", { class: "arrow-sep", "aria-hidden": "true" }, "→") : "", h("div", { class: "phase" },
        input(ph.name, (x) => { ph.name = x; changed(); }, { placeholder: "phase name", "aria-label": `Name of phase ${i + 1}` }),
        h("div", {}, ph.items.map((it, k) => h("button", { type: "button", class: "chip", title: "remove", "aria-label": `Remove ${it} from phase ${i + 1}`, onclick: () => { ph.items.splice(k, 1); changed(true); } }, `${it} ×`))),
        select([["", "+ add item"], ...ids.filter((x) => !ph.items.includes(x)).map((x) => [x, x])], "", (x) => { if (x) { ph.items.push(x); changed(true); } }, { "aria-label": `Add item to phase ${i + 1}` }),
        h("button", { class: "quiet", "aria-label": `Delete phase ${i + 1}`, onclick: () => { p.phases.splice(i, 1); changed(true); } }, "× Delete phase"))]),
        h("button", { onclick: () => { p.phases.push({ name: "", items: [] }); changed(true); } }, "+ Add phase")))),
    h("p", {}, h("button", { class: P.pathways.length ? "" : "primary", onclick: () => { P.pathways.push({ id: nextId("PW", P.pathways), name: "", phases: [{ name: "", items: [] }] }); changed(true); } }, "+ Add pathway")),
    stage3GoodPracticeDrawer((tpl) => {
      const id = nextId("PW", P.pathways);
      const phases = (tpl.phases || []).map((ph) => {
        const want = new Set(ph.focus_functions || []);
        const matched = P.portfolio.filter((it) => (it.functions || []).some((f) => want.has(f))).map((it) => it.id);
        return { name: ph.name, items: matched };
      });
      P.pathways.push({ id, name: tpl.name, phases, source: tpl.source_url, badge: tpl.badge, validation_status: "suggested" });
      toast(`${id} phase template inserted as suggested (${tpl.selection_score}/10). Validate or adjust phases.`);
      changed(true);
    }));
}
function learningLog() {
  const log = P.workshops.log;
  return h("section", {}, h("h2", {}, "Learning log"), h("p", { class: "hint" }, "What changed since Workshop 1, and why."),
    log.length ? h("ul", { class: "log" }, log.map((e) => h("li", {}, h("em", {}, e.at), " ", h("strong", {}, e.what), ": ", e.why)))
      : empty("Nothing logged yet", "One line is enough. For example: what you dropped from the portfolio, and the reason the room gave."),
    h("form", { class: "inline-form", onsubmit: (e) => { e.preventDefault(); const f = e.target; log.push({ at: new Date().toISOString().slice(0, 10), what: f.what.value, why: f.why.value }); changed(true); } },
      h("input", { name: "what", placeholder: "what changed", "aria-label": "What changed", required: true }), h("input", { name: "why", placeholder: "why", "aria-label": "Why it changed" }), h("button", {}, "+ Add to log")));
}
function diffSection() {
  if (!(frozen("ws1") && frozen("ws2"))) return "";
  const box = h("div", {}, "Loading...");
  api("GET", `/api/projects/${PID}/diff`).then((df) => {
    const li = [...df.functions.map((c) => `${c.function} ${c.field}: ${JSON.stringify(c.from)} → ${JSON.stringify(c.to)}`),
      ...df.maturity.map((c) => `maturity ${c.scope}: ${c.from} → ${c.to}`),
      ...["portfolio", "pathways"].flatMap((k) => ["added", "removed", "changed"].filter((c) => df[k][c].length).map((c) => `${k} ${c}: ${df[k][c].join(", ")}`)),
      ...(df.multilevel || []).map((m) => `multilevel ${m.level}: ${m.from_count} → ${m.to_count} entries`),
      ...(df.foresight ? ["foresight updated between WS1 and WS2"] : [])];
    box.replaceChildren(h("ul", { class: "log" }, li.length ? li.map((x) => h("li", {}, x)) : h("li", {}, "No changes")));
  });
  return h("section", {}, h("h2", {}, "Impact and learning: WS1 → WS2"), box);
}
function stage3() { return [progressionQASection(3), gridEditor(), stressSection(), pathwayBoard(), learningLog(), aiSection("progression_qa"), freezeSection("ws2"), diffSection()]; }

function stage4() {
  const box = h("ul", {}, h("li", {}, "Checking..."));
  flush().then(() => api("GET", `/api/projects/${PID}/validate`)).then((r) => box.replaceChildren(...(r.errors.length ? r.errors.map((x) => h("li", { class: "high" }, x)) : [h("li", { class: "info" }, "✓ No validation errors.")])));
  const ex = (k, label) => h("li", {}, h("a", { href: `/api/projects/${PID}/export/${k}`, target: "_blank" }, label));
  return [h("section", {}, h("h2", {}, "Validation checklist"), box,
      h("p", {}, `WS1: ${frozen("ws1") ? "frozen" : "not frozen"} · WS2: ${frozen("ws2") ? "frozen" : "not frozen"} · Status: ${P.meta.status}`)),
    ctcnReadinessSection(),
    h("section", {}, h("h2", {}, "Internal diagnostic review (not an NDE signature)"),
      P.meta.status === "reviewed" ? h("p", {}, `Internal review recorded: ${P.meta.reviewed_by}. Internal review only (not NDE sign-off); the CTCN form remains unsigned.`)
        : h("form", { class: "inline-form", onsubmit: async (e) => { e.preventDefault(); P = await action("POST", `/api/projects/${PID}/internal_review`, { by: e.target.by.value }); toast("Internal review recorded. The NDE signature is still to come.", true); render(); } },
          h("input", { name: "by", placeholder: "Example data: reviewer placeholder", "aria-label": "Reviewer name", required: true }), h("button", { class: "primary", disabled: !frozen("ws2") }, "Record internal review"),
          frozen("ws2") ? "" : h("span", { class: "hint" }, "Freeze Workshop 2 first, then record the review."))),
    h("section", {}, h("h2", {}, "Downloads"), h("p", { class: "hint" }, "Every file opens in a new tab. Use the browser print function for a PDF."),
      h("ul", { class: "export-grid" }, ex("ctcn.docx", "CTCN Annex 3 editable Word (.docx)"), ex("ctcn.md", "CTCN Annex 3 draft form (Markdown, editable)"), ex("app-ctcn_response.docx", "CTCN Response Plan Pack (.docx)"), ex("app-ctcn_response.md", "CTCN Response Plan Scoping Pack (Markdown)"), ex("app-eu_global_gateway.md", "EU Global Gateway Brief (Markdown)"), ex("report.html", "Country report (HTML, print to PDF)"),
      ex("report.md", "Country report (Markdown)"), ex("map.svg", "NSI country map (SVG)"), ex("json", "Project JSON"), ex("csv", "Portfolio CSV"), ex("functions.csv", "Functions CSV")),
      h("p", { style: "margin-top:10px" }, h("button", { type: "button", class: "primary", onclick: () => go(6) }, "Open Multi-Window Application Fit Matcher & Packs ->")))];
}

function mapTab() {
  const box = h("div", { class: "map" }, "Drawing the map...");
  flush().then(() => api("GET", `/api/projects/${PID}/export/map.svg`)).then((svg) => {
    // Server-generated SVG with all project text XML-escaped.
    box.replaceChildren(new DOMParser().parseFromString(svg, "image/svg+xml").documentElement);
  });
  return [h("section", {}, h("h2", {}, "NSI country map"), box,
    h("p", {}, h("a", { class: "btn", href: `/api/projects/${PID}/export/report.html`, target: "_blank" }, "Open printable country report")), h("h3", {}, "Catalyst outputs: inputs to JRC workshops"),
    h("p", { class: "field-row" }, exportButton("catalyst-i.md", "Catalyst Plan (I): Assessment Markdown"), " ", exportButton("catalyst-i.json", "Catalyst I JSON")),
    h("p", { class: "field-row" }, exportButton("catalyst-ii.md", "Catalyst Plan (II): Stress-test Markdown"), " ", exportButton("catalyst-ii.json", "Catalyst II JSON"))), followOnSection(), contextPanel(), radarSection(), flowSection(), blockingSection() ];
}

// CTCN values remain editable overrides; generated fields follow the diagnostic until edited.
function ctcnTab() {
  const box = h("section", {}, h("h2", {}, "2. Annex 3 draft fields: CTCN Request Submission Form"), h("p", {class: "banner-draft"}, "Draft only; NDE must review and sign; not an official submission."));
  const projectId = PID;
  api("POST", `/api/projects/${projectId}/ctcn`, P).catch(() => api("GET", `/api/projects/${projectId}/ctcn`)).then((form) => {
    if (PID !== projectId || TAB !== 6) return;
    box.append(h("p", {}, FW.workshop_input), h("p", {}, "NDE-signed Request Submission Form per CTCN Operating Manual for NDEs (2026), Annex 3. Contact fields are Example data placeholders; the signature block is intentionally empty."),
      h("p", {}, h("a", {href: form.manual_url, target: "_blank", rel: "noopener"}, "2026 manual (accessed " + form.citation_date + ")")),
      h("p", {class: "field-row"},
        h("button", { type: "button", class: "primary", onclick: () => {
          const auditBy = Object.fromEntries((form.audit || []).map((a) => [a.field, a.origin || "diagnostic"]));
          const rows = Object.entries(form.labels).map(([k, lbl]) => [lbl, form.fields[k] || "", auditBy[k] || "diagnostic"]);
          downloadDocx(`${PID}-ctcn-annex3.docx`, `CTCN Technical Assistance Request (Annex 3): ${P.meta.country} (${FW.sectors[P.meta.sector]?.name || P.meta.sector})`,
            form.banner, `Operating Manual for NDEs (2026): ${form.manual_url} (accessed ${form.citation_date}). ${FW.workshop_input}`,
            docxPara("Annex 3 Editable Fields (Pre-Filled from NSI Diagnostic)", { style: "Heading1" }) + docxTable(["Annex 3 Field", "Editable Draft Value", "Origin"], rows));
        } }, "↓ Download Word (.docx)"), " ",
        exportButton("ctcn.md", "Download Markdown"), " ", exportButton("ctcn-audit.json", "Download JSON audit")));
    for (const [key, label] of Object.entries(form.labels)) {
      const locked = key.startsWith("nde.") || key.startsWith("applicant.") || key.startsWith("nde_signature.");
      const editor = textarea(form.fields[key], (value) => { (P.ctcn ||= {})[key] = value; changed(); });
      editor.readOnly = locked;
      const row = form.audit.find((a) => a.field === key);
      box.append(h("div", {class:"ctcn-field card"+(row.decision_active ? " decision-active" : "")}, h("label", {}, label, locked ? " (read only here)" : "", editor), h("p", {class: "hint"}, `${row.origin}; sources: ${row.sources.join(", ") || "none: review required"}; decision sources: ${(row.decision_sources || []).join(", ") || "none"}`),
        locked ? "" : h("button", {class: "quiet", onclick: async () => { delete (P.ctcn ||= {})[key]; changed(); await flush(); render(); }}, "Reset to diagnostic")));
    }
    box.append(h("details", {}, h("summary", {}, "Field-by-field audit (refresh after edits)"), h("pre", {}, JSON.stringify(form.audit, null, 2))));
  }).catch(showErrors);
  return [ctcnReadinessSection(), decisionSection(), applicationsSection(), publicEvidencePanel(true), box];
}
// Pure-JS zero-dependency OOXML (.docx) generator so Word drafts download live in any browser (localhost + Worker).
const CRC32_TBL = (() => {
  const t = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
    t[i] = c >>> 0;
  }
  return t;
})();
function crc32(bytes) {
  let c = 0xFFFFFFFF;
  for (let i = 0; i < bytes.length; i++) c = CRC32_TBL[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}
function zipStore(files) {
  const enc = new TextEncoder(), locals = [], centrals = [];
  let offset = 0;
  for (const [name, text] of files) {
    const nb = enc.encode(name), db = enc.encode(text), crc = crc32(db);
    const lh = new Uint8Array(30 + nb.length), lv = new DataView(lh.buffer);
    lv.setUint32(0, 0x04034b50, true); lv.setUint16(4, 20, true); lv.setUint32(14, crc, true);
    lv.setUint32(18, db.length, true); lv.setUint32(22, db.length, true); lv.setUint16(26, nb.length, true);
    lh.set(nb, 30);
    locals.push(lh, db);
    const ch = new Uint8Array(46 + nb.length), cv = new DataView(ch.buffer);
    cv.setUint32(0, 0x02014b50, true); cv.setUint16(4, 20, true); cv.setUint16(6, 20, true);
    cv.setUint32(16, crc, true); cv.setUint32(20, db.length, true); cv.setUint32(24, db.length, true);
    cv.setUint16(28, nb.length, true); cv.setUint32(42, offset, true);
    ch.set(nb, 46);
    centrals.push(ch);
    offset += lh.length + db.length;
  }
  const cSize = centrals.reduce((s, a) => s + a.length, 0);
  const eocd = new Uint8Array(22), ev = new DataView(eocd.buffer);
  ev.setUint32(0, 0x06054b50, true); ev.setUint16(8, files.length, true); ev.setUint16(10, files.length, true);
  ev.setUint32(12, cSize, true); ev.setUint32(16, offset, true);
  return new Blob([...locals, ...centrals, eocd], { type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document" });
}
function xmlEsc(s) {
  return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
function docxPara(text, opts = {}) {
  const ppr = [opts.style ? `<w:pStyle w:val="${opts.style}"/>` : "", opts.shade ? `<w:shd w:val="clear" w:color="auto" w:fill="${opts.shade}"/><w:pBdr><w:left w:val="single" w:sz="18" w:space="8" w:color="003E51"/></w:pBdr>` : "", `<w:spacing w:after="${opts.after ?? 80}"/>`].join("");
  const rpr = (opts.bold || opts.color) ? `<w:rPr>${opts.bold ? "<w:b/>" : ""}${opts.color ? `<w:color w:val="${opts.color}"/>` : ""}</w:rPr>` : "";
  const runs = String(text ?? "").split("\n").map((ln, i) => (i ? "<w:br/>" : "") + `<w:t xml:space="preserve">${xmlEsc(ln)}</w:t>`).join("");
  return `<w:p><w:pPr>${ppr}</w:pPr><w:r>${rpr}${runs}</w:r></w:p>`;
}
function docxTable(headers, rows) {
  const cw = Math.floor(9360 / Math.max(1, headers.length));
  const cell = (v, hdr) => {
    const runs = String(v ?? "").split("\n").map((ln, i) => (i ? "<w:br/>" : "") + `<w:t xml:space="preserve">${xmlEsc(ln)}</w:t>`).join("");
    return `<w:tc><w:tcPr><w:tcW w:w="${cw}" w:type="dxa"/>${hdr ? '<w:shd w:val="clear" w:color="auto" w:fill="003E51"/>' : ""}<w:tcMar><w:top w:w="70" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tcMar></w:tcPr><w:p><w:pPr><w:spacing w:after="40"/></w:pPr><w:r>${hdr ? '<w:rPr><w:b/><w:color w:val="FFFFFF"/><w:sz w:val="19"/></w:rPr>' : '<w:rPr><w:sz w:val="19"/></w:rPr>'}${runs}</w:r></w:p></w:tc>`;
  };
  return `<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:tblBorders><w:top w:val="single" w:sz="4" w:color="B7C7CE"/><w:bottom w:val="single" w:sz="4" w:color="B7C7CE"/><w:left w:val="single" w:sz="4" w:color="B7C7CE"/><w:right w:val="single" w:sz="4" w:color="B7C7CE"/><w:insideH w:val="single" w:sz="4" w:color="D5E0E4"/><w:insideV w:val="single" w:sz="4" w:color="D5E0E4"/></w:tblBorders></w:tblPr><w:tblGrid>${headers.map(() => `<w:gridCol w:w="${cw}"/>`).join("")}</w:tblGrid><w:tr>${headers.map((x) => cell(x, true)).join("")}</w:tr>${rows.map((r) => `<w:tr>${r.map((x) => cell(x, false)).join("")}</w:tr>`).join("")}</w:tbl>`;
}
function downloadDocx(filename, title, banner, metaLine, bodyXml) {
  const contentTypes = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>';
  const rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>';
  const docRels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>';
  const styles = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="21"/><w:color w:val="17313C"/></w:rPr></w:rPrDefault></w:docDefaults><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:pPr><w:spacing w:after="120"/></w:pPr><w:rPr><w:b/><w:sz w:val="34"/><w:color w:val="003E51"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:pPr><w:spacing w:before="200" w:after="80"/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="4" w:color="003E51"/></w:pBdr></w:pPr><w:rPr><w:b/><w:sz w:val="26"/><w:color w:val="003E51"/></w:rPr></w:style></w:styles>';
  const doc = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' +
    docxPara(title, { style: "Title" }) + docxPara(banner, { bold: true, color: "003E51", shade: "F3F6F7" }) + docxPara(metaLine, { color: "4A4F5A" }) + bodyXml +
    '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080"/></w:sectPr></w:body></w:document>';
  const blob = zipStore([["[Content_Types].xml", contentTypes], ["_rels/.rels", rels], ["word/_rels/document.xml.rels", docRels], ["word/styles.xml", styles], ["word/document.xml", doc]]);
  const url = URL.createObjectURL(blob), a = h("a", { href: url, download: filename });
  a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  toast(`Downloaded ${filename}`);
}

function exportButton(kind, label) {
  return h("button", {onclick: async () => {
    try {
      await flush();
      const data = await api("GET", `/api/projects/${PID}/export/${kind}`);
      const blob = new Blob([typeof data === "string" ? data : JSON.stringify(data, null, 2)], {type: kind.endsWith("json") ? "application/json" : "text/markdown"});
      const url = URL.createObjectURL(blob), a = h("a", {href: url, download: `${PID}-${kind}`});
      a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
      toast(`Downloaded ${PID}-${kind}`);
    } catch (e) { showErrors(e); }
  }}, "↓ " + label);
}

// ---- boot ----
// The address keeps the place (#case/stage), so browser Back and reload return to where you were.
const fromHash = () => { if (location.hash === "#e-mobility") return { pid: null, tab: EMOB }; const [pid, tab] = location.hash.slice(1).split("/"); return { pid: pid || null, tab: pid && /^[0-6]$/.test(tab) ? +tab : -1 }; };
async function loadProjects(select_id) {
  const list = (await api("GET", "/api/projects")).filter(p => !p.legacy);
  PROJECTS = list;
  $("#project").replaceChildren(...list.map((p) => opt(p.id, `${p.parent_project_id ? "↳ " : ""}${p.country}${p.geo_name ? " / " + p.geo_name : ""} [${p.geo_level}], ${FW.sectors[p.sector]?.name || p.sector}${p.illustrative ? " (Example data)" : ""}`, select_id)));
  PID = list.some(p => p.id === select_id) ? select_id : list[0]?.id;
  if (PID) { $("#project").value = PID; await reload(); } else { P = null; if (TAB !== EMOB) TAB = -1; render(); }
}
async function boot() {
  try {
    const qp = new URLSearchParams(location.search);
    NEUTRAL_HEADER = qp.get("logos") === "text" || localStorage.getItem("nsi-neutral-header") === "1";
    const ql = qp.get("lang") || localStorage.getItem("nsi-lang") || "en";
    LANG = ql === "es" ? "es" : "en";
    document.documentElement.lang = LANG;
    FOCUS_GROUP = (qp.get("group") || "").trim().toLowerCase();
  } catch (e) {}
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
    TAB = 0; $("#new").open = false; await loadProjects(r.id);
    toast("Case created. Start with the evidence pack.");
  });
  $("#import").addEventListener("change", async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    try { const r = await action("POST", "/api/projects", JSON.parse(await file.text())); await loadProjects(r.id); toast("Case imported."); }
    catch (err) { if (!err.data) showErrors(new Error("Not valid JSON")); }
  });
  document.addEventListener("keydown", (e) => {
    const a = document.activeElement;
    if (["INPUT", "TEXTAREA", "SELECT"].includes(a.tagName) || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "p" || e.key === "P") return setProjector(!PROJECTOR);
    const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!d) return;
    if ($("#tabs").contains(a)) return void document.getElementById("step-" + (+a.id.slice(5) + d))?.focus();  // arrows walk the stepper
    if (TAB !== 1) return;
    if (FOCUS_F + d >= 0 && FOCUS_F + d <= 6) { FOCUS_F += d; render(); }
  });
  window.addEventListener("popstate", async () => {
    const { pid, tab } = fromHash();
    try {
      if (tab === EMOB) { TAB = EMOB; return render(); }
      if (pid && pid !== PID && PROJECTS.some((p) => p.id === pid)) { await flush(); PID = pid; SEL_ITEM = null; $("#project").value = PID; TAB = tab; await reload(); }
      else { TAB = pid ? tab : -1; render(); }
    } catch (err) { showErrors(err); }
  });
  // Never lose work: save at once when the tab is hidden, and warn if a save is still pending on leave.
  document.addEventListener("visibilitychange", () => { if (document.hidden && timer) { clearTimeout(timer); save(); } });
  window.addEventListener("beforeunload", (e) => { if (timer || saveTask) { e.preventDefault(); e.returnValue = ""; } });
  try { PROJECTOR = localStorage.getItem("nsi-projector") === "1"; } catch (e) { /* private mode */ }
  document.documentElement.classList.toggle("projector-mode", PROJECTOR);
  const start = fromHash();
  TAB = start.tab;
  await loadProjects(start.pid);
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
  const note = cfg.unofficial_note || "Unofficial prototype for discussion";
  if (NEUTRAL_HEADER) {
    return h("div", { class: "partner-strip partner-strip-text" },
      h("span", {}, h("strong", {}, "UNFCCC TEC"), " · ", h("strong", {}, "EC Joint Research Centre (CLIMTEC)"), " · ", h("strong", {}, "NDE Germany")),
      h("div", { class: "nsi-unofficial-inline" }, note, " (logos hidden pending partner clearance)"));
  }
  const Ptn = cfg.partners || {};
  const u = unfcccSlot(Ptn.unfccc || {});
  const ec = Ptn.ec || { caption: "EU JRC / European Commission", alt: "European Commission", src: "/assets/logos/ec-commission-logo-en.svg" };
  const nde = Ptn.nde || { caption: "NDE Germany", alt: "NDE Germany", src: "/assets/logos/nde-germany.png" };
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
  const clearPresetOverride = (k) => {
    const map = { climate_objective: "climate_objective", pow_area: "pow_contribution", enablers: "pow_contribution", ta_modalities: "assistance.activities", portfolio_ids: "assistance.activities", deliverables: "assistance.deliverables", timeframe: "timeframe", gender_measures: "gender_cobenefits", nda_coordination: "gcf_readiness", incubator_needed: "incubator_support" };
    if (map[k] && P.ctcn) delete P.ctcn[map[k]];
  };
  const update=(rerender=false, key=null)=>{ if (key) clearPresetOverride(key); P.ctcn_decisions=c; changed(rerender); };
  const choose=(key,value,checked)=>{c[key]=checked?[...new Set([...(c[key]||[]),value])]:(c[key]||[]).filter(x=>x!==value);update(false, key);};
  const checklist = (title, key, opts) => (opts && opts.length) ? h("details", { class: "gp-drawer" },
    h("summary", {}, `${title} (${(c[key] || []).length} selected)`),
    opts.map((v) => h("p", {}, h("label", {}, h("input", { type: "checkbox", checked: (c[key] || []).includes(v), onchange: (e) => choose(key, v, e.target.checked) }), " " + v)))) : "";
  return h('section', {}, h('h2', {}, tr('1. Decide the CTCN request focus & structured presets', '1. Definir el enfoque CTCN y opciones estructuradas')),
    h('p', {class:'banner-draft'}, 'Decision → Annex 3 fields & application packs → draft. Reviewer check (human) is not NDE sign-off.'),
    h('label', {}, 'Technical-assistance objective (draft)', textarea(c.objective, v=>{c.objective=v;update();})),
    h("div", { class: "cols", style: "margin-top:10px" },
      h("label", {}, "Climate objective ", select([["", "- Auto from sector -"], ...(FW.climate_objectives || [])], c.climate_objective || "", (v) => { c.climate_objective = v; update(true, "climate_objective"); })),
      h("label", {}, "CTCN PoW 2023-2027 area ", select([["", "- Auto from sector -"], ...(FW.ctcn_pow_areas || [])], c.pow_area || "", (v) => { c.pow_area = v; update(true, "pow_area"); })),
      h("label", {}, "Expected timeframe ", select([["", "- Default 12 months -"], ...(FW.ta_timeframes || [])], c.timeframe || "", (v) => { c.timeframe = v; update(true, "timeframe"); })),
      h("label", {}, "NDA coordination status ", select([["", "- Select status -"], ...(FW.nda_statuses || [])], c.nda_coordination || "", (v) => { c.nda_coordination = v; update(true, "nda_coordination"); }))),
    h("p", { style: "margin-top:8px" },
      h("strong", {}, "Technology enablers: "),
      (FW.ctcn_enablers || []).map((v) => h("label", { style: "margin-right:12px" }, h("input", { type: "checkbox", checked: (c.enablers || []).includes(v), onchange: (e) => choose("enablers", v, e.target.checked) }), " " + v)),
      h("label", {}, h("input", { type: "checkbox", checked: !!c.incubator_needed, onchange: (e) => { c.incubator_needed = e.target.checked; update(true, "incubator_needed"); } }), " Request CTCN Incubator scoping support")),
    checklist("Assistance modalities (CTCN TA types)", "ta_modalities", FW.ta_modalities),
    checklist("Standard Deliverables (D1-D6 Response Plan milestones)", "deliverables", FW.deliverable_templates),
    checklist("Gender & inclusiveness commitments (CTCN Gender Policy)", "gender_measures", FW.gender_options),
    h('h3', {}, 'Select gaps to prioritize'), (P.sump_gaps||[]).map((g,i)=>h('p', {}, h('label', {}, h('input', {type:'checkbox',checked:(c.gap_indexes||[]).includes(i),onchange:e=>choose('gap_indexes',i,e.target.checked)}), ' '+g.text))),
    h('h3', {}, 'Select Catalyst actions for requested assistance'), P.portfolio.map(p=>h('p', {}, h('label', {}, h('input', {type:'checkbox',checked:(c.portfolio_ids||[]).includes(p.id),onchange:e=>choose('portfolio_ids',p.id,e.target.checked)}), ' '+p.id+': '+(p.name||p.element)))),
    h('button', {class:'primary',onclick:async()=>{await flush();render();}}, tr('Apply presets to Annex 3 & application packs', 'Aplicar a Anexo 3 y solicitudes')),
    h('p', {class:'hint'}, 'Highlighted fields have selected decision sources. Manual field edits are preserved and remain explicitly unverified. Other required fields stay visible for completion.'));
}

function applicationsSection() {
  const box = h("section", {},
    h("h2", {}, tr("Auto-generated public funding & TA application packs (Fit Matcher)", "Solicitudes publicas auto-generadas (Evaluador de ajuste)")),
    explainer("applications"),
    h("p", { class: "hint" }, "Evaluating multilateral and bilateral application windows..."));
  const id = PID;
  api("POST", `/api/projects/${id}/applications`, P)
    .catch(() => api("GET", `/api/projects/${id}/applications`))
    .then((data) => {
      if (!data || id !== PID) return;
      const fit = data.fit_matrix || [];
      const drafts = data.drafts || {};
      const genIds = fit.filter((r) => r.generatable && drafts[r.id]).map((r) => r.id);
      let activeId = genIds[0] || "";
      const preview = h("div", {});
      const drawPreview = () => {
        const dr = drafts[activeId];
        if (!dr) { preview.replaceChildren(); return; }
        preview.replaceChildren(
          h("div", { class: "gp-preview" },
            h("p", {}, h("strong", {}, dr.name), " ", h("span", { class: "val-pill " + (dr.tier === "full_editable_draft" ? "validated" : "suggested") }, dr.tier_label)),
            h("p", { class: "hint" }, `Gatekeeper: ${dr.gatekeeper} · Template source: `, h("a", { href: dr.official_url, target: "_blank", rel: "noopener" }, dr.official_url), ` (accessed ${dr.accessed})`),
            h("p", { class: "field-row" },
              h("button", { type: "button", class: "primary", onclick: () => {
                const secXml = (dr.sections || []).map((s) => docxPara(s.title, { style: "Heading1" }) + docxPara(s.body)).join("");
                const gapRows = (dr.human_gaps || []).map((g, i) => [`Gap ${i + 1}`, g, "Pending human / authority action"]);
                const gapXml = docxPara("Mandatory Human, Institutional and Fiduciary Gaps", { style: "Heading1" }) + docxTable(["#", "Required Action / Document", "Status"], gapRows);
                downloadDocx(`${PID}-${dr.window_id}-draft.docx`, `${dr.name}: ${P.meta.country} (${FW.sectors[P.meta.sector]?.name || P.meta.sector})`,
                  dr.disclaimer, `Tier: ${dr.tier_label} | National Gatekeeper: ${dr.gatekeeper} | Official Template: ${dr.official_url} (accessed ${dr.accessed})`, secXml + gapXml);
              } }, `↓ Download Word (.docx)`), " ",
              h("button", { type: "button", onclick: () => {
                const blob = new Blob([dr.markdown], { type: "text/markdown;charset=utf-8" });
                const url = URL.createObjectURL(blob), a = h("a", { href: url, download: `${PID}-${dr.window_id}-draft.md` });
                a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
                toast(`Downloaded ${PID}-${dr.window_id}-draft.md`);
              } }, `↓ Download Markdown (.md)`)),
            (dr.sections || []).map((sec) => h("details", { open: true, style: "margin:6px 0" },
              h("summary", {}, h("strong", {}, sec.title)),
              h("pre", { style: "white-space:pre-wrap" }, sec.body))),
            h("h4", {}, "Mandatory human, institutional & fiduciary gaps (required before submission)"),
            h("ul", {}, (dr.human_gaps || []).map((g) => h("li", {}, g)))));
      };
      drawPreview();
      box.replaceChildren(
        h("h2", {}, tr("Auto-generated public funding & TA application packs (Fit Matcher)", "Solicitudes publicas auto-generadas (Evaluador de ajuste)")),
        explainer("applications"),
        h("p", { class: "banner-draft" }, data.disclaimer),
        h("table", {},
          h("tr", {}, ["Fit", "Public Window", "Generation Tier", "National Gatekeeper", "Assessment & Official Source"].map((x) => h("th", {}, x))),
          fit.map((r) => h("tr", { class: r.tier === "not_recommended" ? "bench-row-gap" : "" },
            h("td", {}, h("strong", {}, `${r.fit_score}/10`)),
            h("td", {}, h("strong", {}, r.name), h("div", { class: "hint" }, r.envelope)),
            h("td", {}, h("span", { class: "qa-pill " + (r.tier === "full_editable_draft" ? "pass" : (r.tier === "concept_skeleton" ? "warn" : "fail")) }, r.tier_label)),
            h("td", {}, r.gatekeeper),
            h("td", {}, r.why_fit, h("div", { class: "hint" }, h("a", { href: r.official_url, target: "_blank", rel: "noopener" }, "Official template / guidelines"), ` (accessed ${r.accessed})`))))),
        h("div", { class: "gp-controls" },
          h("label", {}, h("strong", {}, tr("Preview & export generated pack ", "Previsualizar y descargar borrador ")),
            select(genIds.map((wid) => [wid, `[${fit.find((x) => x.id === wid)?.fit_score}/10] ${drafts[wid].name}`]), activeId, (v) => { activeId = v; drawPreview(); }, { "aria-label": "Select public application pack" }))),
        preview);
    }).catch(showErrors);
  return box;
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


// ---- Good-practice CFF drawers, validation lifecycle & goal-seeking Stage 1-2-3 QA ----
const GP_CACHE = {};
function loadGoodPractices(id) {
  const key = `${id}:${P?.goal_profile || "balanced"}:${(P?.portfolio || []).length}`;
  if (!GP_CACHE[key]) {
    GP_CACHE[key] = api("POST", `/api/projects/${id}/good-practices`, P)
      .catch(() => api("GET", `/api/projects/${id}/good-practices`))
      .catch(() => null);
  }
  return GP_CACHE[key];
}

function validationBar(entry, onRemove, label) {
  if (!entry || entry.validation_status !== "suggested") {
    return entry?.validation_status ? h("div", { class: "hint" }, h("span", { class: "val-pill " + entry.validation_status }, entry.validation_status), entry.badge ? ` · ${entry.badge}` : "") : "";
  }
  return h("div", { class: "val-bar" },
    h("span", { class: "val-pill suggested" }, tr("Suggested (validate in workshop)", "Sugerido (validar en taller)")),
    entry.badge ? h("span", {}, entry.badge) : "",
    entry.source && String(entry.source).startsWith("http") ? h("a", { href: entry.source, target: "_blank", rel: "noopener" }, "Source") : "",
    h("button", { type: "button", onclick: () => { entry.validation_status = "validated"; toast("Validated by workshop."); changed(true); } }, tr("Validate", "Validar")),
    h("button", { type: "button", onclick: () => { entry.validation_status = "adapted"; toast("Marked adapted for local context."); changed(true); } }, tr("Mark adapted", "Adaptar")),
    h("button", { type: "button", class: "quiet", onclick: () => {
      const why = prompt(`1-line reason for rejecting "${label}" (logged to learning log):`) || "Not applicable to national context";
      (P.workshops.log ||= []).push({ at: new Date().toISOString().slice(0, 10), what: `Rejected suggestion: ${label}`, why });
      onRemove();
      toast("Suggestion rejected and rationale logged.");
    } }, tr("Reject", "Rechazar")));
}

function stage1BarrierPromptDrawer(fnId) {
  const box = h("details", { class: "gp-drawer" },
    h("summary", {}, `Optional good-practice barrier prompts for ${fnId} (open after room scores)`),
    h("p", { class: "hint" }, "Loading..."));
  const id = PID;
  loadGoodPractices(id).then((gp) => {
    if (!gp || id !== PID) return;
    const list = (gp.stage1?.barriers || []).filter((b) => b.function === fnId);
    const body = list.length ? list.map((b) => h("div", { class: "gp-preview" },
      h("strong", {}, `[${b.selection_score}/10 | ${b.badge}] `), b.title, " ",
      h("a", { href: b.source_url, target: "_blank", rel: "noopener" }, b.source_label), " ",
      h("button", { type: "button", class: "quiet", onclick: () => {
        const cur = P.functions[fnId].notes || "";
        P.functions[fnId].notes = (cur ? cur + " " : "") + `[Suggested barrier prompt to validate: ${b.title} (${b.source_label})]`;
        changed(true);
        toast(`Added barrier prompt to ${fnId} consensus notes.`);
      } }, "+ Add prompt to notes"))) : [h("p", { class: "hint" }, "No pre-filled prompt for this function.")];
    box.replaceChildren(h("summary", {}, `Optional good-practice barrier prompts for ${fnId} (open after room scores)`), explainer("cff_drawer"), ...body);
  });
  return box;
}

function stage1GoodPracticeDrawer(kind, onInsert) {
  const box = h("details", { class: "gp-drawer" },
    h("summary", {}, `Suggest ${kind} from public good practices (Local / Regional / International)`),
    h("p", { class: "hint" }, "Loading..."));
  const id = PID;
  loadGoodPractices(id).then((gp) => {
    if (!gp || id !== PID) return;
    const all = gp.stage1?.[kind] || [];
    if (!all.length) { box.replaceChildren(h("summary", {}, `Suggest ${kind} from public good practices`), h("p", { class: "hint" }, "No pre-filled items for this sector.")); return; }
    let scope = "all", pickedId = all[0].id;
    const wrap = h("div", {});
    const draw = () => {
      const filtered = scope === "all" ? all : all.filter((x) => x.scope === scope);
      if (!filtered.some((x) => x.id === pickedId)) pickedId = filtered[0]?.id || "";
      const cur = filtered.find((x) => x.id === pickedId);
      const labelOf = (x) => `[${x.selection_score}/10 | ${x.badge}] ${x.driver || x.trend || x.actor || x.initiative}`;
      wrap.replaceChildren(
        explainer("cff_drawer"),
        h("div", { class: "gp-controls" },
          h("label", {}, "Scope ", select([["all", "All scopes"], ["local", "Local"], ["regional", "Regional"], ["international", "International"]], scope, (v) => { scope = v; draw(); })),
          filtered.length ? select(filtered.map((x) => [x.id, labelOf(x).slice(0, 110)]), pickedId, (v) => { pickedId = v; draw(); }, { "aria-label": `Select ${kind} good practice` }) : h("span", { class: "hint" }, "No items in this scope."),
          cur ? h("button", { type: "button", class: "primary", onclick: () => onInsert(cur) }, "+ Insert as suggested") : ""),
        cur ? h("div", { class: "gp-preview" },
          h("strong", {}, `${cur.selection_score}/10`), ` · ${cur.badge} · Functions: ${(cur.functions || []).join(", ") || "cross-cutting"} · `,
          h("a", { href: cur.source_url, target: "_blank", rel: "noopener" }, cur.source_label), ` (accessed ${cur.accessed})`,
          cur.implication || cur.direction || cur.role ? h("div", {}, cur.implication || cur.direction || cur.role) : "") : "");
    };
    draw();
    box.replaceChildren(h("summary", {}, `Suggest ${kind} from public good practices (${all.length} ranked; keep closed until room speaks first)`), wrap);
  });
  return box;
}

function stage2GoodPracticeDrawer(onInsert) {
  const box = h("details", { class: "gp-drawer" },
    h("summary", {}, "Suggest portfolio actions from public good practices (Local / Regional / International)"),
    h("p", { class: "hint" }, "Loading..."));
  const id = PID;
  loadGoodPractices(id).then((gp) => {
    if (!gp || id !== PID) return;
    const all = gp.stage2?.portfolio || [];
    let scope = "all", mode = "priority", pickedId = all[0]?.id || "";
    const wrap = h("div", {});
    const draw = () => {
      let filtered = all.filter((x) => (scope === "all" || x.scope === scope) && (mode === "all" || x.matches_priority));
      if (!filtered.length && mode === "priority") filtered = all.filter((x) => scope === "all" || x.scope === scope);
      if (!filtered.some((x) => x.id === pickedId)) pickedId = filtered[0]?.id || "";
      const cur = filtered.find((x) => x.id === pickedId);
      wrap.replaceChildren(
        explainer("cff_drawer"),
        h("p", { class: "hint" }, gp.banner),
        h("div", { class: "gp-controls" },
          h("label", {}, "Scope ", select([["all", `All (${all.length})`], ["local", `Local (${gp.counts.stage2_local})`], ["regional", `Regional (${gp.counts.stage2_regional})`], ["international", `International (${gp.counts.stage2_international})`]], scope, (v) => { scope = v; draw(); })),
          h("label", {}, "Filter ", select([["priority", "Matching Stage 1 High/severe barriers"], ["all", "All F1-F7 functions"]], mode, (v) => { mode = v; draw(); })),
          filtered.length ? select(filtered.map((x) => [x.id, `[${x.selection_score}/10 | ${x.badge}] ${x.name}`.slice(0, 120)]), pickedId, (v) => { pickedId = v; draw(); }, { "aria-label": "Select good-practice portfolio item" }) : h("span", { class: "hint" }, "No matching items."),
          cur ? h("button", { type: "button", class: "primary", onclick: () => onInsert(cur) }, "+ Insert into grid as suggested") : ""),
        cur ? h("div", { class: "gp-preview" },
          h("strong", {}, `Selection score ${cur.selection_score}/10`),
          ` (Barrier ${cur.score_breakdown.barrier_fit} + Context ${cur.score_breakdown.context} + Gap ${cur.score_breakdown.gap_closure} + Evidence ${cur.score_breakdown.evidence})`,
          cur.what_if?.summary ? h("div", { class: "what-if-box" }, tr("Predicted What-If impact before insert: ", "Impacto estimado antes de insertar: "), cur.what_if.summary) : "",
          h("div", { style: "margin-top:6px" }, `Element: ${cur.element} | Cell: ${cur.cell} | Level: ${cur.level} | Functions: ${(cur.functions || []).join(", ")}`),
          h("div", {}, "Source: ", h("a", { href: cur.source_url, target: "_blank", rel: "noopener" }, cur.source_label), ` (accessed ${cur.accessed})`)) : "");
    };
    draw();
    box.replaceChildren(h("summary", {}, `Suggest portfolio actions from public good practices (${all.length} ranked from STIP Compass, CTCN Open Data, JRC STEEP & WIPO GREEN)`), wrap);
  });
  return box;
}

function stage3GoodPracticeDrawer(onInsert) {
  const box = h("details", { class: "gp-drawer" },
    h("summary", {}, "Suggest maturity-sequenced pathway template (Local / International)"),
    h("p", { class: "hint" }, "Loading..."));
  const id = PID;
  loadGoodPractices(id).then((gp) => {
    if (!gp || id !== PID) return;
    const all = gp.stage3?.pathways || [];
    if (!all.length) return;
    let pickedId = all[0].id;
    const wrap = h("div", {});
    const draw = () => {
      const cur = all.find((x) => x.id === pickedId) || all[0];
      wrap.replaceChildren(
        explainer("cff_drawer"),
        h("div", { class: "gp-controls" },
          select(all.map((x) => [x.id, `[${x.selection_score}/10 | ${x.badge}] ${x.name}`]), pickedId, (v) => { pickedId = v; draw(); }, { "aria-label": "Select pathway template" }),
          h("button", { type: "button", class: "primary", onclick: () => onInsert(cur) }, "+ Insert pathway template as suggested")),
        h("div", { class: "gp-preview" },
          h("strong", {}, `${cur.selection_score}/10 · ${cur.badge} · `),
          h("a", { href: cur.source_url, target: "_blank", rel: "noopener" }, cur.source_label),
          h("ul", {}, (cur.phases || []).map((ph) => h("li", {}, ph.name)))));
    };
    draw();
    box.replaceChildren(h("summary", {}, `Suggest maturity-sequenced pathway template (${all.length} templates; auto-maps Stage 2 items by function)`), wrap);
  });
  return box;
}

function mixComparatorSection(qa) {
  const items = P.portfolio || [];
  if (items.length < 2) return "";
  const scoresById = Object.fromEntries((qa.portfolio_scores || []).map((r) => [r.id, r]));
  const rows = FW.grid.rows;
  const rowOf = (cell) => rows.findIndex((r) => r.includes(cell));
  const highFns = FIDS().filter((f) => P.functions[f]?.priority === "High");
  if (!MIX_B_IDS || !MIX_B_IDS.some((id) => items.some((it) => it.id === id))) {
    MIX_B_IDS = (qa.portfolio_scores || []).slice(0, Math.min(3, items.length)).map((r) => r.id);
  }
  const wrap = h("div", {});
  const stats = (subset) => {
    const fns = new Set(subset.flatMap((it) => it.functions || []));
    const highCov = highFns.filter((f) => fns.has(f)).length;
    const gridRows = new Set(subset.map((it) => rowOf(it.cell)).filter((r) => r >= 0)).size;
    const regimeOk = subset.some((it) => it.level === "regime" || (it.functions || []).includes("F6") || it.element === "Coordination");
    const shocks = subset.reduce((s, it) => s + (scoresById[it.id]?.shock_count || 0), 0);
    const meanScore = subset.length ? +(subset.reduce((s, it) => s + (scoresById[it.id]?.selection_score || 0), 0) / subset.length).toFixed(1) : 0;
    return { n: subset.length, highCov, highTotal: highFns.length, gridRows, regimeOk, shocks, meanScore };
  };
  const draw = () => {
    const mixA = items;
    const mixB = items.filter((it) => MIX_B_IDS.includes(it.id));
    const a = stats(mixA), b = stats(mixB);
    const card = (title, s, cls) => h("div", { class: "mix-card " + cls },
      h("h4", { style: "margin-top:0" }, title),
      h("ul", {},
        h("li", {}, h("strong", {}, "Items: "), String(s.n)),
        h("li", {}, h("strong", {}, "High-function coverage: "), `${s.highCov} / ${s.highTotal}`),
        h("li", {}, h("strong", {}, "3x3 grid rows covered: "), `${s.gridRows} / 3`),
        h("li", {}, h("strong", {}, "Regime / F6 alignment: "), s.regimeOk ? "Yes" : "Gap"),
        h("li", {}, h("strong", {}, "Total shock exposures: "), String(s.shocks)),
        h("li", {}, h("strong", {}, "Mean 1-10 selection score: "), `${s.meanScore} / 10`)));
    wrap.replaceChildren(
      h("p", { class: "hint" }, tr("Compare your full current portfolio (Mix A) against a focused subset (Mix B) to test whether a leaner package achieves higher resilience or score per action.", "Compare la cartera actual completa (Mezcla A) frente a un subconjunto enfocado (Mezcla B) para evaluar resiliencia y puntaje.")),
      h("div", { class: "gp-controls" },
        h("strong", {}, tr("Mix B items: ", "Elementos Mezcla B: ")),
        items.map((it) => h("label", {}, h("input", {
          type: "checkbox",
          checked: MIX_B_IDS.includes(it.id),
          onchange: (e) => {
            MIX_B_IDS = e.target.checked ? [...new Set([...MIX_B_IDS, it.id])] : MIX_B_IDS.filter((x) => x !== it.id);
            draw();
          },
        }), ` ${it.id} (${scoresById[it.id]?.selection_score ?? "-"}/10)`))),
      h("div", { class: "mix-grid" },
        card(tr("Mix A: Full current portfolio", "Mezcla A: Cartera actual"), a, ""),
        card(tr("Mix B: Focused alternative subset", "Mezcla B: Subconjunto enfocado"), b, "alt")));
  };
  draw();
  return h("details", { class: "gp-drawer", open: true },
    h("summary", {}, tr("Portfolio Mix Comparator (Mix A vs Mix B)", "Comparador de carteras (Mezcla A vs Mezcla B)")),
    wrap);
}

function ctcnReadinessSection() {
  const box = h("section", {},
    h("h2", {}, tr("CTCN Annex 3 Completeness & Bankability Rubric (0-100)", "Rubrica de preparacion CTCN Anexo 3 (0-100)")),
    explainer("ctcn_rubric"),
    h("p", { class: "hint" }, "Calculating CTCN readiness rubric..."));
  const id = PID;
  api("POST", `/api/projects/${id}/progression-qa`, P)
    .catch(() => api("GET", `/api/projects/${id}/progression-qa`))
    .then((qa) => {
      if (!qa?.ctcn_readiness || id !== PID) return;
      const r = qa.ctcn_readiness;
      box.replaceChildren(
        h("h2", {}, tr("CTCN Annex 3 Completeness & Bankability Rubric (0-100)", "Rubrica de preparacion CTCN Anexo 3 (0-100)")),
        explainer("ctcn_rubric"),
        h("p", {}, h("strong", {}, `CTCN Readiness Score: ${r.score} / 100`), " ", h("span", { class: "val-pill " + (r.score >= 80 ? "validated" : "suggested") }, r.grade)),
        h("div", { class: "stage-progress", style: "margin-bottom:12px" }, progressBar(r.score, 100, "CTCN readiness score")),
        h("table", {},
          h("tr", {}, ["Criterion", "Score", "Status", "Next improvement"].map((x) => h("th", {}, x))),
          (r.criteria || []).map((c) => h("tr", {},
            h("td", {}, h("strong", {}, c.name)),
            h("td", {}, `${c.score} / ${c.max}`),
            h("td", {}, h("span", { class: "qa-pill " + c.status }, c.status)),
            h("td", {}, c.hint)))),
        h("p", { class: "hint" }, r.advisory_note));
    }).catch(showErrors);
  return box;
}

function progressionQASection(stageNum) {
  const box = h("section", {}, h("h2", {}, stageNum === 3 ? "Goal-seeking guidance & Stage 1 -> 2 -> 3 Progression QA" : `Goal-seeking guidance & Stage ${stageNum} Progression QA`), h("p", { class: "hint" }, "Calculating deterministic QA checks..."));
  const id = PID;
  api("POST", `/api/projects/${id}/progression-qa`, P)
    .catch(() => api("GET", `/api/projects/${id}/progression-qa`))
    .then((qa) => {
      if (!qa || id !== PID) return;
      const checks = qa.checks || [];
      const g = qa.goal_guidance || {};
      const pillars = Object.values(g.pillars || {});
      const fails = checks.filter((c) => c.status === "fail").length;
      const warns = checks.filter((c) => c.status === "warn").length;
      const gpName = (FW.goal_profiles || {})[qa.goal_profile || P.goal_profile || "balanced"]?.name || "Balanced";
      const children = [
        h("h2", {}, stageNum === 3 ? "Goal-seeking guidance & Stage 1 -> 2 -> 3 Progression QA" : `Goal-seeking guidance & Stage ${stageNum} Progression QA`),
        h("p", { class: "hint" }, `Active goal profile: ${gpName}. `, g.advisory_note || "Deterministic Layer A checks across Stage 1 -> Stage 2 -> Stage 3."),
        h("div", { class: "qa-grid" },
          pillars.map((pl) => h("div", { class: "qa-pillar" },
            h("div", { class: "hint" }, pl.label),
            h("div", { class: "qa-score" }, `${pl.score} / ${pl.max}`),
            progressBar(pl.score, pl.max, pl.label)))),
        h("p", {}, h("strong", {}, `Outcome Readiness: ${g.readiness_score ?? 0} / 100`), ` · CTCN Rubric: ${qa.summary?.ctcn_readiness_score ?? 0} / 100 · Checks: ${checks.length - fails - warns} passed, ${warns} warnings, ${fails} action required`),
      ];
      if ((g.top_actions || []).length) {
        children.push(h("h3", {}, "Top goal-seeking next actions (ranked by 1-10 outcome impact)"),
          h("ul", { class: "goal-list" }, g.top_actions.slice(0, 3).map((a, idx) => h("li", {},
            h("div", {}, h("strong", {}, `#${idx + 1} [${a.impact_score}/10] ${a.title}`), h("div", { class: "hint" }, `${a.why} Next: ${a.next_step}`)),
            h("button", { type: "button", class: "secondary", onclick: () => go(a.target_stage) }, `Go to ${TABS[a.target_stage]?.[0] || "stage"} ->`)))));
      }
      if (stageNum >= 2 && (qa.portfolio_scores || []).length) {
        children.push(h("h3", {}, "Intermediate selection scoring: Stage 2 portfolio items (1-10)"),
          explainer("selection_score"),
          h("table", {}, h("tr", {}, ["Item", "Score", "Breakdown (B/S/L/R)", "Recommended phase", "CTCN TA fit"].map((x) => h("th", {}, x))),
            qa.portfolio_scores.map((r) => h("tr", {},
              h("td", {}, h("strong", {}, r.id), " ", r.name),
              h("td", {}, h("strong", {}, `${r.selection_score}/10`)),
              h("td", {}, `${r.breakdown.barrier_impact} / ${r.breakdown.shock_resilience} / ${r.breakdown.leverage} / ${r.breakdown.readiness}`),
              h("td", {}, r.recommended_phase),
              h("td", {}, r.ctcn_candidate ? h("span", { class: "val-pill validated" }, "Priority candidate") : h("span", { class: "hint" }, "Optional"))))),
          mixComparatorSection(qa));
      }
      children.push(h("h3", {}, "Stage 1 -> Stage 2 -> Stage 3 Progression QA checklist (QA-01 to QA-08)"),
        h("table", {}, h("tr", {}, ["Rule", "Transition", "Status", "Finding & fix hint"].map((x) => h("th", {}, x))),
          checks.map((c) => h("tr", {},
            h("td", {}, h("strong", {}, c.id), " ", c.title),
            h("td", {}, c.transition),
            h("td", {}, h("span", { class: "qa-pill " + c.status }, c.status)),
            h("td", {}, c.explanation, c.fix_hint ? h("div", { class: "hint" }, "Fix: " + c.fix_hint) : "")))));
      box.replaceChildren(...children);
    }).catch(showErrors);
  return box;
}

boot().catch(showErrors);
