"""Local JSON API + static web UI. Run: python -m nsi_tool serve [--port 8765] [--data DIR].
Binds to localhost only; one JSON file per project in the data directory."""
import json, os, re, shutil, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from . import framework, model, stress, render, ai

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "web")
REPO = os.path.dirname(os.path.dirname(HERE))
DEFAULT_DATA = os.path.join(REPO, "data", "projects")
SEEDS = [os.path.join(REPO, "examples", n) for n in ("gambia_energy_storage_v2.json", "chile_energy_storage.json")]
STATIC = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"), "/app.css": ("app.css", "text/css")}
# Fields a client may edit with PUT. Snapshots, stress results, AI drafts, audit and status are server-managed.
EDITABLE = ["functions", "multilevel", "maturity", "portfolio", "pathways", "foresight", "evidence"]
EXPORTS = {"json": "application/json", "csv": "text/csv", "functions.csv": "text/csv", "report.md": "text/markdown",
           "report.html": "text/html", "map.svg": "image/svg+xml", "ctcn.md": "text/markdown"}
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
            "statuses": framework.STATUSES, "evidence_types": framework.EVIDENCE_TYPES, "stances": framework.STANCES,
            "item_statuses": framework.ITEM_STATUSES, "candidate_countries": framework.CANDIDATE_COUNTRIES,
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
                m = self.get(n[:-5])["meta"]
                out.append({"id": n[:-5], **{k: m.get(k) for k in ("country", "sector", "status", "illustrative")}})
        return out

    def get(self, pid):
        p = self.path(pid)
        if not os.path.exists(p): raise Err(404, "no such project")
        with open(p, encoding="utf-8") as f: return json.load(f)

    def put(self, pid, d):
        check_valid(d)
        tmp = self.path(pid) + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f: json.dump(d, f, indent=1, ensure_ascii=False)
        os.replace(tmp, self.path(pid))  # atomic: never leaves a half-written project


def seed(store):
    """Empty data dir: copy the illustrative fixtures so the app has something to open."""
    if not store.list():
        for s in SEEDS:
            if os.path.exists(s):
                with open(s, encoding="utf-8") as f: d = json.load(f)
                shutil.copy(s, store.path(model.project_id(d["meta"]["country"], d["meta"]["sector"])))


def route(store, method, path, body):
    """Return (status, content_type, payload). payload is str or JSON-able."""
    parts = [p for p in path.split("/") if p]
    if method == "GET" and path in STATIC:
        name, ctype = STATIC[path]
        with open(os.path.join(WEB, name), encoding="utf-8") as f: return 200, ctype, f.read()
    if method == "GET" and path == "/toolkit": return 200, "text/html", render.toolkit_html()
    if parts[:1] != ["api"]: raise Err(404, "not found")
    parts = parts[1:]
    if parts == ["framework"] and method == "GET": return 200, None, framework_json()
    if parts == ["consolidated"] and method == "GET":
        docs = [store.get(p["id"]) for p in store.list()]
        try: return 200, "text/markdown", render.consolidated_md(docs)
        except ValueError as e: raise Err(409, str(e))
    if parts == ["projects"]:
        if method == "GET": return 200, None, store.list()
        if method == "POST":
            if model.is_legacy(body): d = model.migrate(body)
            elif "meta" in body:
                m = body["meta"] if isinstance(body["meta"], dict) else {}
                base = model.new_project(str(m.get("country", "")), m.get("sector"))
                d = {**base, **body}
                for sub in ("meta", "multilevel", "maturity", "workshops"):
                    if isinstance(body.get(sub), dict):
                        d[sub] = {**base[sub], **body[sub]}
            else:
                if body.get("sector") not in framework.SECTORS or not str(body.get("country", "")).strip():
                    raise Err(400, "country and a valid sector are required")
                d = model.new_project(body["country"].strip(), body["sector"])
            check_valid(d)
            pid = model.project_id(d["meta"]["country"], d["meta"]["sector"])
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
            for k in EDITABLE:
                if k in body: d[k] = body[k]
            if isinstance(body.get("meta"), dict):
                d["meta"].update({k: v for k, v in body["meta"].items() if k in ("country", "illustrative")})
            if isinstance(body.get("workshops"), dict) and isinstance(body["workshops"].get("log"), list):
                d["workshops"]["log"] = body["workshops"]["log"]
            d["meta"]["version"] = d["meta"].get("version", 1) + 1
            store.put(pid, d)
            return 200, None, d
    if method == "GET" and rest == ["divergence"]: return 200, None, model.divergence(d)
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
                "ctcn.md": lambda: render.ctcn_md(d)}[kind]()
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
        try: item = ai.draft(d, provider, body.get("kind", "challenge"))
        except OSError as e: raise Err(502, f"AI provider error: {e}")
        store.put(pid, d)
        return 200, None, item
    if method == "POST" and len(rest) == 3 and rest[0] == "ai" and rest[2] in ("accept", "reject"):
        try: item = ai.decide(d, rest[1], rest[2] + "ed", body.get("by", ""))
        except KeyError: raise Err(404, "no such draft")
        except ValueError as e: raise Err(409, str(e))
        store.put(pid, d)
        return 200, None, item
    if method == "POST" and rest == ["finalize"]:
        by = str(body.get("by", "")).strip()
        if not by: raise Err(400, "NDE sign-off name is required")
        if not d["workshops"].get("ws2"): raise Err(409, "freeze ws2 before validation")
        d["meta"].update(status="final", signed_off_by=by)
        d["audit"].append({"at": model.now(), "action": "final sign-off", "by": by})
        store.put(pid, d)
        return 200, None, d
    raise Err(404, "not found")


def make_handler(store):
    class H(BaseHTTPRequestHandler):
        def _go(self, method):
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > MAX_BODY: raise Err(413, "request too large")
                body = {}
                if n:
                    try: body = json.loads(self.rfile.read(n))
                    except ValueError: raise Err(400, "body must be JSON")
                    if not isinstance(body, dict): raise Err(400, "body must be a JSON object")
                with LOCK:
                    code, ctype, payload = route(store, method, urlparse(self.path).path, body)
            except Err as e:
                code, ctype, payload = e.code, None, {"error": e.msg, **e.extra}
            except Exception as e:  # never drop the connection without a response
                code, ctype, payload = 500, None, {"error": f"{type(e).__name__}: {e}"}
            data = (payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)).encode()
            self.send_response(code)
            self.send_header("Content-Type", (ctype or "application/json") + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self): self._go("GET")
        def do_PUT(self): self._go("PUT")
        def do_POST(self): self._go("POST")
        def log_message(self, *a): pass

    return H


def make_server(port=8765, data=None, host="127.0.0.1"):
    store = Store(data or os.environ.get("NSI_DATA_DIR") or DEFAULT_DATA)
    seed(store)
    return ThreadingHTTPServer((host, port), make_handler(store))


def serve(port=8765, data=None):
    srv = make_server(port, data)
    print(f"NSI app on http://127.0.0.1:{srv.server_address[1]}  (AI layer {'on' if ai.enabled() else 'off'}; Ctrl+C to stop)")
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
