"""Shared helpers for the web-app tests (not a test module)."""
import copy, json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "tool"))
from nsi_tool import model  # noqa: E402

EXAMPLES = os.path.join(ROOT, "examples")


def load(name):
    with open(os.path.join(EXAMPLES, name), encoding="utf-8") as f:
        d = json.load(f)
    return model.migrate_functions(d) if "meta" in d else d


def item(pid, element="Knowledge", cell="Services", functions=("F1",), level="niche", shocks=()):
    # Knowledge / Services match no scenario affinity, so only explicit shocks hit this item.
    return {"id": pid, "name": pid, "element": element, "cell": cell, "functions": list(functions), "level": level,
            "owner": "", "status": "proposed", "source": "test", "shocks": list(shocks)}


def base(high=("F1", "F3")):
    """Minimal valid project: given High functions, everything else Medium, empty portfolio."""
    d = model.new_project("Testland", "energy_storage")
    for f in high:
        d["functions"][f]["priority"] = "High"
    return d


def clone(d):
    return copy.deepcopy(d)
