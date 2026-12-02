"""Layer B: optional LLM drafts. Off unless NSI_AI_URL is set (a URL or a preset name).
One OpenAI-compatible adapter over urllib; presets are just config. Only the stub is tested (MVP).
Every line of a draft must end with [Source: <field path or evidence ID>, ...]; uncited drafts are rejected.
Drafts sit in ai_drafts as pending until a person accepts or rejects them."""
import json, os, re, urllib.request
from pathlib import Path
SCHEMA = json.loads(Path(__file__).with_name("catalyst.schema.json").read_text())
from .model import now
from . import stress, progression_qa

PRESETS = {
    "ollama": {"url": "http://localhost:11434/v1/chat/completions", "model": "llama3.1"},
    "claude": {"url": "https://api.anthropic.com/v1/chat/completions", "model": "claude-sonnet-5-5"},
    "gemini": {"url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "model": "gemini-2.5-flash"},
}
KINDS = {
    "catalyst_i": "Assessment -> Catalyst Plan (I), input to JRC Workshop 1. Use structure, functions, evidence and coverage gaps.",
    "catalyst_ii": "Stress-test -> Catalyst Plan (II), input to JRC Workshop 2. Use fresh deterministic stress results to refine the portfolio.",
    "progression_qa": "Stage 1 -> Stage 2 -> Stage 3 semantic QA. Check whether Stage 2 portfolio items truly address Stage 1 severe barriers and resistant actors, whether international suggestions are adapted locally, and whether Stage 3 pathways respect maturity sequencing.",
}
SYSTEM = ("You review a National System of Innovation (NSI) mapping for a UNFCCC TEC pilot. Use ONLY the "
          "project JSON, stress-test results and evidence given; you have no web access. Challenge assumptions, "
          "point out gaps and draft short narrative. Write one claim per line. End every line with "
          "[Source: <ref>] where <ref> is a JSON field path such as functions.F3.barriers or portfolio.P2, "
          "or an evidence ID such as E1. Separate several refs with commas. Lines without a valid source are discarded.")
CITE = re.compile(r"\[Source:\s*([^\]]+)\][.\s]*$")


def enabled():
    return bool(os.environ.get("NSI_AI_URL"))


class OpenAICompatible:
    structured_output = True
    def __init__(self, url, model, key=None):
        self.url, self.model, self.key = url, model, key

    def __call__(self, messages):
        req = urllib.request.Request(self.url, json.dumps({"model": self.model, "messages": messages}).encode(),
                                     {"Content-Type": "application/json",
                                      **({"Authorization": f"Bearer {self.key}"} if self.key else {})})
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)["choices"][0]["message"]["content"]


class Stub:
    """Test provider: returns a fixed text."""
    def __init__(self, text):
        self.text = text

    def __call__(self, messages):
        return self.text


def get_provider():
    url = os.environ.get("NSI_AI_URL")
    if not url:
        return None
    p = PRESETS.get(url, {"url": url, "model": None})
    return OpenAICompatible(p["url"], os.environ.get("NSI_AI_MODEL") or p["model"], os.environ.get("NSI_AI_KEY"))


def messages(d, stress_results, kind="catalyst_i", qa_report=None):
    ctx = {k: d[k] for k in ("meta", "functions", "multilevel", "maturity", "portfolio", "pathways", "foresight")}
    task = KINDS[kind]
    ctx.update({k: d.get(k) for k in ("geo_level", "geo_name", "parent_project_id", "structure", "sump_stages", "sump_gaps", "assumptions")})
    payload = {"task": kind, "project": ctx, "stress_results": stress_results, "evidence": d.get("evidence", [])}
    if qa_report is not None:
        payload["progression_qa"] = qa_report
    return [{"role": "system", "content": f"{SYSTEM} Task ({kind}): {task}. Return ONLY JSON matching this schema; use sources arrays instead of inline citations: {json.dumps(SCHEMA)}"},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]


def evidence_record(d, ref):
    key = ref.removeprefix("project.").removeprefix("evidence.") if isinstance(ref, str) else ""
    return next((e for e in d.get("evidence", []) if e.get("id") == key), None)


def resolves(d, ref):
    """Only specific diagnostic fields/IDs; never whole or self-referential objects."""
    if not isinstance(ref, str) or not ref: return False
    ref = ref.removeprefix("project.")
    if re.fullmatch(r"(?:evidence\.)?E\d+", ref) and evidence_record(d, ref) is not None: return True
    if re.fullmatch(r"P\d+", ref): ref = "portfolio." + ref
    if re.fullmatch(r"portfolio\.P\d+", ref):
        return any(p.get("id") == ref.split(".")[1] for p in d.get("portfolio", []))
    if re.fullmatch(r"pathways\.PW\d+", ref):
        return any(p.get("id") == ref.split(".")[1] for p in d.get("pathways", []))
    if re.fullmatch(r"progression_qa\.QA-\d{2}", ref):
        cid = ref.split(".")[1]
        return any(c.get("id") == cid for c in progression_qa.run(d).get("checks", []))
    if re.fullmatch(r"sump_gaps\.\d+", ref):
        return int(ref.split(".")[1]) < len(d.get("sump_gaps", []))
    if re.fullmatch(r"stress_results\.[a-z_]+", ref):
        return any(r.get("check") == ref.split(".")[1] for r in stress.run(d))
    if not re.fullmatch(r"functions\.F[1-7]\.[a-zA-Z0-9_.]+", ref): return False
    node = d
    for part in ref.split("."):
        if isinstance(node, dict) and part in node: node = node[part]
        elif isinstance(node, list) and part.isdigit() and int(part) < len(node): node = node[int(part)]
        else: return False
    # A specific scalar or a scalar list (e.g. barrier scores) is a leaf field.
    return not isinstance(node, dict) and (not isinstance(node, list) or all(not isinstance(v, (dict, list)) for v in node))


NUMERIC = re.compile(r"\d|\b(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|hundred|thousand|million|billion)\b", re.I)


def claim_errors(d, text, refs):
    if not refs or not all(resolves(d, ref) for ref in refs): return ["Unresolved or over-broad citation"]
    if NUMERIC.search(text):
        records = [evidence_record(d, ref) for ref in refs]
        if not any(e and isinstance(e.get("url"), str) and e["url"].startswith(("https://", "http://"))
                   and any(isinstance(e.get(k), str) and e[k].strip() and not e[k].startswith("[") for k in ("accessed", "date")) for e in records):
            return ["Numeric claim requires evidence with a source URL and accessed/date"]
    return []


def accepted_is_valid(d, item):
    if item.get("status") != "accepted" or (not isinstance(item.get("decided_by"), str) or not item["decided_by"].strip()): return False
    if not item.get("text", "").strip() or check_citations(d, item["text"]): return False
    if item.get("structured") is not None:
        return not validate_output(d, item["structured"], item.get("kind"))
    if item.get("kind") == "catalyst_i" and any("stress_results." in match for line in item["text"].splitlines() for match in CITE.findall(line)): return False
    return True


def check_citations(d, text):
    """Return the list of uncited or badly cited lines (empty = every claim is cited)."""
    bad = []
    for line in text.splitlines():
        line = line.strip()
        if not line or (line.startswith("#") and not NUMERIC.search(line)):
            continue
        m = CITE.search(line)
        refs = [r.strip() for r in m.group(1).split(",")] if m else []
        if claim_errors(d, line[:m.start()] if m else line, refs):
            bad.append(line)
    return bad


def validate_output(d, obj, kind):
    """Strict stdlib validator for catalyst.schema.json plus resolvable source IDs."""
    if not isinstance(obj, dict) or set(obj) != {"kind", "claims"} or obj.get("kind") != kind:
        return ["Expected exactly kind and claims with matching Catalyst stage"]
    claims = obj["claims"]
    if not isinstance(claims, list) or not 1 <= len(claims) <= 30:
        return ["Expected 1-30 claims"]
    errors = []
    for claim in claims:
        if not isinstance(claim, dict) or set(claim) != {"text", "sources"}:
            errors.append("Claim must contain exactly text and sources"); continue
        text, refs = claim["text"], claim["sources"]
        if not isinstance(text, str) or not text.strip() or len(text) > 2000 or "\n" in text or "\r" in text:
            errors.append("Claim text must be a single nonempty line up to 2000 characters")
        if (not isinstance(refs, list) or not 1 <= len(refs) <= 20
            or any(not isinstance(r, str) or not r.strip() or not resolves(d, r) for r in refs)):
            errors.append("Claim sources must resolve to current diagnostic fields")
        elif isinstance(text, str) and claim_errors(d, text, refs): errors.extend(claim_errors(d, text, refs))
        elif len(refs) != len(set(refs)): errors.append("Duplicate sources")
        elif kind == "catalyst_i" and any(r.removeprefix("project.").startswith("stress_results") for r in refs):
            errors.append("Catalyst I cannot cite stress-test results")
    return errors


def draft(d, provider, kind="catalyst_i"):
    """Ask the provider for a draft and append it to d['ai_drafts'] (pending, or rejected if uncited)."""
    if kind not in KINDS: raise ValueError("AI is available only for catalyst_i, catalyst_ii, or progression_qa")
    sr = stress.run(d) if kind in ("catalyst_ii", "progression_qa") else []
    qa = progression_qa.run(d) if kind == "progression_qa" else None
    text = provider(messages(d, sr, kind, qa_report=qa))
    obj = None
    schema_errors = []
    if getattr(provider, "structured_output", False) or text.lstrip().startswith("{"):
        try:
            obj = json.loads(text)
            schema_errors = validate_output(d, obj, kind)
        except (ValueError, TypeError): schema_errors = ["Provider output must be valid Catalyst JSON"]
        if not schema_errors:
            text = "\n".join(c["text"] + " [Source: " + ", ".join(c["sources"]) + "]" for c in obj["claims"])
    bad = schema_errors or check_citations(d, text)
    if not text.strip(): bad = ["(empty output)"]
    item = {"id": f"D{len(d['ai_drafts']) + 1}", "kind": kind, "created": now(), "text": text,
            "status": "rejected" if bad else "pending", "uncited": bad, "structured": obj, "schema_errors": schema_errors, "review_is_nde_signoff": False}
    d["ai_drafts"].append(item)
    d["audit"].append({"at": now(), "action": f"ai draft {item['id']} {item['status']}"})
    return item


def decide(d, draft_id, decision, by=""):
    """A person accepts or rejects a pending draft."""
    if decision not in ("accepted", "rejected"): raise ValueError("decision must be accepted or rejected")
    if decision == "accepted" and (not isinstance(by, str) or not by.strip()): raise ValueError("reviewer name is required")
    item = next((x for x in d["ai_drafts"] if x["id"] == draft_id), None)
    if item is None: raise KeyError(draft_id)
    if item["status"] != "pending": raise ValueError(f"draft {draft_id} is {item['status']}, not pending")
    if decision == "accepted" and (check_citations(d, item["text"]) or (item.get("structured") is not None and validate_output(d, item["structured"], item.get("kind")))):
        raise ValueError("draft citations or schema are no longer valid")
    item["status"], item["decided_by"], item["decided_at"] = decision, by, now()
    d["audit"].append({"at": now(), "action": f"ai draft {draft_id} {decision}", "by": by})
    return item
