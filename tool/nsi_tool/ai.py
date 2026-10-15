"""Layer B: optional LLM drafts. Off unless NSI_AI_URL is set (a URL or a preset name).
One OpenAI-compatible adapter over urllib; presets are just config. Only the stub is tested (MVP).
Every line of a draft must end with [Source: <field path or evidence ID>, ...]; uncited drafts are rejected.
Drafts sit in ai_drafts as pending until a person accepts or rejects them."""
import json, os, re, urllib.request
from .model import now

PRESETS = {
    "ollama": {"url": "http://localhost:11434/v1/chat/completions", "model": "llama3.1"},
    "claude": {"url": "https://api.anthropic.com/v1/chat/completions", "model": "claude-sonnet-5-5"},
    "gemini": {"url": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "model": "gemini-2.5-flash"},
}
SYSTEM = ("You review a National System of Innovation (NSI) mapping for a UNFCCC TEC pilot. Use ONLY the "
          "project JSON, stress-test results and evidence given; you have no web access. Challenge assumptions, "
          "point out gaps and draft short narrative. Write one claim per line. End every line with "
          "[Source: <ref>] where <ref> is a JSON field path such as functions.F3.barriers or portfolio.P2, "
          "or an evidence ID such as E1. Separate several refs with commas. Lines without a valid source are discarded.")
CITE = re.compile(r"\[Source:\s*([^\]]+)\]\s*$")


def enabled():
    return bool(os.environ.get("NSI_AI_URL"))


class OpenAICompatible:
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


def messages(d, stress_results):
    ctx = {k: d[k] for k in ("meta", "functions", "multilevel", "maturity", "portfolio", "pathways", "foresight")}
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": json.dumps({"project": ctx, "stress_results": stress_results,
                                                    "evidence": d.get("evidence", [])}, ensure_ascii=False)}]


def resolves(d, ref):
    if ref in {e.get("id") for e in d.get("evidence", [])}:
        return True
    node = d
    for part in ref.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        elif isinstance(node, list):
            node = next((x for x in node if isinstance(x, dict) and x.get("id") == part), None)
            if node is None: return False
        else:
            return False
    return True


def check_citations(d, text):
    """Return the list of uncited or badly cited lines (empty = every claim is cited)."""
    bad = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = CITE.search(line)
        refs = [r.strip() for r in m.group(1).split(",")] if m else []
        if not refs or not all(resolves(d, r) for r in refs):
            bad.append(line)
    return bad


def draft(d, provider, kind="challenge"):
    """Ask the provider for a draft and append it to d['ai_drafts'] (pending, or rejected if uncited)."""
    text = provider(messages(d, d.get("stress_results", [])))
    bad = check_citations(d, text)
    if not text.strip(): bad = ["(empty output)"]
    item = {"id": f"D{len(d['ai_drafts']) + 1}", "kind": kind, "created": now(), "text": text,
            "status": "rejected" if bad else "pending", "uncited": bad}
    d["ai_drafts"].append(item)
    d["audit"].append({"at": now(), "action": f"ai draft {item['id']} {item['status']}"})
    return item


def decide(d, draft_id, decision, by=""):
    """A person accepts or rejects a pending draft."""
    if decision not in ("accepted", "rejected"): raise ValueError("decision must be accepted or rejected")
    item = next((x for x in d["ai_drafts"] if x["id"] == draft_id), None)
    if item is None: raise KeyError(draft_id)
    if item["status"] != "pending": raise ValueError(f"draft {draft_id} is {item['status']}, not pending")
    item["status"], item["decided_by"], item["decided_at"] = decision, by, now()
    d["audit"].append({"at": now(), "action": f"ai draft {draft_id} {decision}", "by": by})
    return item
