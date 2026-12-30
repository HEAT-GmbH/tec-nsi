// One tipping check for every technology, and the bank calculation for vehicles. Deterministic, no AI, no server.
"use strict";
const TC = (() => {
  const LIMITS = { life: [1, 25], tenor: [1, 25], loan: [0, 100], residual: [0, 100], fall: [0, 30], cover: [0, 5], rate: [0, 60], interest: [0, 60] };
  const annuity = (r, n) => (r === 0 ? n : (1 - (1 + r) ** -n) / r);
  // Cash flow of the extra cost of one electric vehicle against the fuel vehicle it replaces, at constant prices.
  function bank(v) {
    const extra = v.ev + v.charger - v.ice - v.grant, n = Math.max(1, Math.round(v.life)), r = v.rate / 100;
    const save = v.km * (v.litre * v.fuel - v.kwh * v.tariff) / 100 + v.km * (v.icem - v.evm), flow = [-extra];
    for (let y = 1; y <= n; y++) flow.push(save - (y === Math.ceil(n / 2) ? v.battery : 0) + (y === n ? (v.ev - v.ice) * v.residual / 100 : 0));
    const npv = flow.reduce((a, x, y) => a + x / (1 + r) ** y, 0);
    let sum = 0, payback = extra <= 0 ? 0 : null;
    const balance = flow.map((x, y) => { const before = sum; sum += x; if (payback === null && sum >= 0) payback = y - 1 - before / x; return sum; });
    if (payback !== null && sum < 0) payback = null;
    const loan = Math.max(0, extra) * v.loan / 100, service = loan ? loan / annuity(v.interest / 100, Math.max(1, v.tenor)) : 0, cover = service ? save / service : null;
    return { extra, save, npv, payback, cover, balance, ok: { value: npv >= 0, cover: cover === null ? save > 0 : cover >= v.cover, payback: payback !== null && payback <= v.tenor } };
  }
  const passes = (b) => b.ok.value && b.ok.cover && b.ok.payback;
  const rating = (b) => (passes(b) ? "Bankable on these inputs" : b.ok.value ? "Pays off, but not yet bankable" : "Needs support");
  function grantNeeded(v) {
    const base = { ...v, grant: 0 };
    if (passes(bank(base))) return 0;
    let lo = 0, hi = Math.max(0, base.ev + base.charger - base.ice);
    if (!passes(bank({ ...base, grant: hi }))) return null;
    for (let i = 0; i < 60; i++) { const m = (lo + hi) / 2; if (passes(bank({ ...base, grant: m }))) hi = m; else lo = m; }
    return Math.ceil(hi / 100) * 100;
  }
  // Year in which the electric vehicle pays off without support, if its price keeps falling.
  function parity(v, start) {
    for (let y = 0; y <= 25; y++) if (bank({ ...v, grant: 0, ev: v.ev * (1 - v.fall / 100) ** y }).npv >= 0) return start + y;
    return null;
  }
  const SHOCKS = [["Fuel 20% cheaper", (v) => ({ ...v, fuel: v.fuel * 0.8 })], ["Electricity 20% dearer", (v) => ({ ...v, tariff: v.tariff * 1.2 })],
    ["20% fewer kilometres", (v) => ({ ...v, km: v.km * 0.8 })], ["Electric vehicle 10% dearer", (v) => ({ ...v, ev: v.ev * 1.1 })]];
  const shocks = (v) => SHOCKS.map(([name, change]) => { const b = bank(change(v)); return { name, npv: b.npv, rating: rating(b) }; });

  // Yearly growth on the S-curve seen in other countries that started from a similar share.
  const logit = (s) => Math.log(s / (100 - s)), expit = (x) => 100 / (1 + Math.exp(-x));
  function outlook(pace, points, until = 2045) {
    const last = points.at(-1);
    if (!pace || !last || last[1] <= 0 || last[1] >= 50) return null;
    const path = (k) => { const out = [last]; let s = last[1]; for (let y = last[0] + 1; y <= until; y++) { s = expit(logit(s) + (pace.bands.find((b) => s < b.to) || pace.bands.at(-1))[k]); out.push([y, s]); } return out; };
    const slow = path("slow"), mid = path("mid"), fast = path("fast"), year = (p) => p.find((q) => q[1] >= 50)?.[0] ?? null;
    return { slow, mid, fast, from: year(fast), to: year(slow), until };
  }
  const range = (o) => (o.from === null ? `after ${o.until}` : o.to === null ? `in ${o.from} at the earliest` : o.from === o.to ? `in ${o.from}` : `between ${o.from} and ${o.to}`);

  const pct = (x) => (x < 10 ? x.toFixed(1) : Math.round(x)) + "%";
  // conditions: [{name, score}] on the shared scale, 0 missing to 3 in place. points: [[year, share]]. values: bank inputs or null.
  function check({ conditions, points, values }) {
    const tests = [], add = (id, name, state, why) => tests.push({ id, name, state, why }), v = values, b = v && bank(v);
    add("cost", "It pays for the user today", !b ? "open" : b.npv >= 0 ? "pass" : "fail", !b ? "No cost figures on file for this technology." : b.npv >= 0 ? "Savings pay back the higher price over its life." : "Savings do not pay back the higher price yet.");
    const p = points.slice(-3), pair = (i) => p.length > i && p[p.length - i][0] - p[p.length - i - 1][0] === 1, grew = (i) => p[p.length - i][1] >= 1.1 * p[p.length - i - 1][1];
    const last = pair(1) ? grew(1) : null, before = pair(2) ? grew(2) : null, line = p.length ? `Share: ${p.map((q) => `${pct(q[1])} in ${q[0]}`).join(", ")}.` : "No uptake figures on file.";
    const big = p.length && p.at(-1)[1] >= 2, state = last === null ? "open" : last && before === null ? "open" : last && before ? (big ? "pass" : "part") : last || before ? "part" : "fail";
    add("growth", "It grew two years running", state, line + (last && before && !big ? " Below 2% the growth is still too small to count." : ""));
    const known = conditions.filter((c) => c.score != null), missing = known.filter((c) => c.score < 1), mean = known.reduce((a, c) => a + c.score, 0) / (known.length || 1);
    add("conditions", "The six conditions are in place", missing.length ? "fail" : known.length < conditions.length ? "open" : mean >= 2 ? "pass" : "part",
      missing.length ? `Missing: ${missing.map((c) => c.name.toLowerCase()).join(", ")}.` : known.length < conditions.length ? `${known.length} of ${conditions.length} conditions scored.` : `Average ${mean.toFixed(1)} of 3. It needs 2 or more.`);
    const bare = v && { ...v, grant: 0 }, alone = v && bank(bare).npv >= 0, cheap = v && bank({ ...bare, fuel: bare.fuel * 0.8 }).npv >= 0;
    add("alone", "It carries itself without support", !v ? "open" : alone && cheap ? "pass" : alone ? "part" : "fail", !v ? "No cost figures on file for this technology." : alone && cheap ? "Still pays off with no grant and 20% cheaper fuel." : alone ? "Pays off with no grant, but not if fuel gets 20% cheaper." : "Does not pay off without a grant.");
    const s = Object.fromEntries(tests.map((t) => [t.id, t.state])), all = Object.values(s);
    const verdict = all.includes("open") && !all.includes("fail") ? "Cannot be judged yet" : all.every((x) => x === "pass") ? "Tipping point probably passed"
      : s.cost === "pass" && s.growth === "pass" && s.conditions !== "fail" ? "Close to the tipping point" : "Not at the tipping point yet";
    return { tests, verdict, bank: b };
  }
  return { LIMITS, bank, passes, rating, grantNeeded, parity, shocks, outlook, range, check };
})();
if (typeof module !== "undefined") module.exports = TC;
