import json
from .framework import FUNCTIONS, LEVERS, INSTRUMENTS, SECTORS, MAX_HIGH

def validate(d):
    errs = []
    if d.get("sector") not in SECTORS: errs.append(f"sector must be one of {list(SECTORS)}")
    pr = d.get("priorities", {})
    if set(pr) != set(FUNCTIONS): errs.append("priorities must cover F1-F7")
    if sum(v == "High" for v in pr.values()) > MAX_HIGH: errs.append(f"at most {MAX_HIGH} High priorities")
    for f, scores in d.get("barriers", {}).items():
        if any(not 0 <= s <= 3 for s in scores): errs.append(f"{f}: barrier scores 0 (none)..3 (severe)")
    return errs

def analyse(d):
    rows = []
    for f, (name, qs) in FUNCTIONS.items():
        sc = d.get("barriers", {}).get(f, [])
        sev = round(sum(sc) / (3 * len(sc)), 2) if sc else None
        w = {"High": 3, "Medium": 2, "Low": 1}[d["priorities"][f]]
        rows.append({"id": f, "name": name, "priority": d["priorities"][f], "severity": sev,
                     "score": round(w * (sev if sev is not None else 0.5), 2),
                     "binding": [q for q, s in zip(qs, sc) if s >= 2]})
    rows.sort(key=lambda r: -r["score"])
    return rows

def plan_md(d):
    rows = analyse(d); s = SECTORS[d["sector"]]
    out = [f"# Catalyst Action Plan: {d['country']}, {s[0]}", "",
           f"*Why this sector:* {s[1]}", "",
           "> Draft for NDE validation. Supports, does not replace, country ownership and CTCN review.", "",
           "## 1. NSI function diagnosis", "", "| Function | Priority | Barrier severity | Score |", "|---|---|---|---|"]
    out += [f"| {r['id']} {r['name']} | {r['priority']} | {r['severity'] if r['severity'] is not None else 'n/a'} | {r['score']} |" for r in rows]
    out += ["", "## 2. Binding constraints (evidence = your answers)", ""]
    for r in rows:
        for b in r["binding"]: out.append(f"- **{r['id']}**: not met: _{b}_")
    out += ["", "## 3. Portfolio of interventions", ""]
    for i, r in enumerate(rows[:3], 1):
        out.append(f"{i}. **{r['id']} {r['name']}**: {INSTRUMENTS[r['id']]} (levers: {', '.join(LEVERS[r['id']])})")
    if d.get("context"): out += ["", "## 4. Local context", "", d["context"]]
    out += ["", "## 5. Next steps", "", "- Validate in a stakeholder workshop (sensemaking & co-creation)",
            "- Link to NDC / TNA / LT-LEDS targets", "- Draft a CTCN technical-assistance request via the NDE"]
    return "\n".join(out) + "\n"

def run(path, out=None, fmt="md"):
    from . import model
    with open(path, encoding="utf-8") as f: d = json.load(f)
    e = model.validate(d)
    if e: raise SystemExit("Invalid input:\n- " + "\n- ".join(e))
    d = model.to_legacy(model.migrate(d)) if model.is_legacy(d) else model.to_legacy(model.migrate_functions(d))
    text = plan_md(d) if fmt == "md" else json.dumps(analyse(d), indent=2)
    if out: open(out, "w").write(text)
    return text
