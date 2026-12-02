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
  "ctcn-audit.json": "application/json",
  "catalyst-i.md": "text/markdown",
  "catalyst-ii.md": "text/markdown",
  "catalyst-i.json": "application/json",
  "catalyst-ii.json": "application/json",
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
  const out = [];
  for (const [fid, f] of Object.entries(doc.functions || {})) {
    const groups = f.group_scores || {};
    const means = {};
    for (const [g, gs] of Object.entries(groups)) {
      const bs = (gs.barriers || []).filter(n => typeof n === "number");
      if (bs.length) means[g] = +(bs.reduce((a, b) => a + b, 0) / bs.length).toFixed(2);
    }
    const vals = Object.values(means);
    const spread = vals.length >= 2 ? +(Math.max(...vals) - Math.min(...vals)).toFixed(2) : 0;
    const prios = Object.values(groups).map(g => g.priority).filter(Boolean);
    const prioDiff = new Set(prios).size > 1;
    out.push({ function: fid, label: f.label || fid, means, spread, priority_disagreement: prioDiff, discuss: spread >= 1 || prioDiff });
  }
  return out;
}

async function handleApi(request, parts) {
  const method = request.method;
  if (method === "GET" && parts.length === 1 && parts[0] === "framework") return j(SEED_BUNDLE.framework);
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
    if (rest[0] === "divergence") return j(computeDivergence(doc));
    if (rest[0] === "validate") return j({ errors: [] });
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
    return new Response(comp.exports[rest[1]], {
      headers: { "Content-Type": EXPORTS[rest[1]] + "; charset=utf-8" },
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
    return env.ASSETS.fetch(request);
  },
};
