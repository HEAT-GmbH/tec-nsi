// Shared by every view of the workbench: DOM helper, API with browser fallback, calculations and charts. No build step.
"use strict";
const N = {};
N.h = (tag, attrs, ...kids) => {
  const svg = ["svg", "path", "line", "text", "circle", "rect", "g", "title"].includes(tag) && !(attrs && attrs.html);
  const el = svg ? document.createElementNS("http://www.w3.org/2000/svg", tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "html") continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (v === true) el.setAttribute(k, "");
    else if (v !== false && v != null) el.setAttribute(k, v);
  }
  for (const c of kids.flat(Infinity)) if (c != null && c !== false && c !== "") el.append(c.nodeType ? c : String(c));
  return el;
};
N.api = async (method, path, body) => {
  if (window.NSI_OFFLINE) return window.NSI_OFFLINE(method, path, body);
  const r = await fetch(path, { method, headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  const data = await r.json();
  if (!r.ok) throw Object.assign(new Error(data.error || r.statusText), { errors: data.errors || [], status: r.status });
  return data;
};
// Same browser session key as the full editor, so both screens show the same working copy.
N.sessionKey = (id) => `nsi-session-v1:${id}`;
N.load = async (id) => {
  const server = await N.api("GET", `/api/projects/${id}`);
  try {
    const local = JSON.parse(localStorage.getItem(N.sessionKey(id)) || "null");
    if (local && local.doc && (local.doc.meta?.version || 1) >= (server.meta?.version || 1)) return local.doc;
  } catch (e) { /* private mode: server copy is used */ }
  return server;
};
N.save = async (id, doc) => {
  const keep = () => { try { localStorage.setItem(N.sessionKey(id), JSON.stringify({ saved_at: new Date().toISOString(), doc })); } catch (e) { /* not remembered */ } };
  keep();
  const saved = await N.api("PUT", `/api/projects/${id}`, doc);
  doc.meta = saved.meta;
  keep();
};
// ---- text ----
// Seed texts repeat "Example data:" in every field. The page says it once, so rows stay readable.
N.clean = (s) => String(s ?? "").replace(/^Example data( context| methodology)?: ?/i, "").replace(/^Test hypothesis: ?/i, "").replace(/^./, (c) => c.toUpperCase());
N.lower = (s) => s.replace(/^./, (c) => c.toLowerCase());
N.words = (s) => s.split(" ").map((w) => (w.length > 1 && w === w.toUpperCase() ? w : w.toLowerCase())).join(" ");
N.short = (s, n) => { s = N.clean(s); if (s.length <= n) return s; const cut = s.slice(0, n); return cut.slice(0, cut.lastIndexOf(" ")).replace(/[,;:]$/, "") + "…"; };
N.place = (p) => (p.geo_name ? `${p.geo_name}, ${p.country}` : p.country);
N.GROUPS = { government: "Government", industry: "Industry", academia: "Academia", civil_society: "Civil society" };
N.groupName = (g) => N.GROUPS[g] || g.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
// ---- numbers ----
N.mean = (a) => (a && a.length ? a.reduce((x, y) => x + y, 0) / a.length : null);
N.fmt = (x) => (x == null ? "not scored" : (Math.round(x * 10) / 10).toFixed(1));
N.level = (x) => (x == null ? "not scored" : x >= 2 ? "strong barrier" : x >= 1 ? "some friction" : "working");
N.functions = (d, FW) => Object.keys(FW.functions).map((id) => {
  const v = d.functions[id];
  const groups = Object.entries(v.group_scores || {}).map(([g, s]) => ({ g, mean: N.mean(s.barriers), priority: s.priority })).filter((x) => x.mean != null);
  const vals = groups.map((x) => x.mean);
  return { id, name: FW.functions[id].name, v, mean: N.mean(v.barriers), groups, spread: vals.length > 1 ? Math.max(...vals) - Math.min(...vals) : 0,
    actions: (d.portfolio || []).filter((i) => (i.functions || []).includes(id)) };
});
N.bottlenecks = (d, FW) => N.functions(d, FW).filter((f) => f.mean != null).sort((a, b) => (b.v.priority === "High") - (a.v.priority === "High") || b.mean - a.mean).slice(0, 2);
N.stage = (T, share) => (share == null ? null : T.stages.find((s) => share < s.below));
N.series = (T, tech, country) => (T.adoption.series[tech] || {})[country] || [];
N.techs = (d, T) => { const own = d.tipping?.technologies; return (own && own.length ? own : T.technologies.filter((t) => t.sectors.includes(d.meta.sector)).map((t) => t.id)).map((id) => T.technologies.find((t) => t.id === id)).filter(Boolean); };
N.readiness = (d, T, tech) => Object.entries(T.conditions).map(([key, c]) => {
  const means = c.functions.map((f) => N.mean(d.functions[f].barriers)).filter((x) => x != null);
  const derived = means.length ? Math.round((3 - N.mean(means)) * 10) / 10 : null, own = d.tipping?.conditions?.[tech]?.[key];
  return { key, ...c, derived: own == null, score: own ?? derived, actions: (d.portfolio || []).filter((i) => (i.functions || []).some((f) => c.functions.includes(f))) };
});
N.ready = (x) => (x == null ? "Not scored" : x >= 2 ? "In place" : x >= 1 ? "Partly there" : "Missing");
N.weakest = (r) => r.filter((c) => c.score != null).sort((a, b) => a.score - b.score || a.actions.length - b.actions.length)[0];
N.hit = (item, id, sc) => (item.shocks || []).includes(id) || sc.elements.includes(item.element) || sc.cells.includes(item.cell);
// ---- charts ----
// Observed uptake as solid lines, broken where years are missing. path adds the pace of other countries as a shaded range. lines: [{name, points, strong}]
N.uptake = (T, lines, { w = innerWidth < 720 ? 440 : 760, h = innerWidth < 720 ? 300 : 340, unit = "%", max, year, onpick, label, path } = {}) => {
  if (path) max = 100;
  const all = [...lines.flatMap((l) => l.points), ...(path ? path.mid : [])], top = max || Math.max(20, Math.ceil(Math.max(...all.map((p) => p[1])) / 10) * 10 + 2);
  const x0 = Math.min(...all.map((p) => p[0])), x1 = Math.max(...all.map((p) => p[0])), L = 40, R = w < 500 ? 160 : 172, U = 16, B = 30;
  const X = (y) => L + (y - x0) / (x1 - x0) * (w - L - R), Y = (v) => h - B - v / top * (h - U - B);
  const ends = lines.map((l) => { const p = l.points.filter((q) => !year || q[0] <= year).pop(); return { l, p, y: p ? Y(p[1]) : 0 }; }).filter((e) => e.p).sort((a, b) => a.y - b.y);
  for (let i = 1; i < ends.length; i++) ends[i].ty = Math.max(ends[i].y, (ends[i - 1].ty ?? ends[i - 1].y) + 17);
  // Labels stay above the axis: push them back up from the bottom.
  for (let i = ends.length - 1; i >= 0; i--) ends[i].ty = Math.min(ends[i].ty ?? ends[i].y, i === ends.length - 1 ? Y(0) - 4 : ends[i + 1].ty - 15);
  const cuts = T.stages.slice(0, -1).filter((s) => s.below > 1 && s.below < top);
  return N.h("svg", { viewBox: `0 0 ${w} ${h}`, class: "uptake", role: "img", "aria-label": label || "Observed uptake per year" },
    cuts.map((s, i) => N.h("g", {}, N.h("line", { x1: L, x2: w - R, y1: Y(s.below), y2: Y(s.below), class: "cut" }),
      N.h("text", { x: L + 6, y: Y(s.below) - 5, class: "cutlabel" }, `${T.stages[T.stages.indexOf(s) + 1].name} from ${s.below}${unit}`))),
    N.h("line", { x1: L, x2: w - R, y1: Y(0), y2: Y(0), class: "axis" }),
    (top > 60 ? [0, 25, 50, 75, 100] : [0, top > 30 ? 20 : 10, ...(top > 42 ? [40] : [])]).map((v) => N.h("text", { x: L - 8, y: Y(v) + 4, class: "tick end" }, v + unit)),
    [x0, ...(path ? [2020, 2030, 2040] : [2015, 2020]).filter((y) => y > x0 + 2 && y < x1 - 1), x1].map((y) => N.h("text", { x: X(y), y: h - 8, class: "tick mid" }, y)),
    path ? [N.h("path", { class: "pace", d: path.fast.map((q, i) => (i ? "L" : "M") + X(q[0]).toFixed(1) + " " + Y(q[1]).toFixed(1)).join("") + [...path.slow].reverse().map((q) => "L" + X(q[0]).toFixed(1) + " " + Y(q[1]).toFixed(1)).join("") + "Z" }),
      N.h("path", { class: "mid-path", d: path.mid.map((q, i) => (i ? "L" : "M") + X(q[0]).toFixed(1) + " " + Y(q[1]).toFixed(1)).join("") })] : "",
    ends.map(({ l, p, y, ty }) => { const pts = l.points.filter((q) => q[0] <= (year || 9999));
      return N.h("g", { class: "series" + (l.strong ? " strong" : ""), ...(onpick ? { onclick: () => onpick(l.name), style: "cursor:pointer" } : {}) },
        N.h("title", {}, `${l.name}: ${p[1]}${unit} in ${p[0]}`),
        N.h("path", { d: pts.map((q, i) => (i && q[0] - pts[i - 1][0] === 1 ? "L" : "M") + X(q[0]).toFixed(1) + " " + Y(q[1]).toFixed(1)).join("") }),
        N.h("circle", { cx: X(p[0]), cy: y, r: l.strong ? 5.5 : 3.5 }),
        N.h("text", { x: X(p[0]) + 10, y: path ? y - 14 : ty + 4 }, `${l.name} ${p[1].toFixed(1)}${unit}`)); }));
};
N.source = (T, tech) => { const s = T.adoption.sources[tech]; return N.h("p", { class: "source" }, "Source: ", N.h("a", { href: s.url, target: "_blank", rel: "noopener" }, s.source), `. Opened ${s.accessed}. Solid lines are observed shares.`); };
