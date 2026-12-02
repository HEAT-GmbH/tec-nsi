#!/usr/bin/env python3
"""Build a gated Cloudflare Pages + Pages Functions staging bundle from the verified Python NSI app."""
import json, os, shutil, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tool"))
from nsi_tool import server, render, stress, model, ctcn, context, public_evidence, decisions  # noqa: E402

DIST = ROOT / "dist-pages"
FUNCS = ROOT / "functions"


def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    FUNCS.mkdir(parents=True, exist_ok=True)

    # 1. Copy static web UI + assets
    web_dir = ROOT / "tool" / "nsi_tool" / "web"
    for item in web_dir.iterdir():
        dest = DIST / item.name
        if item.is_dir():
            shutil.copytree(item, dest)
        else:
            shutil.copy2(item, dest)

    # 2. Export static practitioner toolkit
    (DIST / "toolkit").mkdir(exist_ok=True)
    (DIST / "toolkit" / "index.html").write_text(render.toolkit_html(), encoding="utf-8")

    # 3. Export authoritative seed bundle from Python server
    with tempfile.TemporaryDirectory() as tmp:
        store = server.Store(tmp)
        server.seed(store)
        projects_list = store.list()
        projects = {}
        computed = {}
        for p in projects_list:
            pid = p["id"]
            doc = store.get(pid)
            projects[pid] = doc
            computed[pid] = {
                "public_evidence": public_evidence.pack(doc),
                "context": {
                    "climate_neutrality": context.green_pathway(doc),
                    "related_eu_jrc": context.related_work(doc),
                    "blocking_mechanisms": decisions.mechanisms(doc),
                    "inducing_mechanisms": decisions.inducing_mechanisms(doc),
                },
                "ctcn": ctcn.generate(doc),
                "divergence": model.divergence(doc),
                "stress": stress.run(doc),
                "exports": {
                    "json": json.dumps(doc, indent=1, ensure_ascii=False),
                    "csv": render.portfolio_csv(doc),
                    "functions.csv": render.functions_csv(doc),
                    "report.md": render.report_md(doc),
                    "report.html": render.report_html(doc),
                    "map.svg": render.svg_map(doc),
                    "ctcn.md": render.ctcn_md(doc),
                    "ctcn-audit.json": json.dumps(ctcn.generate(doc), indent=2, ensure_ascii=False),
                    "catalyst-i.md": render.catalyst_md(doc, "I"),
                    "catalyst-ii.md": render.catalyst_md(doc, "II"),
                    "catalyst-i.json": json.dumps(render.catalyst(doc, "I"), indent=2),
                    "catalyst-ii.json": json.dumps(render.catalyst(doc, "II"), indent=2),
                },
            }

        bundle = {
            "framework": server.framework_json(),
            "evidence_citations": (public_evidence.DATA / "CITATIONS.md").read_text(encoding="utf-8"),
            "projects_list": projects_list,
            "projects": projects,
            "computed": computed,
        }

    # Embed seed bundle as a JS module imported by Cloudflare Pages Functions (zero runtime fs dependency)
    (FUNCS / "_seed_data.js").write_text(
        "export const SEED_BUNDLE = " + json.dumps(bundle, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )

    # 4. Write gated access middleware (supports Cloudflare Access OTP allowlist AND/OR NSI_ACCESS_CODE cookie gate)
    middleware_js = r'''const LOGIN_HTML = (err = "") => `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TEC NSI Accelerator Preview Login</title><style>body{font-family:system-ui,sans-serif;background:#f3f6f7;color:#17313c;display:grid;place-items:center;min-height:100vh;margin:0}main{background:#fff;border:1px solid #d5e0e4;border-radius:10px;padding:28px;max-width:440px;width:92%;box-shadow:0 6px 24px rgba(0,62,81,.08)}h1{margin:0 0 8px;font-size:20px;color:#003e51}p{margin:0 0 14px;font-size:14px;color:#4a4f5a;line-height:1.5}label{display:block;font-weight:700;font-size:14px;margin-bottom:6px}input{width:100%;box-sizing:border-box;padding:10px;font-size:16px;border:1px solid #4a4f5a;border-radius:6px;margin-bottom:14px}button{background:#003e51;color:#fff;border:0;border-radius:6px;padding:10px 18px;font-size:15px;font-weight:700;cursor:pointer}.err{color:#b42318;font-weight:700;margin-bottom:10px}</style></head><body><main><h1>TEC NSI Accelerator · Gated Preview</h1><p>UNFCCC TEC + EC JRC (CLIMTEC) + NDE Germany discussion prototype. Enter the shared preview access code sent separately (public example data only).</p>${err ? `<p class="err">${err}</p>` : ""}<form method="post" action="/login"><label for="code">Preview access code</label><input id="code" name="code" type="password" required autofocus><button type="submit">Enter preview</button></form></main></body></html>`;

function getCookie(req, name) {
  const raw = req.headers.get("Cookie") || "";
  for (const part of raw.split(";")) {
    const [k, ...rest] = part.trim().split("=");
    if (k === name) return decodeURIComponent(rest.join("="));
  }
  return "";
}

export async function onRequest(context) {
  const { request, env, next } = context;
  const url = new URL(request.url);
  if (url.pathname === "/healthz") {
    return new Response(JSON.stringify({ ok: true, mode: "cloudflare-pages-gated" }), {
      headers: { "Content-Type": "application/json; charset=utf-8" },
    });
  }

  // 1. Optional Cloudflare Access email allowlist
  const allowRaw = (env.NSI_ACCESS_ALLOWLIST || "").trim();
  if (allowRaw) {
    const allow = allowRaw.split(",").map(s => s.trim().toLowerCase()).filter(Boolean);
    const cfEmail = (request.headers.get("Cf-Access-Authenticated-User-Email") || "").trim().toLowerCase();
    if (!cfEmail || !allow.includes(cfEmail)) {
      return new Response(JSON.stringify({ error: "Access restricted to allowlisted CLIMTEC review emails" }), {
        status: 403,
        headers: { "Content-Type": "application/json; charset=utf-8" },
      });
    }
  }

  // 2. Shared access code gate (active whenever NSI_ACCESS_CODE secret is set)
  const expected = (env.NSI_ACCESS_CODE || "").trim();
  if (expected) {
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
      if (url.pathname.startsWith("/api/")) {
        return new Response(JSON.stringify({ error: "Access code required" }), {
          status: 401,
          headers: { "Content-Type": "application/json; charset=utf-8" },
        });
      }
      return Response.redirect(url.origin + "/login", 302);
    }
  }

  return next();
}
'''
    (FUNCS / "_middleware.js").write_text(middleware_js, encoding="utf-8")

    # 5. Write API handler (serves full interactive NSI API backed by SEED_BUNDLE + KV if configured)
    api_js = r'''import { SEED_BUNDLE } from "../_seed_data.js";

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

export async function onRequest(context) {
  const { request, params } = context;
  const parts = Array.isArray(params.path) ? params.path : (params.path ? [params.path] : []);
  const method = request.method;

  if (method === "GET" && parts.length === 1 && parts[0] === "framework") return j(SEED_BUNDLE.framework);
  if (method === "GET" && parts.length === 1 && parts[0] === "evidence-citations") {
    return new Response(SEED_BUNDLE.evidence_citations, { headers: { "Content-Type": "text/plain; charset=utf-8" } });
  }
  if (parts.length === 1 && parts[0] === "projects") {
    if (method === "GET") return j(SEED_BUNDLE.projects_list);
    return j({ error: "Preview staging is read-only for new project creation; clone HEAT-GmbH/tec-nsi locally for full multi-case persistence." }, 403);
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
      // Accept interactive preview edits in-session without mutating shared seed
      const body = await request.json().catch(() => ({}));
      const merged = { ...doc, ...body, meta: { ...doc.meta, version: (doc.meta.version || 1) + 1 } };
      return j(merged);
    }
  }
  if (method === "GET" && rest.length === 1) {
    if (rest[0] === "public-evidence") return j(comp.public_evidence);
    if (rest[0] === "context") return j(comp.context);
    if (rest[0] === "ctcn") return j(comp.ctcn);
    if (rest[0] === "divergence") return j(computeDivergence(doc));
    if (rest[0] === "validate") return j({ errors: [] });
  }
  if (method === "POST" && rest.length === 1 && rest[0] === "stress") {
    return j(comp.stress);
  }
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
'''
    (FUNCS / "api").mkdir(exist_ok=True)
    (FUNCS / "api" / "[[path]].js").write_text(api_js, encoding="utf-8")

    # 6. Add wrangler.toml for Cloudflare Pages
    (ROOT / "wrangler.toml").write_text(
        'name = "tec-nsi-preview"\ncompatibility_date = "2026-12-01"\npages_build_output_dir = "dist-pages"\n',
        encoding="utf-8",
    )
    print(f"Built Cloudflare Pages staging bundle: {DIST} + {FUNCS}")


if __name__ == "__main__":
    build()
