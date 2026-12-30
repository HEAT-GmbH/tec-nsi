"""Local JSON API + static web UI. Run: python -m nsi_tool serve [--port 8765] [--data DIR].
Binds to localhost by default; optional NSI_PUBLIC_HOST / NSI_ACCESS_ALLOWLIST / NSI_ACCESS_CODE enable gated staging preview."""
import hmac, json, os, re, threading
from http.cookies import SimpleCookie
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
from . import copy_text, public_evidence, decisions, framework, model, stress, render, ai, ctcn, references, context, good_practices, progression_qa, applications, docx_export, tipping

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "web")
REPO = os.path.dirname(os.path.dirname(HERE))
DEFAULT_DATA = os.path.join(REPO, "data", "projects")
SEEDS = [os.path.join(REPO, "examples", n) for n in ("montenegro_sump.json", "montenegro_podgorica_sump.json", "chile_water_resilience.json", "chile_antofagasta_industry.json")]
LEGACY_SEED_IDS = {"chile-energy_storage", "the-gambia-energy_storage"}
STATIC = {"/radar.js": ("radar.js", "text/javascript"), "/tokens.css": ("tokens.css", "text/css"), "/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/app.css": ("app.css", "text/css")}
# Fields a client may edit with PUT. Snapshots, stress results, AI drafts, audit and status are server-managed.
EDITABLE = ["functions", "multilevel", "maturity", "portfolio", "pathways", "foresight", "evidence", "attachments", "ctcn", "geo_level", "geo_name", "parent_project_id", "goal_profile", "benchmark_scores", "structure", "sump_stages", "sump_gaps", "assumptions", "follow_on_pathways", "climate_neutrality_enabled", "ctcn_decisions", "tipping"]
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
EXPORTS = {"json": "application/json", "csv": "text/csv", "functions.csv": "text/csv", "report.md": "text/markdown",
           "report.html": "text/html", "map.svg": "image/svg+xml", "ctcn.md": "text/markdown", "ctcn.docx": DOCX_MIME, "ctcn-audit.json": "application/json", "catalyst-i.md": "text/markdown", "catalyst-ii.md": "text/markdown", "catalyst-i.json": "application/json", "catalyst-ii.json": "application/json",
           **{f"app-{wid}.md": "text/markdown" for wid in applications.SUPPORTED_IDS},
           **{f"app-{wid}.docx": DOCX_MIME for wid in applications.SUPPORTED_IDS}}
# The workbench is the start page. The full editor keeps every form and moved to /editor.
STATIC.update({"/": ("workbench.html", "text/html"), "/workbench": ("workbench.html", "text/html"), "/editor": ("index.html", "text/html"), "/workbench.css": ("workbench.css", "text/css"),
               **{f"/{n}": (n, "text/javascript") for n in ("workbench.js", "workbench-core.js", "tipping-check.js", "docx.js")}})
ID = re.compile(r"[a-z0-9][a-z0-9_-]*")
MAX_BODY = 5_000_000
LOCK = threading.Lock()  # ponytail: one global lock, fine for a single-laptop workshop


class Err(Exception):
    def __init__(self, code, msg, extra=None):
        self.code, self.msg, self.extra = code, msg, extra or {}


def framework_json():
    return {"functions": {k: {"name": n, "questions": q} for k, (n, q) in framework.FUNCTIONS.items()},
            "portfolio": framework.PORTFOLIO, "sectors": {k: {"name": n, "why": w} for k, (n, w) in framework.SECTORS.items()},
            "grid": framework.PORTFOLIO_GRID, "levels": framework.LEVELS, "maturity": framework.MATURITY,
            "scenarios": framework.SCENARIOS, "stakeholder_groups": framework.STAKEHOLDER_GROUPS,
            "statuses": framework.STATUSES, "goal_profiles": framework.GOAL_PROFILES, "benchmark_levels": framework.BENCHMARK_LEVELS, "methodology_benchmarks": framework.METHODOLOGY_BENCHMARKS, "field_explainers": framework.FIELD_EXPLAINERS, "evidence_types": framework.EVIDENCE_TYPES, "stances": framework.STANCES,
            "climate_objectives": framework.CLIMATE_OBJECTIVES, "ctcn_pow_areas": framework.CTCN_POW_AREAS, "ctcn_enablers": framework.CTCN_ENABLERS,
            "ta_modalities": framework.TA_MODALITIES, "ta_timeframes": framework.TA_TIMEFRAMES, "deliverable_templates": framework.DELIVERABLE_TEMPLATES,
            "gender_options": framework.GENDER_OPTIONS, "nda_statuses": framework.NDA_STATUSES,
            "attachment_categories": framework.ATTACHMENT_CATEGORIES, "barrier_categories": framework.BARRIER_CATEGORIES,
            "item_statuses": framework.ITEM_STATUSES, "candidate_countries": framework.CANDIDATE_COUNTRIES,
            "portfolio_tags": framework.PORTFOLIO_TAGS, "methods": references.METHODS, "follow_on_routes": references.ui_routes(), "workshop_input": references.WORKSHOP_INPUT,
            "water_resilience_steep": framework.WATER_RESILIENCE_STEEP,
            "max_high": framework.MAX_HIGH, "stages": framework.STAGES, "ai_enabled": ai.enabled()}


def check_valid(d):
    try:
        errs = model.validate(d)
    except (AttributeError, TypeError, KeyError, ValueError) as e:
        errs = [f"malformed document: {e}"]
    if errs: raise Err(400, "validation failed", {"errors": errs})


class Store:
    def __init__(self, root):
        self.root = root
        os.makedirs(root, exist_ok=True)

    def path(self, pid):
        if not ID.fullmatch(pid): raise Err(404, "no such project")
        return os.path.join(self.root, pid + ".json")

    def list(self):
        out = []
        for n in sorted(os.listdir(self.root)):
            if n.endswith(".json"):
                d = self.get(n[:-5])
                m = d["meta"]
                # Older stores predate the explicit flag; hide only their illustrative seed cases.
                if d.get("legacy") or (n[:-5] in LEGACY_SEED_IDS and m.get("illustrative")): continue
                out.append({"id": n[:-5], "geo_level": d["geo_level"], "geo_name": d.get("geo_name", ""), "parent_project_id": d.get("parent_project_id"), **{k: m.get(k) for k in ("country", "sector", "status", "illustrative")}})
        return sorted(out, key=lambda p: (p["country"] != "Montenegro", p["country"], {"national":0,"regional":1,"city":2}[p["geo_level"]], p["id"]))

    def get(self, pid):
        p = self.path(pid)
        if not os.path.exists(p): raise Err(404, "no such project")
        with open(p, encoding="utf-8") as f:
            d = copy_text.clean(json.load(f))
        return model.migrate(d) if model.is_legacy(d) else model.migrate_functions(d)

    def put(self, pid, d):
        check_valid(d)
        # Validate the whole local hierarchy before writing, including existing children.
        docs = {n[:-5]: self.get(n[:-5]) for n in os.listdir(self.root) if n.endswith(".json") and n[:-5] != pid}
        docs[pid] = d
        ranks = {"national": 0, "regional": 1, "city": 2}
        for child_id, child in docs.items():
            parent_id = child.get("parent_project_id")
            if not parent_id: continue
            parent = docs.get(parent_id)
            if not parent or parent_id == child_id: raise Err(400, "parent_project_id must reference another existing project")
            if ranks[parent.get("geo_level", "national")] >= ranks[child.get("geo_level", "national")]:
                raise Err(400, "parent must have a broader geographic level")
            if any(parent["meta"][k] != child["meta"][k] for k in ("country", "sector")):
                raise Err(400, "parent must have the same country and sector")
        tmp = self.path(pid) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump(d, f, indent=1, ensure_ascii=False)
        os.replace(tmp, self.path(pid))  # atomic: never leaves a half-written project


def seed(store):
    """Add missing current examples to any store; never overwrite user work."""
    for source in SEEDS:
        if not os.path.exists(source): continue
        with open(source, encoding="utf-8") as f: d = json.load(f)
        pid = model.project_id(d["meta"]["country"], d["meta"]["sector"], d.get("geo_level", "national"), d.get("geo_name", ""))
        if not os.path.exists(store.path(pid)):
            if d["meta"].get("illustrative"): d["meta"]["example_data"] = True
            store.put(pid, model.migrate_functions(d))


def route(store, method, path, body):
    """Return (status, content_type, payload). payload is str or JSON-able."""
    parts = [p for p in path.split("/") if p]
    if method == "GET" and path in STATIC:
        name, ctype = STATIC[path]
        with open(os.path.join(WEB, name), encoding="utf-8") as f: return 200, ctype, f.read()
    if method == "GET" and path.startswith("/assets/"):
        import mimetypes
        from pathlib import Path
        root = Path(WEB).resolve()
        target = (root / path.lstrip("/")).resolve()
        if root / "assets" not in target.parents or not target.is_file(): raise Err(404, "asset not found")
        return 200, mimetypes.guess_type(str(target))[0] or "application/octet-stream", target.read_bytes()
    if method == "GET" and path == "/toolkit": return 200, "text/html", render.toolkit_html()
    if parts[:1] != ["api"]: raise Err(404, "not found")
    parts = parts[1:]
    if method == "GET" and parts == ["evidence-citations"]: return 200, "text/plain", (public_evidence.DATA / "CITATIONS.md").read_text()
    if parts == ["framework"] and method == "GET": return 200, None, framework_json()
    if parts == ["technologies"] and method == "GET": return 200, None, tipping.catalogue()
    if parts == ["projects"]:
        if method == "GET": return 200, None, store.list()
        if method == "POST":
            if model.is_legacy(body): d = model.migrate(body)
            elif "meta" in body:
                m = body["meta"] if isinstance(body["meta"], dict) else {}
                base = model.new_project(str(m.get("country", "")), m.get("sector"))
                check_valid({**base, **body})
                body = model.migrate_functions(body)
                d = {**base, **body}
                for sub in ("meta", "multilevel", "maturity", "workshops"):
                    if isinstance(body.get(sub), dict):
                        d[sub] = {**base[sub], **body[sub]}
            else:
                if body.get("sector") not in framework.SECTORS or not str(body.get("country", "")).strip():
                    raise Err(400, "country and a valid sector are required")
                d = model.new_project(body["country"].strip(), body["sector"], geo_level=body.get("geo_level", "national"), geo_name=body.get("geo_name", ""), parent_project_id=body.get("parent_project_id"))
            check_valid(d)
            pid = model.project_id(d["meta"]["country"], d["meta"]["sector"], d.get("geo_level", "national"), d.get("geo_name", ""))
            if os.path.exists(store.path(pid)): raise Err(409, f"project {pid} already exists")
            d["audit"].append({"at": model.now(), "action": "created"})
            store.put(pid, d)
            return 201, None, {"id": pid, "project": d}
    if not parts or parts[0] != "projects" or len(parts) < 2: raise Err(404, "not found")
    pid, rest = parts[1], parts[2:]
    d = store.get(pid)
    if not rest:
        if method == "GET": return 200, None, d
        if method == "PUT":
            if d["meta"].get("example_data") and isinstance(body.get("meta"), dict) and body["meta"].get("illustrative") is False:
                raise Err(400, "Example data must remain illustrative")
            for k in EDITABLE:
                if k in body: d[k] = body[k]
            if isinstance(body.get("meta"), dict):
                d["meta"].update({k: v for k, v in body["meta"].items() if k in ("country", "illustrative")})
            if isinstance(body.get("workshops"), dict) and isinstance(body["workshops"].get("log"), list):
                d["workshops"]["log"] = body["workshops"]["log"]
            d["meta"]["version"] = d["meta"].get("version", 1) + 1
            store.put(pid, d)
            return 200, None, d
    if method == "GET" and rest == ["public-evidence"]: return 200, None, public_evidence.pack(d)
    if method == "GET" and rest == ["good-practices"]: return 200, None, good_practices.for_project(d)
    if method == "POST" and rest == ["good-practices"]:
        doc = body if isinstance(body, dict) and body.get("functions") else d
        return 200, None, good_practices.for_project(doc)
    if method == "GET" and rest == ["progression-qa"]: return 200, None, progression_qa.run(d)
    if method == "POST" and rest == ["progression-qa"]:
        doc = body if isinstance(body, dict) and body.get("functions") else d
        return 200, None, progression_qa.run(doc)
    if method == "GET" and rest == ["context"]: return 200, None, {"climate_neutrality": context.green_pathway(d), "related_eu_jrc": context.related_work(d), "blocking_mechanisms": decisions.mechanisms(d), "inducing_mechanisms": decisions.inducing_mechanisms(d)}
    if method == "GET" and rest == ["ctcn"]: return 200, None, ctcn.generate(d)
    if method == "POST" and rest == ["ctcn"]:
        doc = body if isinstance(body, dict) and body.get("functions") else d
        return 200, None, ctcn.generate(doc)
    if method == "GET" and rest == ["applications"]: return 200, None, applications.bundle(d)
    if method == "POST" and rest == ["applications"]:
        doc = body if isinstance(body, dict) and body.get("functions") else d
        return 200, None, applications.bundle(doc)
    if method == "GET" and rest == ["divergence"]: return 200, None, model.divergence(d)
    if method == "POST" and rest == ["divergence"]:
        doc = body if isinstance(body, dict) and body.get("functions") else d
        return 200, None, model.divergence(doc)
    if method == "GET" and rest == ["validate"]: return 200, None, {"errors": model.validate(d)}
    if method == "GET" and rest == ["diff"]:
        ws = d["workshops"]
        if not (ws.get("ws1") and ws.get("ws2")): raise Err(409, "both ws1 and ws2 must be frozen")
        return 200, None, model.diff(ws["ws1"]["data"], ws["ws2"]["data"])
    if method == "GET" and len(rest) == 2 and rest[0] == "export" and rest[1] in EXPORTS:
        kind = rest[1]
        text = {"json": lambda: json.dumps(d, indent=1, ensure_ascii=False), "csv": lambda: render.portfolio_csv(d),
                "functions.csv": lambda: render.functions_csv(d), "report.md": lambda: render.report_md(d),
                "report.html": lambda: render.report_html(d), "map.svg": lambda: render.svg_map(d),
                "ctcn-audit.json": lambda: json.dumps(ctcn.generate(d), indent=2, ensure_ascii=False),
                "catalyst-i.md": lambda: render.catalyst_md(d, "I"),
                "catalyst-ii.md": lambda: render.catalyst_md(d, "II"),
                "catalyst-i.json": lambda: json.dumps(render.catalyst(d, "I"), indent=2),
                "catalyst-ii.json": lambda: json.dumps(render.catalyst(d, "II"), indent=2),
                "ctcn.md": lambda: render.ctcn_md(d),
                "ctcn.docx": lambda: docx_export.ctcn_docx(d),
                **{f"app-{wid}.md": (lambda w=wid: applications.markdown(d, w)) for wid in applications.SUPPORTED_IDS},
                **{f"app-{wid}.docx": (lambda w=wid: docx_export.application_docx(d, w)) for wid in applications.SUPPORTED_IDS}}[kind]()
        return 200, EXPORTS[kind], text
    if method == "POST" and len(rest) == 2 and rest[0] == "snapshot":
        try: model.snapshot(d, rest[1], body.get("note", ""))
        except ValueError as e: raise Err(409, str(e))
        store.put(pid, d)
        return 200, None, d
    if method == "POST" and rest == ["stress"]:
        d["stress_results"] = stress.run(d)
        d["audit"].append({"at": model.now(), "action": "stress test run"})
        store.put(pid, d)
        return 200, None, d["stress_results"]
    if method == "POST" and rest == ["ai"]:
        provider = ai.get_provider()
        if provider is None: raise Err(404, "AI layer is off (set NSI_AI_URL)")
        if body.get("kind", "catalyst_i") not in ai.KINDS: raise Err(400, "AI is available only for catalyst_i, catalyst_ii, or progression_qa")
        try: item = ai.draft(d, provider, body.get("kind", "catalyst_i"))
        except OSError as e: raise Err(502, f"AI provider error: {e}")
        store.put(pid, d)
        return 200, None, item
    if method == "POST" and len(rest) == 3 and rest[0] == "ai" and rest[2] in ("accept", "reject"):
        try: item = ai.decide(d, rest[1], rest[2] + "ed", body.get("by", ""))
        except KeyError: raise Err(404, "no such draft")
        except ValueError as e: raise Err(409, str(e))
        store.put(pid, d)
        return 200, None, item
    if method == "POST" and rest == ["internal_review"]:
        by = body.get("by", "")
        by = by.strip() if isinstance(by, str) else ""
        if not by: raise Err(400, "reviewer name is required")
        if not d["workshops"].get("ws2"): raise Err(409, "freeze ws2 before validation")
        d["meta"].update(status="reviewed", reviewed_by=by)
        d["audit"].append({"at": model.now(), "action": "internal review (not NDE sign-off)", "by": by})
        store.put(pid, d)
        return 200, None, d
    raise Err(404, "not found")


LOGIN_HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>TEC NSI Accelerator Preview Login</title><style>body{font-family:system-ui,sans-serif;background:#f3f6f7;color:#17313c;display:grid;place-items:center;min-height:100vh;margin:0}main{background:#fff;border:1px solid #d5e0e4;border-radius:10px;padding:28px;max-width:420px;width:92%;box-shadow:0 6px 24px rgba(0,62,81,.08)}h1{margin:0 0 8px;font-size:20px;color:#003e51}p{margin:0 0 16px;font-size:14px;color:#4a4f5a}label{display:block;font-weight:700;font-size:14px;margin-bottom:6px}input{width:100%;box-sizing:border-box;padding:10px;font-size:16px;border:1px solid #4a4f5a;border-radius:6px;margin-bottom:14px}button{background:#003e51;color:#fff;border:0;border-radius:6px;padding:10px 18px;font-size:15px;font-weight:700;cursor:pointer}.err{color:#b42318;font-weight:700;margin-bottom:10px}</style></head><body><main><h1>TEC NSI Accelerator Preview</h1><p>Gated prototype for UNFCCC TEC, EC JRC and NDE review. Enter the shared access code provided separately.</p>%ERR%<form method="post" action="/login"><label for="code">Access code</label><input id="code" name="code" type="password" required autofocus><button type="submit">Enter preview</button></form></main></body></html>"""


def _allowed_hosts(port):
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    raw = os.environ.get("NSI_PUBLIC_HOST", "")
    for item in raw.split(","):
        h = item.strip().lower()
        if h:
            hosts.add(h)
            hosts.add(f"{h}:{port}")
    return hosts


def _allowed_origins(hosts):
    origins = set()
    for h in hosts:
        origins.add("http://" + h)
        origins.add("https://" + h)
    return origins


def _check_access(headers):
    allow = [e.strip().lower() for e in os.environ.get("NSI_ACCESS_ALLOWLIST", "").split(",") if e.strip()]
    if allow:
        email = (headers.get("Cf-Access-Authenticated-User-Email") or "").strip().lower()
        if not email or email not in allow:
            raise Err(403, "Access restricted to allowlisted review emails")
    code = os.environ.get("NSI_ACCESS_CODE", "").strip()
    if code:
        hdr = (headers.get("X-NSI-Access") or "").strip()
        if hdr and hmac.compare_digest(hdr, code):
            return
        cookie_hdr = headers.get("Cookie") or ""
        jar = SimpleCookie()
        try:
            jar.load(cookie_hdr)
        except Exception:
            pass
        val = jar["nsi_access"].value if "nsi_access" in jar else ""
        if val and hmac.compare_digest(val, code):
            return
        raise Err(401, "Access code required")


def make_handler(store):
    class H(BaseHTTPRequestHandler):
        def _send(self, code, ctype, payload, extra_headers=None):
            data = payload if isinstance(payload, bytes) else (payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)).encode()
            self.send_response(code)
            ct = ctype or "application/json"
            is_bin = isinstance(payload, bytes) and ct == DOCX_MIME
            self.send_header("Content-Type", ct if is_bin else (ct + "; charset=utf-8"))
            self.send_header("Content-Length", str(len(data)))
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def _go(self, method):
            req_path = urlparse(self.path).path
            if method == "GET" and req_path == "/healthz":
                return self._send(200, "application/json", {"ok": True})
            try:
                port = self.server.server_address[1]
                hosts = _allowed_hosts(port)
                if self.headers.get("Host", "").lower() not in hosts:
                    raise Err(403, "Host is not an allowed local address")
                if req_path == "/login" and os.environ.get("NSI_ACCESS_CODE", "").strip():
                    if method == "GET":
                        return self._send(200, "text/html", LOGIN_HTML.replace("%ERR%", ""))
                    if method == "POST":
                        n = int(self.headers.get("Content-Length") or 0)
                        raw = self.rfile.read(min(n, 4096)).decode("utf-8", "replace") if n else ""
                        ctype = self.headers.get_content_type()
                        supplied = ""
                        if ctype == "application/json":
                            try: supplied = str(json.loads(raw).get("code", "")).strip()
                            except ValueError: supplied = ""
                        else:
                            supplied = (parse_qs(raw).get("code") or [""])[0].strip()
                        expected = os.environ.get("NSI_ACCESS_CODE", "").strip()
                        if supplied and hmac.compare_digest(supplied, expected):
                            secure = "; Secure" if os.environ.get("NSI_PUBLIC_HOST", "").strip() else ""
                            cookie = f"nsi_access={expected}; HttpOnly; SameSite=Lax; Path=/{secure}"
                            if ctype == "application/json":
                                return self._send(200, "application/json", {"ok": True}, {"Set-Cookie": cookie})
                            return self._send(302, "text/plain", "Redirecting", {"Location": "/", "Set-Cookie": cookie})
                        return self._send(401, "text/html", LOGIN_HTML.replace("%ERR%", '<p class="err">Invalid access code.</p>'))
                try:
                    _check_access(self.headers)
                except Err as auth_err:
                    if auth_err.code == 401 and method == "GET" and not req_path.startswith("/api/"):
                        return self._send(302, "text/plain", "Login required", {"Location": "/login"})
                    raise
                if method in ("PUT", "POST"):
                    origin = self.headers.get("Origin")
                    if origin is not None and origin not in _allowed_origins(hosts):
                        raise Err(403, "Origin is not an allowed local origin")
                    if self.headers.get_content_type() != "application/json":
                        raise Err(415, "Content-Type must be application/json")
                n = int(self.headers.get("Content-Length") or 0)
                if n > MAX_BODY: raise Err(413, "request too large")
                body = {}
                if n:
                    try: body = json.loads(self.rfile.read(n))
                    except ValueError: raise Err(400, "body must be JSON")
                    if not isinstance(body, dict): raise Err(400, "body must be a JSON object")
                with LOCK:
                    code, ctype, payload = route(store, method, req_path, body)
            except Err as e:
                code, ctype, payload = e.code, None, {"error": e.msg, **e.extra}
            except Exception as e:  # never drop the connection without a response
                code, ctype, payload = 500, None, {"error": f"{type(e).__name__}: {e}"}
            self._send(code, ctype, payload)

        def do_GET(self): self._go("GET")
        def do_PUT(self): self._go("PUT")
        def do_POST(self): self._go("POST")
        def log_message(self, *a): pass

    return H


def make_server(port=8765, data=None, host="127.0.0.1"):
    store = Store(data or os.environ.get("NSI_DATA_DIR") or DEFAULT_DATA)
    seed(store)
    return ThreadingHTTPServer((host, port), make_handler(store))


def serve(port=8765, data=None, host="127.0.0.1"):
    srv = make_server(port, data, host=host)
    print(f"NSI app on http://{host}:{srv.server_address[1]}  (AI layer {'on' if ai.enabled() else 'off'}; Ctrl+C to stop)")
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
