// Workbench: one case, one navigation, one next step. Reads and writes the same project API as the full editor.
"use strict";
(() => {
  const { h } = N, $ = (s) => document.querySelector(s);
  let FW, T, LIST = [], DOCS = new Map(), PID = null, D = null, VIEW = "cases", FOCUS = null, SHOCK = "", TECH = null, OPEN = new Set(["Vehicle"]), COUNTRY = "Chile", SECTOR = "", timer = null, toastTimer = null, SAVE = "";
  const VIEWS = [["overview", "Overview"], ["evidence", "Evidence"], ["diagnosis", "Diagnosis"], ["actions", "Actions"], ["tipping", "Tipping points"], ["pathway", "Pathway"], ["outputs", "Outputs"]];
  const sectorName = (s) => (FW.sectors[s]?.name || s).replace(/ \(.*\)$/, "");
  const editor = (tab) => `/editor?logos=text#${PID}/${tab}`;
  const toast = (m) => { const t = $("#toast"); t.textContent = m; t.classList.add("show"); clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("show"), 3500); };
  function changed() {
    render(true); SAVE = "Saving"; clearTimeout(timer);
    const id = PID, doc = D;
    timer = setTimeout(async () => {
      try { await N.save(id, doc); SAVE = "Saved"; } catch (e) { SAVE = "Not saved: " + (e.errors?.[0] || e.message); toast(SAVE); }
      const s = $("#save"); if (s) s.textContent = SAVE;
    }, 500);
  }
  const url = () => "#" + [PID && VIEWS.some(([v]) => v === VIEW) ? PID : null, VIEW, VIEW === "technologies" ? TECH : FOCUS].filter(Boolean).join("/");
  // Embedded copies run without an address of their own; the browser then refuses this and nothing is lost.
  const setUrl = (how) => { try { history[how](null, "", url()); } catch (e) { /* embedded copy */ } };
  async function go(view, { pid = PID, focus = null, push = true } = {}) {
    if (pid && VIEWS.some(([v]) => v === view)) { if (pid !== PID || !D) { PID = pid; if (!DOCS.has(pid)) DOCS.set(pid, await N.load(pid)); D = DOCS.get(pid); TECH = null; SHOCK = ""; } }
    VIEW = view; FOCUS = focus;
    if (push) setUrl("pushState");
    render(); scrollTo(0, 0); $("#main").focus({ preventScroll: true });
  }
  async function fromHash() {
    const [a, b, c] = location.hash.slice(1).split("/");
    if (/^[0-6]$/.test(b)) return location.replace("/editor?logos=text#" + [LIST.find((p) => p.id === a)?.id || "", Number(b)].join("/")); // links from before the workbench was the start page
    // Only values from our own lists go further, never the text of the address itself.
    const known = LIST.find((p) => p.id === a), view = VIEWS.find(([v]) => v === b)?.[0] || "overview";
    if (known) return go(view, { pid: known.id, focus: [...Object.keys(FW.functions), ...T.technologies.map((t) => t.id)].find((x) => x === c) || null, push: false });
    if (a === "technologies") { TECH = T.technologies.find((t) => t.id === b)?.id || null; return go("technologies", { push: false }); }
    return go("cases", { push: false });
  }
  const head = (title, text, tools) => h("div", { class: "head" }, h("div", {}, h("h1", {}, title), text ? h("p", {}, text) : ""), tools || "");
  const priority = (v) => (v.priority === "High" ? h("span", { class: "state miss" }, "High priority") : h("span", { class: "quiet" }, `${v.priority} priority`));

  // The next step is always one sentence and one button.
  function nextStep(d) {
    const fs = N.functions(d, FW), open = fs.filter((f) => f.mean == null);
    if (!(d.evidence || []).length) return ["Add the first evidence", "Nothing is on file yet. Start with an excerpt from the NDC or a sector plan.", "Open evidence", () => go("evidence")];
    if (open.length) return [`Score ${open.length} of 7 functions`, `Not scored yet: ${open.map((f) => f.name).join(", ")}.`, "Open diagnosis", () => go("diagnosis", { focus: open[0].id })];
    const split = fs.filter((f) => f.spread > 0.95).sort((a, b) => b.spread - a.spread)[0], gap = fs.find((f) => f.v.priority === "High" && !f.actions.length);
    if (gap) return [`No action covers ${gap.name}`, "It is a high priority, but nothing in the portfolio works on it.", "Open actions", () => go("actions")];
    if (!d.workshops?.ws1 && split) return [`Settle one disagreement: ${split.name}`, `The stakeholder groups are ${split.spread.toFixed(1)} points apart on a scale of 3. Talk it through, then close Workshop 1.`, "See the scores", () => go("diagnosis", { focus: split.id })];
    if (!d.workshops?.ws1) return ["Close Workshop 1", "All seven functions are scored. Freeze the result so Workshop 2 has a fixed starting point.", "Freeze in the full editor", () => { location.href = editor(1); }];
    if (!d.workshops?.ws2) return ["Prepare Workshop 2", "Test the actions against shocks, then put them in order.", "Open actions", () => go("actions")];
    return ["Review the draft request", "Both workshops are closed. The NDE reviews and signs outside this tool.", "Open outputs", () => go("outputs")];
  }
  // ---- all cases ----
  function cases() {
    const sectors = [...new Set(LIST.map((p) => p.sector))], rows = LIST.filter((p) => !SECTOR || p.sector === SECTOR);
    return [head("Cases", "One case is one place and one sector. Open it to see what holds the innovation system back and what to do next.", h("a", { class: "btn", href: "/editor?logos=text" }, "New case or import")),
      h("div", { class: "chips" }, [["", "All sectors"], ...sectors.map((s) => [s, sectorName(s)])].map(([s, n]) => h("button", { class: "chip", "aria-pressed": String(SECTOR === s), onclick: () => { SECTOR = s; render(); } }, n))),
      h("div", { class: "scroll", style: "margin-top:18px" }, h("table", { class: "stack" }, h("thead", {}, h("tr", {}, ["Place and sector", "Biggest barriers", "Actions", "Next step"].map((t) => h("th", { scope: "col" }, t)))),
        h("tbody", {}, rows.map((p) => { const d = DOCS.get(p.id), b = N.bottlenecks(d, FW);
          return h("tr", { class: "pick", onclick: () => go("overview", { pid: p.id }) },
            h("td", {}, h("button", { class: "link" }, N.place(p)), h("div", { class: "quiet" }, sectorName(p.sector))),
            h("td", { "data-l": "Biggest barriers" }, b.length ? b.map((f) => h("div", {}, f.name)) : h("span", { class: "quiet" }, "Not scored yet")),
            h("td", { "data-l": "Actions", class: "num" }, (d.portfolio || []).length),
            h("td", { "data-l": "Next step" }, nextStep(d)[0])); }))))];
  }
  // ---- technologies ----
  function technologies() {
    TECH ||= "solar_pv";
    const t = T.technologies.find((x) => x.id === TECH), has = t.data === "series";
    if (has && !T.adoption.series[t.id][COUNTRY]) COUNTRY = Object.keys(T.adoption.series[t.id])[0];
    const lines = has ? Object.keys(T.adoption.series[t.id]).map((c) => ({ name: c, points: N.series(T, t.id, c), strong: c === COUNTRY })) : [];
    const last = has ? N.series(T, t.id, COUNTRY).slice(-1)[0] : null, crossed = has ? N.series(T, t.id, COUNTRY).find((p) => p[1] >= 5) : null;
    return [head("Technologies and tipping points", "A technology tips when each new user makes the next one more likely. The curve shows how far uptake has come. The case shows what still stands in the way."),
      h("div", { class: "split" }, h("nav", { class: "list", "aria-label": "Technologies" }, T.technologies.map((x) => h("button", { "aria-current": x.id === TECH ? "true" : null, onclick: () => { TECH = x.id; setUrl("replaceState"); render(true); } },
        h("b", {}, x.name), h("span", {}, x.data === "series" ? (({ length }, w) => `${length - w} countries${w ? " and world" : ""}`)(Object.keys(T.adoption.series[x.id]), Number("World" in T.adoption.series[x.id])) : x.data === "held" ? "Data held back" : "No data yet")))),
      h("section", {}, h("h2", {}, t.name), h("p", { class: "quiet" }, t.measure),
        has ? [h("div", { style: "display:flex;gap:16px 40px;align-items:flex-end;flex-wrap:wrap;margin:18px 0 12px" }, h("div", {}, h("div", { class: "big" }, last[1].toFixed(1) + "%"), h("div", { class: "quiet" }, `${COUNTRY}, ${last[0]}`)),
            h("p", { style: "max-width:40ch" }, h("strong", {}, N.stage(T, last[1]).name + ". "), crossed ? `${COUNTRY} passed 5% in ${crossed[0]}.` : `${COUNTRY} has not reached 5% yet.`)),
          h("div", { class: "chips", style: "margin-bottom:12px" }, lines.map((l) => h("button", { class: "chip", "aria-pressed": String(l.strong), onclick: () => { COUNTRY = l.name; render(true); } }, l.name))),
          N.uptake(T, lines, { onpick: (c) => { COUNTRY = c; render(true); }, label: `${t.measure} by country and year` }), N.source(T, t.id)]
        : h("div", { class: "nodata", style: "margin-top:18px" }, h("h3", {}, t.data === "held" ? "Data exists, not shown here" : "No sourced series yet"), h("p", {}, t.data_note || `To switch this curve on, add a national series for: ${t.measure.toLowerCase()}. Until then the page shows no figure.`)),
        h("div", { class: "block" }, h("h2", {}, "Cases that use it"), caseLinks(t)))),
      T.lessons[t.id] ? h("section", { class: "block" }, h("h2", {}, "What other countries learned"), h("div", { class: "lessons" }, T.lessons[t.id].map((l) => h("article", {}, h("h3", {}, `${l.country}: ${N.lower(l.title)}`), h("p", {}, l.text), h("p", {}, h("strong", {}, l.todo)), h("a", { href: l.url, target: "_blank", rel: "noopener" }, l.source))))) : "",
      h("section", { class: "block" }, h("h2", {}, "How to read the stages"), h("p", { class: "quiet", style: "max-width:75ch" }, "Early use from 1%, take-off from 5%, fast growth from 16%, mainstream from 50%. The cut-offs help to compare countries. They do not prove that a technology has tipped."),
        h("p", { class: "source" }, "Conditions and definition: ", T.references.map((r, i) => [i ? " and " : "", h("a", { href: r.url, target: "_blank", rel: "noopener" }, r.title)]), ". Read as search extracts so far, open them before quoting."))];
  }
  function caseLinks(t) {
    const hits = LIST.filter((p) => N.techs(DOCS.get(p.id), T).some((x) => x.id === t.id));
    return hits.length ? h("ul", {}, hits.map((p) => h("li", { style: "padding:6px 0" }, h("button", { class: "link", onclick: async () => { const id = t.id; await go("tipping", { pid: p.id, focus: id }); } }, `${N.place(p)}: ${sectorName(p.sector)}`)))) : h("p", { class: "quiet" }, "None yet.");
  }
  // ---- one case ----
  function overview() {
    const fs = N.functions(D, FW), top = N.bottlenecks(D, FW), [t, why, label, act] = nextStep(D), tech = N.techs(D, T)[0], weak = tech && N.weakest(N.readiness(D, T, tech.id));
    return [head(top.length ? `${top.map((f, i) => (i ? N.lower(f.name) : f.name)).join(" and ")} hold${top.length > 1 ? "" : "s"} back ${N.words(sectorName(D.meta.sector))} in ${N.place({ ...D, country: D.meta.country })}` : "Not scored yet"),
      h("section", { class: "next" }, h("div", {}, h("h2", {}, t), h("p", {}, why)), h("button", { class: "btn", onclick: act }, label)),
      h("section", { class: "block" }, h("h2", {}, "How well the seven functions work"), h("p", { class: "quiet" }, "Longer bar, stronger barrier. 0 is working well, 3 blocks progress. Orange marks the high priorities."),
        fs.map((f) => h("button", { class: "fn", onclick: () => go("diagnosis", { focus: f.id }) }, h("b", {}, f.name), h("span", { class: "bar" }, h("i", { class: f.v.priority === "High" ? "hot" : "", style: `width:${(f.mean || 0) / 3 * 100}%` })), h("span", { class: "num" }, `${N.fmt(f.mean)} of 3`), h("span", { class: f.actions.length ? "quiet" : "bad" }, f.actions.length ? `${f.actions.length} action${f.actions.length > 1 ? "s" : ""}` : "No action yet")))),
      tech ? h("section", { class: "block" }, h("h2", {}, "On the way to a tipping point"), h("p", { style: "max-width:75ch" }, h("strong", {}, `${tech.name}: ${N.lower(checkOf(tech, N.readiness(D, T, tech.id)).verdict)}. `), weak ? `The weakest condition is ${weak.name.toLowerCase()} (${N.ready(weak.score).toLowerCase()}). ${weak.actions.length ? `${weak.actions.length} planned action${weak.actions.length > 1 ? "s" : ""} work${weak.actions.length > 1 ? "" : "s"} on it.` : "No planned action works on it."}` : "Score the functions to see the weakest condition."),
        h("p", { style: "margin-top:10px" }, h("button", { class: "btn", onclick: () => go("tipping", { focus: tech.id }) }, "Open tipping points"))) : ""];
  }
  function evidence() {
    const E = D.evidence || [], used = (id) => Object.entries(D.functions).filter(([, v]) => (v.evidence || []).includes(id)).map(([f]) => FW.functions[f].name);
    return [head("Evidence", `${E.length} source${E.length === 1 ? "" : "s"} on file. Every score should point to at least one.`, h("a", { class: "btn", href: editor(0) }, "Add evidence in the full editor")),
      E.length ? h("div", { class: "scroll" }, h("table", { class: "stack" }, h("thead", {}, h("tr", {}, ["Source", "What it says", "Supports"].map((x) => h("th", { scope: "col" }, x)))), h("tbody", {}, E.map((e) => h("tr", {},
        h("td", { style: "width:32%" }, h("strong", {}, N.clean(e.title)), e.url ? h("a", { href: e.url, target: "_blank", rel: "noopener" }, "Open source") : h("span", { class: "quiet" }, "No link"), e.accessed ? h("span", { class: "quiet" }, `, opened ${e.accessed}`) : ""),
        h("td", {}, N.clean(e.excerpt)), h("td", { style: "width:22%", "data-l": "Supports" }, used(e.id).join(", ") || h("span", { class: "bad" }, "Not used yet"))))))) : h("p", { class: "quiet" }, "No evidence yet. Add an excerpt from the NDC, BTR or a sector plan.")];
  }
  const segment = (label, cur, pick, warn = true) => { const b = h("span", { class: "seg", role: "radiogroup", "aria-label": label }, [0, 1, 2, 3].map((v) => h("button", { role: "radio", class: warn && v === 3 ? "hot" : "", "aria-checked": String(cur === v), tabindex: cur === v || (cur == null && v === 0) ? 0 : -1, onclick: () => pick(v), onkeydown: (e) => { const s = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (s) { e.preventDefault(); [...b.children][Math.max(0, Math.min(3, v + s))].focus(); } } }, v))); return b; };
  function diagnosis() {
    const fs = N.functions(D, FW), f = fs.find((x) => x.id === FOCUS) || N.bottlenecks(D, FW)[0] || fs[0], v = f.v, highs = fs.filter((x) => x.v.priority === "High" && x.id !== f.id).length;
    return [head("Diagnosis", "Seven functions keep an innovation system going. Pick one, score it and see whether the groups agree."),
      h("div", { class: "split" }, h("nav", { class: "list", "aria-label": "Functions" }, fs.map((x) => h("button", { "aria-current": x.id === f.id ? "true" : null, onclick: () => { FOCUS = x.id; setUrl("replaceState"); render(true); } }, h("b", {}, x.name), h("span", {}, x.mean == null ? "Not scored" : `${N.fmt(x.mean)} of 3, ${N.level(x.mean)}`)))),
        h("section", {}, h("h2", {}, f.name), h("p", { style: "margin:4px 0 14px;max-width:65ch" }, FW.field_explainers.functions[f.id]),
          h("div", { class: "chips", role: "group", "aria-label": "Priority" }, ["High", "Medium", "Low"].map((p) => h("button", { class: "chip", "aria-pressed": String(v.priority === p), disabled: p === "High" && highs >= FW.max_high, title: p === "High" && highs >= FW.max_high ? "Two functions are already high" : null, onclick: () => { v.priority = p; changed(); } }, `${p} priority`))),
          h("div", { class: "block" }, h("h2", {}, "Barriers"), h("p", { class: "quiet" }, "0 no barrier, 3 blocks progress"), FW.functions[f.id].questions.map((q, i) => h("div", { class: "q" }, h("p", {}, q), segment(q, (v.barriers || [])[i], (n) => { v.barriers = FW.functions[f.id].questions.map((_, k) => (v.barriers || [])[k] ?? 0); v.barriers[i] = n; changed(); })))),
          h("div", { class: "block" }, h("h2", {}, f.spread > 0.95 ? `The groups are ${f.spread.toFixed(1)} points apart` : f.groups.length > 1 ? "The groups broadly agree" : "Views of the groups"),
            f.groups.length ? h("div", { class: "dots" }, f.groups.map((g) => [h("span", {}, N.groupName(g.g)), h("span", { class: "track" }, h("i", { style: `left:${g.mean / 3 * 100}%` })), h("span", { class: "num quiet" }, `${N.fmt(g.mean)} of 3`)])) : h("p", { class: "quiet" }, "No group has scored this yet.")),
          h("div", { class: "block" }, h("h2", {}, "What this rests on"), v.notes ? h("p", { style: "max-width:65ch" }, N.clean(v.notes)) : "", h("ul", {}, (v.evidence || []).map((id) => { const e = (D.evidence || []).find((x) => x.id === id); return e ? h("li", { style: "padding:4px 0" }, e.url ? h("a", { href: e.url, target: "_blank", rel: "noopener" }, N.clean(e.title)) : N.clean(e.title)) : ""; }))),
          h("div", { class: "block" }, h("h2", {}, "Actions that work on it"), f.actions.length ? h("ul", {}, f.actions.map((a) => h("li", { style: "padding:4px 0" }, N.clean(a.name)))) : h("p", { class: "bad" }, "None yet."))))];
  }
  function actions() {
    const P = D.portfolio || [], sc = FW.scenarios[SHOCK], hit = (i) => sc && N.hit(i, SHOCK, sc), left = P.filter((i) => !hit(i)).length, bare = sc ? N.functions(D, FW).filter((f) => f.v.priority === "High" && f.actions.length && f.actions.every(hit)) : [];
    return [head("Actions", "The mix of actions, and what is left of it when something goes wrong.", h("a", { class: "btn", href: editor(2) }, "Edit in the full editor")),
      h("h3", {}, "What if"), h("div", { class: "chips", style: "margin:8px 0 14px" }, [["", { name: "Nothing happens" }], ...Object.entries(FW.scenarios)].map(([id, s]) => h("button", { class: "chip", "aria-pressed": String(SHOCK === id), onclick: () => { SHOCK = id; render(true); } }, s.name))),
      sc ? h("p", { style: "margin-bottom:14px;max-width:75ch" }, sc.description, " ", h("strong", {}, `${left} of ${P.length} actions hold.`), bare.length ? h("strong", { class: "bad" }, ` Nothing is left for ${bare.map((f) => f.name).join(" and ")}.`) : "") : "",
      P.length ? h("div", { class: "scroll" }, h("table", { class: "stack" }, h("thead", {}, h("tr", {}, ["Action", "Works on", "Owner", "Status"].map((x) => h("th", { scope: "col" }, x)))), h("tbody", {}, P.map((i) => h("tr", { class: hit(i) ? "off" : "" }, h("td", { style: "width:42%" }, h("strong", {}, N.clean(i.name)), h("span", { class: "quiet" }, `${i.element}, ${i.cell.toLowerCase()}`)),
        h("td", { "data-l": "Works on" }, (i.functions || []).map((f) => h("div", {}, FW.functions[f].name))), h("td", { "data-l": "Owner" }, N.clean(i.owner) || "No owner"), h("td", { "data-l": "Status" }, hit(i) ? "Weakened" : i.status === "existing" ? "Running" : "Proposed")))))) : h("p", { class: "quiet" }, "No actions yet.")];
  }
  function tipping() {
    const own = N.techs(D, T), t = own.find((x) => x.id === FOCUS) || own[0], place = D.meta.country;
    const pickList = h("details", { style: "margin-top:12px" }, h("summary", { style: "cursor:pointer;font-weight:600" }, "Choose technologies for this case"), h("div", { style: "padding:10px 0" }, T.technologies.map((x) => h("label", { style: "display:block;padding:4px 0" }, h("input", { type: "checkbox", checked: own.includes(x), onchange: (e) => { const ids = own.map((o) => o.id); D.tipping = { conditions: {}, ...D.tipping, technologies: e.target.checked ? [...ids, x.id] : ids.filter((i) => i !== x.id) }; changed(); } }), " ", x.name))));
    if (!t) return [head("Tipping points", "No technology is linked to this case yet."), pickList];
    const r = N.readiness(D, T, t.id), weak = N.weakest(r), s = N.series(T, t.id, place), o = TC.outlook(T.adoption.pace?.[t.id], s), setCond = (k, n) => { const c = { ...(D.tipping?.conditions || {}) }; c[t.id] = { ...c[t.id] }; if (n == null) delete c[t.id][k]; else c[t.id][k] = n; D.tipping = { technologies: own.map((o) => o.id), ...D.tipping, conditions: c }; changed(); };
    return [head("Tipping points", "A technology tips when each new user makes the next one more likely. Four tests show how close it is, six conditions show what to work on.", h("button", { class: "btn", onclick: () => summaryDoc(t, r) }, "Download summary (Word)")),
      h("div", { class: "chips" }, own.map((x) => h("button", { class: "chip", "aria-pressed": String(x === t), onclick: () => { FOCUS = x.id; setUrl("replaceState"); render(true); } }, x.name))), pickList,
      checkBlock(t, r),
      h("section", { class: "block" }, h("h2", {}, weak ? `The six conditions: ${weak.name.toLowerCase()} is the weakest link` : "The six conditions"),
        h("p", { class: "quiet", style: "max-width:75ch" }, "Values marked “from the diagnosis” are worked out from the barrier scores: 3 minus the average barrier. Score a condition yourself to replace it. The link between conditions and functions is a proposal and needs JRC and TEC review."),
        r.map((c) => h("div", { class: "cond" }, h("div", {}, h("h3", {}, c.name), h("p", {}, c.question)), h("div", {}, h("span", { class: "state " + (c.score == null ? "" : c.score >= 2 ? "good" : c.score >= 1 ? "warn" : "miss") }, N.ready(c.score)), h("p", { class: "why" }, c.score == null ? "" : c.derived ? `${N.fmt(c.score)} of 3, from the diagnosis` : `${c.score} of 3, your score`), h("div", { style: "margin-top:6px" }, segment(`${c.name}: 0 missing, 3 in place`, c.derived ? null : c.score, (n) => setCond(c.key, n), false)), c.derived ? "" : h("button", { class: "link", style: "font-size:13px;margin-top:6px", onclick: () => setCond(c.key, null) }, "Use the diagnosis")),
          h("div", {}, c.actions.length ? h("ul", {}, c.actions.map((a) => h("li", {}, N.short(a.name, 70)))) : h("p", { class: "bad" }, "No action works on this."))))),
      t.finance ? bankBlock(t) : "",
      h("section", { class: "block" }, h("h2", {}, `Uptake in ${place}`), s.length ? [N.uptake(T, (o ? [place] : Object.keys(T.adoption.series[t.id])).map((c) => ({ name: c, points: N.series(T, t.id, c), strong: c === place })), { path: o, label: `${t.measure} in ${place}${o ? ", with the pace of other countries to 2045" : ""}` }), paceNote(t, o, place), N.source(T, t.id)] : h("div", { class: "nodata" }, h("h3", {}, t.data === "held" ? "Data exists, not shown here" : "No sourced series yet"), h("p", {}, t.data_note || `What to measure: ${t.measure.toLowerCase()}. Once a national series is added, the curve appears here.`)))];
  }
  // ---- tipping check and bank calculation, the same rules for every technology ----
  const MARK = { pass: ["good", "Yes"], part: ["warn", "Partly"], fail: ["miss", "No"], open: ["", "Open"] };
  const eur = (x) => (x < 0 ? "-" : "") + "EUR " + Math.abs(Math.round(x)).toLocaleString("en-GB");
  const FIELDS = [["Vehicle", [["ev", "Price, electric (EUR)"], ["ice", "Price, petrol or diesel (EUR)"], ["charger", "Charger per vehicle (EUR)"], ["grant", "Grant per vehicle (EUR)"], ["life", "Years in use"], ["residual", "Resale value (% of price)"], ["battery", "New battery at half-life (EUR)"]]],
    ["Use and energy", [["km", "Kilometres a year"], ["kwh", "Power use (kWh per 100 km)"], ["tariff", "Power price (EUR per kWh)"], ["litre", "Fuel use (litres per 100 km)"], ["fuel", "Fuel price (EUR per litre)"], ["evm", "Maintenance, electric (EUR per km)"], ["icem", "Maintenance, fuel (EUR per km)"]]],
    ["Finance", [["rate", "Expected return (% a year)"], ["loan", "Share paid by loan (%)"], ["interest", "Loan interest (% a year)"], ["tenor", "Loan term (years)"], ["cover", "Savings the bank wants per EUR of loan payment"], ["fall", "Electric price fall (% a year)"]]]];
  const money = (t) => (t.finance ? D.tipping?.finance?.[t.id] || { preset: t.finance[0], values: T.vehicles[t.finance[0]].values } : null);
  const setMoney = (t, m) => { D.tipping = { technologies: N.techs(D, T).map((x) => x.id), conditions: {}, ...D.tipping, finance: { ...D.tipping?.finance, [t.id]: m } }; changed(); };
  const checkOf = (t, r) => TC.check({ conditions: r, points: N.series(T, t.id, D.meta.country), values: money(t)?.values || null });
  function checkBlock(t, r) {
    const k = checkOf(t, r);
    return h("section", { class: "block" }, h("h2", {}, `${t.name}: ${N.lower(k.verdict)}`), h("p", { class: "quiet", style: "max-width:75ch" }, "Four tests, the same for every technology. The tests and their limits are a working version and need expert review.", k.bank ? " The two cost tests use example values until you enter local ones." : ""),
      h("ul", { class: "tests" }, k.tests.map((x) => h("li", {}, h("span", { class: "state " + MARK[x.state][0] }, MARK[x.state][1]), h("b", {}, x.name), h("span", {}, x.why)))));
  }
  function bankBlock(t) {
    const m = money(t), v = m.values, b = TC.bank(v), g = TC.grantNeeded(v), year = new Date().getFullYear() + 1, p = TC.parity(v, year), own = D.tipping?.finance?.[t.id];
    const field = ([k, label]) => h("label", {}, label, h("input", { type: "number", step: "any", min: TC.LIMITS[k]?.[0] ?? 0, max: TC.LIMITS[k]?.[1], value: v[k], onchange: (e) => { const x = e.target.valueAsNumber, [lo, hi] = TC.LIMITS[k] || [0, 1e9]; if (!Number.isFinite(x) || x < lo || x > hi) { toast(`${label}: enter ${lo} to ${hi}`); e.target.value = v[k]; return; } setMoney(t, { preset: m.preset, values: { ...v, [k]: ["life", "tenor"].includes(k) ? Math.round(x) : x } }); } }));
    const row = (name, value, need, ok) => h("tr", {}, h("td", {}, name), h("td", { class: "n" }, h("strong", {}, value)), h("td", {}, h("span", { class: "state " + (ok == null ? "" : ok ? "good" : "miss") }, need)));
    return h("section", { class: "block" }, h("h2", {}, `Would a bank finance it? ${TC.rating(b)}`), h("p", { class: "quiet", style: "max-width:75ch" }, "Compares one electric vehicle with the fuel vehicle it replaces. ", g === 0 ? "No grant is needed." : g === null ? "A grant alone does not solve it, the running costs have to change." : `A grant of about ${eur(g)} per vehicle would make it bankable.`),
      h("div", { class: "chips", style: "margin-top:12px" }, t.finance.map((id) => h("button", { class: "chip", "aria-pressed": String(m.preset === id), onclick: () => setMoney(t, { preset: id, values: { ...T.vehicles[id].values } }) }, T.vehicles[id].name))),
      h("div", { class: "bank" }, h("div", {}, h("p", { class: "quiet" }, h("strong", {}, own ? "Your values. " : "Example values. "), own ? "" : "Replace them with local quotes."), FIELDS.map(([name, f]) => h("details", { "data-k": name, open: OPEN.has(name), ontoggle: (e) => { if (e.target.open) OPEN.add(name); else OPEN.delete(name); } }, h("summary", {}, name), f.map(field)))),
        h("div", {}, h("table", {}, h("tbody", {}, row("Value over its life", eur(b.npv), "needs 0 or more", b.ok.value), row("Money back after", b.payback === null ? "never" : `${b.payback.toFixed(1)} years`, `loan runs ${v.tenor} years`, b.ok.payback), row("Savings per EUR of loan payment", b.cover === null ? "no loan" : b.cover.toFixed(2), `bank wants ${v.cover}`, b.ok.cover),
          row("Extra cost to buy", eur(b.extra), `${eur(b.save)} saved a year`), row("Pays off without support", p === null ? "not in 25 years" : p <= year ? "already" : `from ${p}`, `if electric prices fall ${v.fall}% a year`))),
          h("h3", { style: "margin-top:22px" }, "If things get worse"), h("table", {}, h("tbody", {}, TC.shocks(v).map((x) => h("tr", {}, h("td", {}, x.name), h("td", { class: "n" }, eur(x.npv)), h("td", {}, x.rating))))))));
  }
  function paceNote(t, o, place) {
    const p = T.adoption.pace?.[t.id], q = p?.backtest, back = p?.setbacks.find((x) => x.level === 10);
    return o ? h("p", { style: "max-width:75ch;margin-top:10px" }, h("strong", {}, `At the pace of other countries, half of new cars in ${place} would be electric ${TC.range(o)}. `), `The shaded range is the middle half of all yearly steps seen in ${p.countries} countries from a similar share. Tested on ${q.countries} countries from 5%, ${q.inside} were inside the range three years later, so read it as a rough guide. ${back.fell_back} of ${back.countries} countries that passed 10% fell back within two years.`) : "";
  }
  function summaryDoc(t, r) {
    const place = N.place({ ...D, country: D.meta.country }), k = checkOf(t, r), m = money(t), o = TC.outlook(T.adoption.pace?.[t.id], N.series(T, t.id, D.meta.country)), src = T.adoption.sources[t.id], H = (x) => docxPara(x, { style: "Heading1" });
    const gaps = r.filter((c) => c.score != null && c.score < 2);
    downloadDocx(`${PID}-${t.id}-tipping-check.docx`, `${t.name} in ${place}: tipping check`, "Draft for discussion. Scores and cost values are examples until local figures replace them.", "Built with the NSI Accelerator prototype.",
      H(k.verdict) + docxTable(["Test", "Result", "Reason"], k.tests.map((x) => [x.name, MARK[x.state][1], x.why])) + (o ? docxPara(`At the pace of other countries, half of new cars would be electric ${TC.range(o)}. This is a rough guide, not a forecast.`) : "")
      + H("What to work on") + docxTable(["Condition", "Status", "Planned actions"], gaps.map((c) => [c.name, `${N.ready(c.score)} (${N.fmt(c.score)} of 3)`, c.actions.map((a) => N.clean(a.name)).join("\n") || "None"]))
      + (m ? H(`Bank view: ${T.vehicles[m.preset].name}`) + docxPara(`${TC.rating(k.bank)}. Value over its life: ${eur(k.bank.npv)}.`) + docxTable(["Input", "Value"], FIELDS.flatMap(([, f]) => f.map(([id, l]) => [l, m.values[id]]))) : "")
      + H("Sources") + (src ? docxPara(`${src.source}: ${src.url}`) : "") + T.references.map((x) => docxPara(`${x.title}: ${x.url}`)).join(""));
    toast("Summary downloaded");
  }
  function pathway() {
    const W = D.pathways || [], find = (id) => (D.portfolio || []).find((i) => i.id === id);
    return [head("Pathway", "The actions in the order they build on each other.", h("a", { class: "btn", href: editor(3) }, "Edit in the full editor")),
      W.length ? W.map((p) => h("section", { style: "margin-bottom:36px" }, h("h2", { style: "margin-bottom:14px" }, N.clean(p.name)), h("ol", { class: "path" }, (p.phases || []).map((ph) => h("li", {}, h("h3", {}, N.clean(ph.name)), h("ul", {}, (ph.items || []).map((i) => h("li", {}, N.clean(find(i)?.name || i))))))))) : h("p", { class: "quiet" }, "No pathway yet. It is built in Workshop 2."),
      (D.foresight || []).length ? h("section", { class: "block" }, h("h2", {}, "What could change the plan"), h("table", { class: "stack" }, h("tbody", {}, D.foresight.map((f) => h("tr", {}, h("td", { class: "num", style: "width:80px" }, h("strong", {}, f.horizon)), h("td", {}, N.clean(f.signal)), h("td", {}, N.clean(f.implication))))))) : ""];
  }
  function outputs() {
    const x = (k) => `/api/projects/${PID}/export/${k}`, row = (name, text, ...links) => h("div", {}, h("p", {}, h("strong", {}, name), h("br", { html: 1 }), h("span", { class: "quiet" }, text)), h("p", {}, links.map(([l, k]) => h("a", { class: "btn", href: x(k), download: true }, l))));
    return [head("Outputs", "Drafts for review. The NDE checks and signs outside this tool.", h("a", { class: "btn", href: editor(6) }, "Edit the CTCN draft")),
      h("div", { class: "out" }, row("CTCN request draft", "The Annex 3 fields, filled from the case", ["Word", "ctcn.docx"], ["Text", "ctcn.md"]), row("Country report", "Diagnosis, actions and pathway in one document", ["Web page", "report.html"], ["Text", "report.md"]), row("Catalyst plan", "Input for the JRC workshops", ["Assessment", "catalyst-i.md"], ["Stress test", "catalyst-ii.md"]), row("Data", "For your own analysis", ["Actions CSV", "csv"], ["Functions CSV", "functions.csv"], ["Full case JSON", "json"]))];
  }
  function render(keep) {
    const inCase = VIEWS.some(([v]) => v === VIEW), y = scrollY, active = document.activeElement, box = active?.closest?.("#main"), idx = keep && box ? [...box.querySelectorAll("button,input,select")].indexOf(active) : -1;
    const view = (new Map(Object.entries({ technologies, overview, evidence, diagnosis, actions, tipping, pathway, outputs })).get(VIEW) || cases)();
    const count = { evidence: (D?.evidence || []).length, actions: (D?.portfolio || []).length, tipping: D ? N.techs(D, T).length : 0 };
    $("#app").replaceChildren(
      h("header", { class: "top" }, h("div", { class: "top-in" }, h("button", { class: "brand", onclick: () => go("cases") }, "NSI Accelerator"), h("nav", { "aria-label": "Main" }, h("button", { "aria-current": VIEW !== "technologies" ? "page" : null, onclick: () => go("cases") }, "Cases"), h("button", { "aria-current": VIEW === "technologies" ? "page" : null, onclick: () => go("technologies") }, "Technologies")),
        h("div", { class: "right" }, inCase ? [h("span", { id: "save" }, SAVE), h("select", { "aria-label": "Switch case", onchange: (e) => go(VIEW, { pid: e.target.value }) }, LIST.map((p) => h("option", { value: p.id, selected: p.id === PID }, `${N.place(p)}: ${sectorName(p.sector)}`)))] : h("span", {}, "Unofficial prototype of UNFCCC TEC, EC JRC and NDE Germany")))),
      (inCase ? D.meta.illustrative : VIEW === "cases" && LIST.every((p) => p.illustrative)) ? h("div", { class: "example" }, h("strong", {}, "Example data. "), "Scores and actions are illustrations, not positions of a government or partner.") : "",
      inCase ? h("div", { class: "shell" }, h("aside", { class: "rail" }, h("div", { class: "who" }, h("strong", {}, N.place({ ...D, country: D.meta.country })), h("span", {}, sectorName(D.meta.sector))), h("ul", {}, VIEWS.map(([v, n]) => h("li", {}, h("button", { "aria-current": v === VIEW ? "page" : null, onclick: () => go(v) }, n, count[v] ? h("small", {}, count[v]) : "")))), h("a", { href: editor(0) }, "Open the full editor")), h("main", { id: "main", tabindex: -1 }, view)) : h("main", { id: "main", tabindex: -1, class: "wide" }, view));
    document.title = (inCase ? `${VIEWS.find(([v]) => v === VIEW)[1]}, ${N.place({ ...D, country: D.meta.country })}` : VIEW === "cases" ? "Cases" : "Technologies") + " | NSI Accelerator";
    document.querySelectorAll(".rail [aria-current], .list [aria-current]").forEach((e) => { const box = e.closest("ul, .list"); if (box.scrollWidth > box.clientWidth) box.scrollLeft = e.offsetLeft - box.offsetLeft - 18; });
    if (keep) { scrollTo(0, y); if (idx >= 0) $("#main").querySelectorAll("button,input,select")[idx]?.focus({ preventScroll: true }); }
  }
  async function start() {
    try {
      [FW, T, LIST] = await Promise.all([N.api("GET", "/api/framework"), N.api("GET", "/api/technologies"), N.api("GET", "/api/projects")]);
      await Promise.all(LIST.map(async (p) => { DOCS.set(p.id, await N.load(p.id)); }));
      addEventListener("popstate", fromHash); await fromHash();
    } catch (e) { $("#app").replaceChildren(h("main", { id: "main", class: "wide" }, h("h1", {}, "The workbench could not load"), h("p", {}, `${e.message}. Reload the page. If it stays like this, open the full editor.`), h("p", {}, h("a", { href: "/editor" }, "Open the full editor")))); }
  }
  start();
})();
