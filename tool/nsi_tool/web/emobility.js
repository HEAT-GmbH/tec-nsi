// E-mobility case: market path, tipping check, bankability and an automatic note. Deterministic, no AI, no server.
"use strict";
const EM = (() => {
  const D = typeof EMOB_DATA !== "undefined" ? EMOB_DATA : require("./emobility-data.js");
  const logit = (s) => Math.log(s / (100 - s)), expit = (x) => 100 / (1 + Math.exp(-x));

  // ---- calculation ----
  const PRESETS = {
    shuttle: { name: "Tourist shuttle (minibus)", ev: 75000, ice: 48000, charger: 5000, grant: 0, km: 45000, kwh: 30, tariff: 0.15, litre: 10, fuel: 1.5, evm: 0.05, icem: 0.08, life: 8, residual: 15, battery: 0, rate: 10, loan: 70, interest: 9, tenor: 5, cover: 1.3, fall: 4 },
    taxi: { name: "Taxi or hire car", ev: 30000, ice: 22000, charger: 1500, grant: 0, km: 50000, kwh: 17, tariff: 0.15, litre: 7, fuel: 1.5, evm: 0.03, icem: 0.05, life: 7, residual: 15, battery: 0, rate: 10, loan: 70, interest: 9, tenor: 5, cover: 1.3, fall: 4 },
    bus: { name: "City bus", ev: 350000, ice: 200000, charger: 40000, grant: 0, km: 60000, kwh: 120, tariff: 0.15, litre: 35, fuel: 1.5, evm: 0.3, icem: 0.4, life: 12, residual: 5, battery: 0, rate: 10, loan: 70, interest: 9, tenor: 8, cover: 1.3, fall: 4 },
  };
  const annuity = (r, n) => (r === 0 ? n : (1 - (1 + r) ** -n) / r);
  function flows(v) {
    const extra = v.ev + v.charger - v.ice - v.grant;
    const save = v.km * (v.litre * v.fuel - v.kwh * v.tariff) / 100 + v.km * (v.icem - v.evm);
    const n = Math.max(1, Math.round(v.life)), f = [-extra];
    for (let y = 1; y <= n; y++) f.push(save - (y === Math.ceil(n / 2) ? v.battery : 0) + (y === n ? (v.ev - v.ice) * v.residual / 100 : 0));
    return { extra, save, f };
  }
  function bank(v) {
    const { extra, save, f } = flows(v), r = v.rate / 100;
    const npv = f.reduce((a, x, y) => a + x / (1 + r) ** y, 0);
    let cum = 0, payback = extra <= 0 ? 0 : null;
    const cumulative = f.map((x, y) => {
      const before = cum; cum += x;
      if (payback === null && cum >= 0) payback = y - 1 + -before / x;
      return cum;
    });
    if (payback !== null && cumulative.at(-1) < 0) payback = null;
    let irr = null;
    if (extra > 0 && f.reduce((a, b) => a + b, 0) > 0) {
      let lo = 0, hi = 10;
      for (let i = 0; i < 80; i++) { const m = (lo + hi) / 2; f.reduce((a, x, y) => a + x / (1 + m) ** y, 0) > 0 ? lo = m : hi = m; }
      irr = 100 * lo;
    }
    const loan = Math.max(0, extra) * v.loan / 100, service = loan ? loan / annuity(v.interest / 100, Math.max(1, v.tenor)) : 0;
    const cover = service ? save / service : null;
    return { extra, save, npv, irr, payback, cover, cumulative,
      ok: { value: npv >= 0, cover: cover === null ? save > 0 : cover >= v.cover, payback: payback !== null && payback <= v.tenor } };
  }
  const passes = (b) => b.ok.value && b.ok.cover && b.ok.payback;
  const rating = (b) => passes(b) ? "Bankable on these inputs" : b.ok.value ? "Pays off, but not yet bankable" : "Needs support";
  function grantNeeded(v) {
    const base = { ...v, grant: 0 };
    if (passes(bank(base))) return 0;
    let hi = Math.max(0, base.ev + base.charger - base.ice);
    if (!passes(bank({ ...base, grant: hi }))) return null;
    let lo = 0;
    for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; passes(bank({ ...base, grant: m })) ? hi = m : lo = m; }
    return Math.ceil(hi / 100) * 100;
  }
  // Year in which owning the electric vehicle becomes cheaper without support, if its price keeps falling.
  function parity(v, start = 2027) {
    for (let y = 0; y <= 25; y++) if (bank({ ...v, grant: 0, ev: v.ev * (1 - v.fall / 100) ** y }).npv >= 0) return start + y;
    return null;
  }
  const SHOCKS = [["Fuel 20% cheaper", (v) => ({ ...v, fuel: v.fuel * 0.8 })], ["Electricity 20% dearer", (v) => ({ ...v, tariff: v.tariff * 1.2 })],
    ["20% fewer kilometres", (v) => ({ ...v, km: v.km * 0.8 })], ["Electric vehicle 10% dearer", (v) => ({ ...v, ev: v.ev * 1.1 })]];
  const shocks = (v) => SHOCKS.map(([name, f]) => { const b = bank(f(v)); return { name, npv: b.npv, rating: rating(b), ok: b.ok.value }; });

  const band = (s) => D.bands.find((b) => s < b.to) || D.bands.at(-1);
  function project(share, year, pace, years = 20) {
    const out = [[year, share]];
    for (let i = 1; i <= years; i++) { share = expit(logit(share) + band(share)[pace]); out.push([year + i, share]); }
    return out;
  }
  const reach = (path, level) => {
    if (path[0][1] >= level) return path[0][0];
    const i = path.findIndex((p) => p[1] >= level);
    return i < 0 ? null : path[i - 1][0] + (level - path[i - 1][1]) / (path[i][1] - path[i - 1][1]);
  };

  // Six conditions after Lenton et al.; 0 = works well, 3 = blocks the change (same scale as the seven functions).
  const CONDITIONS = [
    ["performance", "Vehicles fit the job", "Range, size, service and spare parts match local use.", "F2"],
    ["charging", "Charging is easy to reach", "Depot, home and public charging work, and the grid can carry it.", "F5"],
    ["finance", "Loans and leases are available", "Banks lend for electric vehicles on terms like those for other vehicles.", "F5"],
    ["trust", "Buyers want it and know it", "Operators and drivers trust the technology and know the real costs.", "F6"],
    ["skills", "People can run and repair it", "Workshops, drivers, planners and emergency services are trained.", "F1"],
    ["policy", "Policy is steady", "Taxes, tariffs and rules are clear for years, not changed at short notice.", "F4"],
  ];
  function check(c) {
    const pts = c.points || [], b = bank(c.v), bare = { ...c.v, grant: 0 };
    const scores = CONDITIONS.map(([k]) => c.scores[k]).filter((x) => x != null), tests = [];
    tests.push({ id: "cost", name: "Cheaper to own with today's support", state: b.npv >= 0 ? "pass" : "fail",
      why: b.npv >= 0 ? "Savings pay back the higher price over the life of the vehicle." : "Savings do not pay back the higher price yet." });
    let m = "open", why = "Two years of registration data are missing.";
    if (pts.length >= 3) {
      const g = [pts.at(-1)[1] / pts.at(-2)[1], pts.at(-2)[1] / pts.at(-3)[1]], up = g.filter((x) => x >= 1.1).length;
      m = up === 2 && pts.at(-1)[1] >= 2 ? "pass" : up ? "part" : "fail";
      why = `12-month share: ${pts.slice(-3).map((p) => fmt(p[1]) + "%").join(", then ")}.` + (up === 2 && pts.at(-1)[1] < 2 ? " Below 2% the growth is still too small to count." : "");
    }
    tests.push({ id: "growth", name: "Growth in two years running", state: m, why });
    const worst = CONDITIONS.filter(([k]) => c.scores[k] === 3), mean = scores.reduce((a, x) => a + x, 0) / (scores.length || 1);
    const all = scores.length === CONDITIONS.length;
    tests.push({ id: "conditions", name: "Conditions are in place", state: worst.length ? "fail" : !all ? "open" : mean <= 1 ? "pass" : "part",
      why: worst.length ? "Blocked by: " + worst.map((x) => x[1].toLowerCase()).join(", ") + "." : !all ? `${scores.length} of 6 conditions scored.` : `Mean barrier ${fmt(mean)} on a scale of 0 to 3; 1 or less is needed.` });
    const alone = bank(bare).npv >= 0, shock = bank({ ...bare, fuel: bare.fuel * 0.8 }).npv >= 0;
    tests.push({ id: "alone", name: "Carries itself without support", state: alone && shock ? "pass" : alone ? "part" : "fail",
      why: alone && shock ? "Still cheaper with no grant and 20% cheaper fuel." : alone ? "Cheaper with no grant, but not if fuel gets 20% cheaper." : "Without a grant the electric vehicle costs more." });
    const s = Object.fromEntries(tests.map((t) => [t.id, t.state])), open = tests.filter((t) => t.state === "open");
    const verdict = open.length ? "Cannot be judged yet" : Object.values(s).every((x) => x === "pass") ? "Tipping point probably passed"
      : s.cost === "pass" && s.growth === "pass" && s.conditions !== "fail" ? "Close to the tipping point" : "Not at the tipping point yet";
    return { tests, verdict, open, b };
  }
  const fmt = (x) => (x < 1 ? x.toFixed(2) : x < 10 ? x.toFixed(1) : Math.round(x).toString());
  const money = (x) => (x < 0 ? "-" : "") + "EUR " + Math.abs(Math.round(x)).toLocaleString("en-GB");

  // ---- state: one entry per country, kept in this browser ----
  const COUNTRIES = ["South Africa", "Montenegro", "Chile", "Uruguay", "Thailand", ...Object.keys(D.series).filter((c) => !["South Africa", "Chile", "Uruguay", "Thailand"].includes(c))];
  const KEY = "nsi-emobility-v1";
  let state = { country: "South Africa", by: {} };
  try { state = { ...state, ...JSON.parse(localStorage.getItem(KEY) || "{}") }; } catch (e) { /* storage off or damaged: start fresh */ }
  if (!COUNTRIES.includes(state.country)) state.country = "South Africa";
  const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* not remembered */ } };
  const fresh = (c) => ({ preset: "shuttle", v: { ...PRESETS.shuttle }, share: null, example: c === "South Africa",
    scores: c === "South Africa" ? { performance: 1, charging: 2, finance: 2, trust: 1, skills: 2, policy: 2 } : {} });
  const mine = () => (state.by[state.country] ||= fresh(state.country));
  function current() {
    const m = mine(), s = D.series[state.country];
    return { ...m, country: state.country, source: s?.source, last: s?.last, points: s ? s.points : m.share ? [[2026.9, m.share]] : [], since5: s?.since5 || [] };
  }
  function outlook(c) {
    const p = c.points.at(-1);
    if (!p || p[1] <= 0) return null;
    return Object.fromEntries(["slow", "mid", "fast"].map((k) => [k, project(p[1], p[0], k)]));
  }
  const when = (o, level = 50) => {
    const y = ["fast", "mid", "slow"].map((k) => reach(o[k], level)).map((x) => (x === null ? null : Math.floor(x)));
    return { fast: y[0], mid: y[1], slow: y[2] };
  };
  const range = (w) => w.fast === null ? "after 2045" : w.slow === null ? `${w.fast} at the earliest` : w.fast === w.slow ? String(w.fast) : `${w.fast} to ${w.slow}`;

  function note(c) {
    const o = outlook(c), k = check(c), g = grantNeeded(c.v), p = parity(c.v), pts = c.points;
    const gaps = CONDITIONS.filter(([id]) => c.scores[id] >= 2);
    const out = [];
    out.push(["Where the market stands", !pts.length ? `The electric share of new cars in ${c.country} is not on file. It has to be added before a path can be drawn.`
      : `In ${c.country}, battery-electric vehicles made up ${fmt(pts.at(-1)[1])}% of new registrations over the last 12 months on file${c.last ? ` (to ${c.last}, source: ${c.source})` : " (your input)"}.`
        + (pts.at(-1)[1] >= 50 ? " Electric is already the majority." : ` At the pace other countries had from a similar share, electric becomes the majority ${(range(when(o)).startsWith("after") ? "" : "in ") + range(when(o))}.`)]);
    out.push(["Tipping check", `${k.verdict}. ` + k.tests.map((t) => `${t.name}: ${{ pass: "yes", part: "partly", fail: "no", open: "open" }[t.state]}. ${t.why}`).join(" ")]);
    out.push(["Bankability", `${c.v.name}: ${rating(k.b).toLowerCase()}. The extra investment is ${money(k.b.extra)}, savings are ${money(k.b.save)} a year, the net value is ${money(k.b.npv)}`
      + (k.b.payback === null ? " and the money does not come back within the vehicle's life." : ` and the money is back after ${k.b.payback.toFixed(1)} years.`)
      + (g === 0 ? " No grant is needed." : g === null ? " Even a grant for the full extra cost would not make it bankable; the running costs have to change." : ` A grant of about ${money(g)} per vehicle would make it bankable.`)
      + (p === null ? " Without support it does not become cheaper within 25 years." : p <= 2027 ? " It is already cheaper to own without support." : ` Without support it becomes cheaper to own from about ${p}.`)]);
    out.push(["What to work on", gaps.length ? gaps.map(([id, name, , f]) => `${name} (barrier ${c.scores[id]} of 3, function ${f})`).join("; ") + "." : Object.keys(c.scores).length ? "No condition is scored 2 or 3." : "Score the six conditions to see the gaps."]);
    return out;
  }

  // ---- page ----
  const svg = (tag, attrs, ...kids) => {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs || {})) if (v != null) el.setAttribute(k, v);
    el.append(...kids.flat(Infinity).filter((x) => x != null)); return el;
  };
  function chart({ x0, x1, y0 = 0, y1, xt, yt, lines, area, level, label, unit, w = 1180, height = 400, right = 120, wide }) {
    w = Math.max(300, Math.min(w, (document.querySelector("#main")?.clientWidth || w) - 48));
    if (wide === false && w > 700) w = 700;
    const small = w < 520, L = unit ? 48 : 76, R = small ? 16 : right, T = 16, B = 34, X = (x) => L + (x - x0) / (x1 - x0) * (w - L - R), Y = (y) => T + (1 - (y - y0) / (y1 - y0)) * (height - T - B);
    const path = (p) => p.map((q, i) => (i ? "L" : "M") + X(q[0]).toFixed(1) + " " + Y(Math.max(y0, Math.min(y1, q[1]))).toFixed(1)).join("");
    const tip = h("div", { class: "em-tip", hidden: true });
    const rule = svg("line", { class: "em-rule", y1: T, y2: height - B, visibility: "hidden" });
    const ends = []; // end labels, pushed apart so they never collide
    lines.filter((l) => l.end).forEach((l) => { const p = l.pts.filter((q) => q[0] <= x1).at(-1); if (p) ends.push({ t: l.end, x: X(p[0]), y: Y(Math.min(y1, p[1])), main: l.main }); });
    const free = (e) => e.x < w - R - 60; // a line that stops early is named where it stops
    ends.sort((a, b) => a.y - b.y).forEach((e, i) => { if (i) e.y = Math.max(e.y, ...ends.slice(0, i).filter((q) => Math.abs(q.x - e.x) < 90).map((q) => q.y + 17)); });
    
    const node = svg("svg", { viewBox: `0 0 ${w} ${height}`, role: "img", "aria-label": label },
      yt.map((y) => [svg("line", { class: "em-grid", x1: L, x2: w - R, y1: Y(y), y2: Y(y) }), svg("text", { class: "em-axis", x: L - 8, y: Y(y) + 5, "text-anchor": "end" }, unit ? y + unit : y.toLocaleString("en-GB"))]),
      xt.filter((_, i) => !small || i % 2 === 0).map((x) => svg("text", { class: "em-axis", x: X(x), y: height - 10, "text-anchor": "middle" }, x)),
      area ? svg("path", { class: "em-area", d: path(area[0].filter((q) => q[0] <= x1)) + path(area[1].filter((q) => q[0] <= x1).reverse()).replace("M", "L") + "Z" }) : null,
      level != null ? svg("line", { class: "em-level", x1: L, x2: w - R, y1: Y(level), y2: Y(level) }) : null,
      lines.map((l) => svg("path", { class: "em-line " + (l.cls || ""), d: path(l.pts.filter((q) => q[0] <= x1)) })),
      small ? null : ends.map((e) => svg("text", { class: "em-end" + (e.main ? " main" : ""), x: (free(e) ? e.x : w - R) + 8, y: e.y + 5 }, e.t)), rule);
    const move = (e) => {
      const r = node.getBoundingClientRect(), x = x0 + ((e.clientX - r.left) / r.width * w - L) / (w - L - R) * (x1 - x0);
      if (x < x0 || x > x1) { tip.hidden = true; rule.setAttribute("visibility", "hidden"); return; }
      const rows = lines.map((l) => { const q = l.pts.reduce((a, p) => (Math.abs(p[0] - x) < Math.abs(a[0] - x) ? p : a)); return Math.abs(q[0] - x) <= 1.01 ? { n: l.name, v: q[1] } : null; }).filter(Boolean).sort((a, b) => b.v - a.v);
      rule.setAttribute("x1", X(x)); rule.setAttribute("x2", X(x)); rule.setAttribute("visibility", "visible");
      tip.replaceChildren(h("strong", {}, unit ? (x0 > 1000 ? String(Math.floor(x)) : `Year ${x.toFixed(1)}`) : `Year ${Math.round(x)}`), ...rows.map((q) => h("span", {}, q.n, h("b", {}, unit ? fmt(q.v) + unit : money(q.v)))));
      tip.hidden = false; tip.style.left = Math.min(72, Math.max(0, (e.clientX - r.left) / r.width * 100)) + "%";
    };
    node.addEventListener("pointermove", move); node.addEventListener("pointerleave", () => { tip.hidden = true; rule.setAttribute("visibility", "hidden"); });
    return h("div", { class: "em-chart" }, node, tip, small && ends.length ? h("p", { class: "hint" }, "Lines at the right edge, top to bottom: " + ends.map((e) => e.t).join(", ")) : "");
  }
  const table = (title, head, rows) => h("details", {}, h("summary", {}, title), h("table", {}, h("tr", {}, head.map((x) => h("th", {}, x))), rows.map((r) => h("tr", {}, r.map((x) => h("td", {}, x))))));
  const tile = (label, value, sub, cls = "") => h("div", { class: "em-tile " + cls }, h("span", { class: "em-tile-label" }, label), h("strong", {}, value), h("span", { class: "hint" }, sub));

  const PEERS = { Norway: "First to tip, around 2012", China: "Price parity and scale", Germany: "Support ended, then a dip", Sweden: "Bonus ended, then a pause", Uruguay: "Fast, small market", Nepal: "Fast, then new taxes" };
  function pathChart(c) {
    const o = outlook(c);
    if (!o) return h("div", { class: "empty" }, h("p", { class: "empty-title" }, "The electric share of new cars is not on file"), h("p", { class: "empty-hint" }, "Enter it above and the path appears."));
    const from = Math.min(2016, Math.floor(c.points[0][0])), show = c.points.filter((p) => p[0] >= 2016);
    return h("div", {}, chart({ x0: Math.max(2016, from), x1: 2045, y1: 100, xt: [2016, 2020, 2024, 2028, 2032, 2036, 2040, 2044], yt: [0, 25, 50, 75, 100], unit: "%", level: 50, right: 150,
      label: `Electric share of new registrations in ${c.country}, history and three paths to 2045`, area: [o.fast, o.slow],
      lines: [{ name: "Recorded", pts: show, cls: "main" }, { name: "Middle path", pts: o.mid, cls: "main dash", end: "Middle path", main: true }, { name: "Fast path", pts: o.fast, cls: "thin", end: "Fast path" }, { name: "Slow path", pts: o.slow, cls: "thin", end: "Slow path" }] }),
      h("p", { class: "hint" }, `Solid line: recorded 12-month shares. Dashed line and shaded range: the pace of other countries from the same share (middle half of all cases). Horizontal line: 50%, the majority.`),
      table("Show the numbers", ["Year", "Slow", "Middle", "Fast"], o.mid.filter((_, i) => i % 2 === 0).map((p, i) => [Math.floor(p[0]), ...["slow", "mid", "fast"].map((k) => fmt(o[k][i * 2][1]) + "%")])));
  }
  function peerChart(c) {
    const names = Object.keys(PEERS), own = c.since5.length ? [{ name: c.country, pts: c.since5, cls: "main", end: c.country, main: true }] : [];
    const others = names.filter((n) => n !== c.country).map((n) => ({ name: n, pts: D.series[n].since5, cls: "peer", end: n }));
    return h("div", {}, chart({ x0: 0, x1: 12, y1: 100, xt: [0, 2, 4, 6, 8, 10, 12], yt: [0, 25, 50, 75, 100], unit: "%", level: 50, lines: [...others, ...own],
      label: "Electric share of new cars by years since each country passed 5 percent" }),
      h("p", { class: "hint" }, `Years since the 12-month share passed 5%. ${own.length ? "" : `${c.country} has not passed 5% in the data on file, so it has no line yet. `}Shares are of new registrations, not of all cars on the road.`));
  }
  const LESSONS = [
    ["Norway", "Cost came first", "Uptake took off around 2012, when owning an electric car became as cheap as owning a petrol car.", "Move taxes and tariffs until owning is cheaper, then watch the market.", "Lenton and others, 2025", "https://pmc.ncbi.nlm.nih.gov/articles/PMC12819444/"],
    ["Germany", "Ending support early hurts", "New electric cars fell by 27.4% in 2024 after incentives were cut at the start of the year. By November 2026 the share was higher than before.", "Phase support out on a published plan, not overnight.", "European Alternative Fuels Observatory", "https://alternative-fuels-observatory.ec.europa.eu/general-information/news/germany-bev-market-share-down-135-fleet-2-million-2024"],
    ["Sweden", "A quarter is not the finish line", "The bonus ended on 8 November 2022, with the share at about 30%. The share reached 39% a year later, fell to 34% and stayed near 35% until the end of 2025.", "Check the conditions, not one percentage.", "electrive, 8 November 2022", "https://www.electrive.com/2022/11/08/sweden-drops-ev-subsidies-with-immediate-effect/"],
    ["Uruguay", "Small markets can be fast", "Tax incentives, a public charging network run by the state utility and high petrol prices took the share from 11% to 49% in two years.", "Let the power utility lead on charging.", "Americas Quarterly, 2026", "https://www.americasquarterly.org/?p=59951"],
    ["Nepal", "Bank rules and taxes matter", "Dealers named loans of up to 90% and tax breaks as drivers. The loan limit was cut to 60% in 2025, and new import fees followed in 2026.", "Agree loan terms with banks and keep them stable.", "Kathmandu Post, 30 April 2025", "https://kathmandupost.com/money/2025/04/30/nepal-s-ev-imports-surge-despite-cut-in-bank-financing"],
  ];
  const FIELDS = [
    ["Vehicle", [["ev", "Price, electric (EUR)"], ["ice", "Price, diesel or petrol (EUR)"], ["charger", "Charger per vehicle (EUR)"], ["grant", "Grant per vehicle (EUR)"], ["life", "Years in use"], ["residual", "Resale value (% of price)"], ["battery", "New battery at half-life (EUR)"]]],
    ["Use and energy", [["km", "Kilometres a year"], ["kwh", "Power use (kWh per 100 km)"], ["tariff", "Power price (EUR per kWh)"], ["litre", "Fuel use (litres per 100 km)"], ["fuel", "Fuel price (EUR per litre)"], ["evm", "Maintenance, electric (EUR per km)"], ["icem", "Maintenance, fuel (EUR per km)"]]],
    ["Finance", [["rate", "Expected return (% a year)"], ["loan", "Share paid by loan (%)"], ["interest", "Loan interest (% a year)"], ["tenor", "Loan term (years)"], ["cover", "Savings per EUR of loan payment the bank wants"], ["fall", "Electric price fall (% a year)"]]],
  ];
  const LIMITS = { life: [1, 25], tenor: [1, 25], loan: [0, 100], residual: [0, 100], fall: [0, 30], cover: [0, 5], rate: [0, 60], interest: [0, 60] };
  const ICON = { pass: ["✓", "Yes"], part: ["~", "Partly"], fail: ["×", "No"], open: ["?", "Open"] };

  function page() {
    const c0 = mine();
    const live = h("div", {}), bankOut = h("div", { class: "em-result" }), noteBox = h("div", {});
    const pill = (s) => h("span", { class: "em-state " + s }, h("i", { "aria-hidden": "true" }, ICON[s][0]), ICON[s][1]);
    const head = h("header", { class: "stage-head em-head" }), marketBox = h("div", {}), peerBox = h("div", {}), testBox = h("div", {});
    const update = () => {
      keep();
      const c = current(), k = check(c), o = outlook(c), b = k.b, g = grantNeeded(c.v), p = parity(c.v);
      head.replaceChildren(h("div", {}, h("p", { class: "stage-kicker" }, "E-mobility case"), h("h1", {}, `${c.country}: the path to electric vehicles`),
        h("p", { class: "lead" }, "Where the market stands, how close it is to the tipping point, and whether a bank would finance the switch."),
        h("label", { class: "em-pick" }, "Country ", select(COUNTRIES, c.country, (x) => { state.country = x; keep(); render(); }, { id: "em-country" }))),
        h("div", { class: "em-verdicts" }, h("div", {}, h("span", {}, "Tipping check"), h("strong", {}, k.verdict)), h("div", {}, h("span", {}, "Bankability"), h("strong", {}, rating(b))),
          h("div", {}, h("span", {}, "Electric majority"), h("strong", {}, !o ? "Share not on file" : c.points.at(-1)[1] >= 50 ? "Reached" : range(when(o))))));
      marketBox.replaceChildren(pathChart(c)); peerBox.replaceChildren(peerChart(c));
      testBox.replaceChildren(h("ol", { class: "em-tests" }, k.tests.map((t) => h("li", { class: t.state }, pill(t.state), h("strong", {}, t.name), h("span", {}, t.why)))),
        h("p", { class: "em-verdict" }, "Result: ", h("strong", {}, k.verdict), k.open.length ? `. Still open: ${k.open.map((t) => t.name.toLowerCase()).join(", ")}.` : "."));
      const ys = b.cumulative, top = Math.max(1, ...ys), low = Math.min(0, ...ys), step = 10 ** Math.floor(Math.log10(Math.max(top - low, 10))) / 2;
      const mul = Math.ceil((top - low) / step / 5), s = step * mul, y0 = Math.floor(low / s) * s, y1 = Math.ceil(top / s) * s, yt = []; for (let y = y0; y <= y1 + 1e-6; y += s) yt.push(Math.round(y));
      bankOut.replaceChildren(h("div", { class: "em-rating " + (passes(b) ? "pass" : b.ok.value ? "part" : "fail") }, pill(passes(b) ? "pass" : b.ok.value ? "part" : "fail"), h("strong", {}, rating(b)),
        h("span", {}, g === 0 ? "No grant needed." : g === null ? "A grant alone does not solve it." : `About ${money(g)} grant per vehicle would make it bankable.`)),
        h("div", { class: "em-tiles" }, tile("Net value", money(b.npv), b.ok.value ? "Zero or more is needed" : "Must reach zero or more", b.ok.value ? "ok" : "no"),
          tile("Money back after", b.payback === null ? "Never" : b.payback.toFixed(1) + " years", `Loan term is ${c.v.tenor} years`, b.ok.payback ? "ok" : "no"),
          tile("Savings per EUR of loan payment", b.cover === null ? "No loan" : b.cover.toFixed(2), `Bank wants ${c.v.cover}`, b.ok.cover ? "ok" : "no"),
          tile("Return on the extra cost", b.irr === null ? "None" : b.irr > 100 ? "over 100%" : b.irr.toFixed(0) + "%", `${money(b.extra)} more to buy, ${money(b.save)} saved a year`),
          tile("Cheaper without support", p === null ? "Not in 25 years" : p <= 2027 ? "Already" : "From " + p, p !== null && p <= 2027 ? "Savings outweigh the extra cost with no grant" : `If electric prices fall ${c.v.fall}% a year`)),
        h("h3", {}, "Extra cost and savings added up, in EUR by year"),
        chart({ x0: 0, x1: ys.length - 1, y0, y1, xt: ys.map((_, i) => i), yt, level: 0, right: 16, height: 240, wide: false, label: "Cumulative cash flow of the electric vehicle compared with the fuel vehicle", lines: [{ name: "Balance", pts: ys.map((y, i) => [i, y]), cls: "main" }] }),
        h("h3", {}, "What if things get worse?"),
        h("table", { class: "em-shock" }, h("tr", {}, ["Change", "Net value", "Result"].map((x) => h("th", {}, x))), shocks(c.v).map((x) => h("tr", {}, h("td", {}, x.name), h("td", {}, money(x.npv)), h("td", {}, x.rating)))));
      noteBox.replaceChildren(...note(c).flatMap(([t, x]) => [h("h3", {}, t), h("p", {}, x)]));
    };
    const field = ([k, label]) => h("label", {}, label, h("input", { type: "number", step: "any", min: LIMITS[k]?.[0] ?? 0, max: LIMITS[k]?.[1], value: c0.v[k], oninput: (e) => {
      const x = e.target.valueAsNumber, [lo, hi] = LIMITS[k] || [0, 1e9];
      const bad = !Number.isFinite(x) || x < lo || x > hi; e.target.setAttribute("aria-invalid", String(bad)); if (bad) return;
      c0.v[k] = ["life", "tenor"].includes(k) ? Math.round(x) : x; c0.own = true; update();
    } }));
    const word = () => {
      const c = current(), k = check(c), head = `${c.country} e-mobility note`;
      downloadDocx(`${c.country.toLowerCase().replace(/ /g, "-")}-e-mobility.docx`, head, "Draft for discussion. Input values are examples until local figures replace them.", `Built with the TEC NSI Accelerator prototype. Data status ${D.built}.`,
        note(c).filter(([t]) => t !== "Tipping check").map(([t, x]) => docxPara(t, { style: "Heading1" }) + docxPara(x)).join("") + docxPara("Tipping check: " + k.verdict.toLowerCase(), { style: "Heading1" }) + docxTable(["Test", "Result", "Reason"], k.tests.map((t) => [t.name, ICON[t.state][1], t.why]))
        + docxPara("Input values", { style: "Heading1" }) + docxTable(["Input", "Value"], FIELDS.flatMap(([, f]) => f.map(([id, l]) => [l, c.v[id]]))) + docxPara("Sources", { style: "Heading1" }) + SOURCES.map(([t, u]) => docxPara(`${t}: ${u}`)).join(""));
    };
    const measured = D.series[state.country], t25 = D.setbacks.find((x) => x.level === 25), bt = D.backtest;
    const out = [head,
      h("section", {}, h("h2", {}, "Path to electric"), measured ? h("p", {}, `Recorded data to ${measured.last}, source: ${measured.source}.`)
        : h("div", { class: "em-missing" }, h("p", {}, h("strong", {}, "Missing: "), `no monthly registration data for ${state.country} on file.`,
          state.country === "Montenegro" ? " Known: 950 electric vehicles in a fleet of about 322,000 in 2025 (0.3%), 94 public charging points." : ""),
          h("label", {}, "Electric share of new registrations, last 12 months (%)", h("input", { type: "number", min: 0.01, max: 99, step: "any", value: c0.share ?? "", oninput: (e) => { const x = e.target.valueAsNumber; c0.share = x > 0 && x < 100 ? x : null; update(); } }))), marketBox),
      h("section", {}, h("h2", {}, "Tipping check"), h("p", {}, "A tipping point is reached when the change keeps going by itself. That is not one fixed percentage: ",
        h("strong", {}, `${t25.fell_back} of the ${t25.countries} countries that passed 25% fell back noticeably within two years.`), " So this check uses four tests. The electric majority (50%) is shown as a separate milestone."), testBox,
        h("h3", {}, "Score the six conditions"), h("p", { class: "hint" }, "0 = works well, 1 = small friction, 2 = clear barrier, 3 = blocks the change. Each one links to a function of the innovation system. ", c0.example ? h("span", { class: "badge-example" }, "Example scores") : ""),
        h("div", { class: "em-conds" }, CONDITIONS.map(([k, name, help, f]) => h("div", { class: "em-cond", role: "group", "aria-label": name }, h("div", {}, h("strong", {}, name), h("span", { class: "hint" }, help)), h("span", { class: "chip-level" }, f),
          h("div", { class: "em-score" }, [0, 1, 2, 3].map((n) => h("button", { type: "button", class: "sev-" + n, "aria-pressed": String(c0.scores[k] === n), onclick: (e) => {
            c0.scores[k] = n; c0.example = false; e.target.parentNode.querySelectorAll("button").forEach((b, i) => b.setAttribute("aria-pressed", String(i === n))); document.querySelector(".em-conds")?.parentNode.querySelector(".badge-example")?.remove(); update(); } }, String(n)))))))),
      h("section", {}, h("h2", {}, "Bankability"), h("p", {}, "Compares one electric vehicle with the fuel vehicle it replaces. Bankable means three things: the savings are worth more than the extra cost, they cover the loan payments with a margin, and the money is back within the loan term."),
        h("div", { class: "em-presets" }, Object.entries(PRESETS).map(([k, p]) => h("button", { type: "button", "aria-pressed": String(c0.preset === k), onclick: () => { c0.preset = k; c0.v = { ...p }; c0.own = false; keep(); render(); } }, p.name))),
        h("div", { class: "em-bank" }, h("div", { class: "em-inputs" }, h("p", {}, h("span", { class: "badge-example" }, "Example values"), " Replace them with local quotes."), FIELDS.map(([t, f], i) => h("details", { open: i === 0 }, h("summary", {}, t), h("div", { class: "em-fields" }, f.map(field))))), bankOut)),
      h("section", {}, h("h2", {}, "Learning from other countries"), peerBox, h("div", { class: "em-lessons" }, LESSONS.map(([n, t, x, todo, s, u]) => h("article", {}, h("span", { class: "stage-kicker" }, n), h("h3", {}, t), h("p", {}, x), h("p", { class: "em-todo" }, todo), h("a", { href: u, target: "_blank", rel: "noopener" }, s))))),
      h("section", {}, h("h2", {}, "Summary, written automatically"), h("p", { class: "hint" }, "Changes with every input. No AI is used."), h("div", { class: "em-note" }, noteBox), h("button", { type: "button", class: "primary", onclick: word }, "Download as Word file")),
      h("section", {}, h("h2", {}, "Method and sources"), h("ol", { class: "em-method" },
        h("li", {}, h("strong", {}, "System. "), "New registrations in one country. The share is the sum of the last 12 months, so single months do not mislead."),
        h("li", {}, h("strong", {}, "Path. "), `Yearly growth on the S-curve was measured in ${D.countries_used} countries, by starting share. The three paths use the lower quarter, the middle and the upper quarter. Test: from 5%, ${bt.inside} of ${bt.countries} countries were inside the range three years later, ${bt.above} were faster and ${bt.below} slower. It describes past countries; it does not predict yours.`),
        h("li", {}, h("strong", {}, "Tipping check. "), "Follows the published method for positive tipping points: define the system, look for change that reinforces itself, check the conditions, then find the action that triggers it. The four tests and their limits are our own simple version for workshops and need expert review."),
        h("li", {}, h("strong", {}, "Bankability. "), "Cash flow of the extra cost at constant prices. The loan is a yearly annuity. No taxes, insurance, carbon revenue or income differences are included.")),
        table("Setbacks after passing a share", ["Share passed", "Countries with two more years of data", "Fell back by more than a tenth"], D.setbacks.map((x) => [x.level + "%", x.countries, x.fell_back])),
        h("ul", { class: "em-sources" }, SOURCES.map(([t, u]) => h("li", {}, h("a", { href: u, target: "_blank", rel: "noopener" }, t))))),
    ];
    update();
    return out;
  }
  function teaser() {
    const pick = ["Norway", "Uruguay", "Germany"];
    return h("div", { class: "teaser" }, chart({ x0: 0, x1: 12, y1: 100, xt: [0, 3, 6, 9, 12], yt: [0, 50, 100], unit: "%", level: 50, height: 250, w: 560, right: 84,
      label: "Electric share of new cars after passing 5 percent: Norway, Uruguay and Germany", lines: pick.map((n) => ({ name: n, pts: D.series[n].since5, cls: "main", end: n })) }),
      h("p", { class: "hint" }, "Electric share of new cars, years after passing 5%"));
  }
  const SOURCES = [
    ["Lenton and others (2025), A method to identify positive tipping points, Sustainability Science", "https://doi.org/10.1007/s11625-025-01704-9"],
    ["Lenton and others (2022), Operationalising positive tipping points, Global Sustainability", "https://doi.org/10.1017/sus.2021.30"],
    ["Lam and Mercure (2022), Evidence for a global electric vehicle tipping point, University of Exeter", "https://ore.exeter.ac.uk/repository/handle/10871/129774"],
    ["Monthly registrations: national sources as named, collected by the BEV Trajectory Gallery (Raphael Wellmann)", "https://github.com/LeRaffl/LeRaffl-Gallery"],
    ["Montenegro fleet and charging points: Monstat and draft national framework, reported by Montenegro Business, 19 June 2026", "https://montenegrobusiness.eu/montenegros-ev-charging-gap-becomes-a-new-eu-accession-test/"],
  ];
  return { page, teaser, PRESETS, CONDITIONS, bank, passes, rating, grantNeeded, parity, shocks, project, reach, check, note, when, range, D };
})();
if (typeof module !== "undefined") module.exports = EM;
