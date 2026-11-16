"""Outputs: NSI country map (SVG), country report (Markdown/HTML), CTCN draft, CSV, practitioner toolkit."""
import csv, html, io, math, re
from xml.sax.saxutils import escape as esc
from .framework import (FUNCTIONS, PORTFOLIO, SECTORS, PORTFOLIO_GRID, GRID_ROW, LEVELS, MATURITY,
                        SCENARIOS, STAGES, STAKEHOLDER_GROUPS)
from .assess import plan_md
from . import model, ai

COLORS = {"landscape": "#E2E8F0", "regime": "#CBD5E0", "niche": "#C6F6D5"}


def severity(v):
    b = v.get("barriers") or []
    return sum(b) / len(b) if b else 0


def _text(x, y, s, size=11, anchor="start", weight="normal", fill="#1B2A4A"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}" fill="{fill}">{esc(str(s))}</text>')


def _short(s, n=48):
    s = str(s)
    return s if len(s) <= n else s[:n - 1] + "…"


def svg_multilevel(d, x0, y0, w, h):
    out = [_text(x0, y0 - 8, "Multilevel perspective", 14, weight="bold")]
    bh = h / 3
    for k, lvl in enumerate(LEVELS["values"]):
        y = y0 + k * bh
        out.append(f'<rect x="{x0}" y="{y:.1f}" width="{w}" height="{bh - 6:.1f}" rx="8" fill="{COLORS[lvl]}"/>')
        out.append(_text(x0 + 8, y + 16, lvl.capitalize(), 12, weight="bold"))
        entries = d["multilevel"].get(lvl, [])
        for j, e in enumerate(entries[:5]):
            label = {"landscape": lambda e: f"{e.get('trend', '')} ({e.get('direction', '')}, {e.get('horizon', '')})",
                     "regime": lambda e: f"{e.get('actor', '')}: {e.get('role', '')} [{e.get('stance', '')}]",
                     "niche": lambda e: f"{e.get('initiative', '')} ({e.get('function', '')})"}[lvl](e)
            out.append(_text(x0 + 14, y + 32 + j * 14, "• " + _short(label, 70), 10))
        if len(entries) > 5:
            out.append(_text(x0 + w - 8, y + 16, f"+{len(entries) - 5} more", 10, "end"))
    return out


def svg_radar(d, cx, cy, r):
    out = [_text(cx, cy - r - 24, "F1-F7 barrier severity (0-3)", 14, "middle", "bold")]
    fs = list(FUNCTIONS)
    pt = lambda i, v: (cx + r * v / 3 * math.sin(2 * math.pi * i / 7), cy - r * v / 3 * math.cos(2 * math.pi * i / 7))
    for ring in (1, 2, 3):
        pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, ring) for i in range(7)))
        out.append(f'<polygon points="{pts}" fill="none" stroke="#CBD5E0"/>')
    for i, f in enumerate(fs):
        x, y = pt(i, 3)
        out.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="#CBD5E0"/>')
        lx, ly = pt(i, 3.45)
        high = d["functions"][f]["priority"] == "High"
        out.append(_text(lx, ly + 4, f + (" ★" if high else ""), 11, "middle", "bold" if high else "normal"))
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (pt(i, severity(d["functions"][f])) for i, f in enumerate(fs)))
    out.append(f'<polygon points="{pts}" fill="#E53E3E" fill-opacity="0.25" stroke="#C53030" stroke-width="2"/>')
    out.append(_text(cx, cy + r + 34, "★ = High priority", 10, "middle"))
    return out


def svg_heatmap(d, x0, y0, w, h):
    out = [_text(x0, y0 - 8, "Portfolio: 9 elements × 3 grid rows (item count)", 14, weight="bold")]
    lw, cw, rh = 150, (w - 150) / 3, h / 10
    for c in range(3):
        out.append(_text(x0 + lw + c * cw + cw / 2, y0 + rh * 0.7, "Row %d" % (c + 1), 10, "middle", "bold"))
        out.append(_text(x0 + lw + c * cw + cw / 2, y0 + rh * 0.7 + 11, _short(" / ".join(PORTFOLIO_GRID["rows"][c]), 34), 8, "middle"))
    counts = {(e, r): 0 for e in PORTFOLIO for r in range(3)}
    for i in d["portfolio"]:
        counts[(i["element"], GRID_ROW[i["cell"]])] += 1
    mx = max(counts.values()) or 1
    for k, e in enumerate(PORTFOLIO):
        y = y0 + rh * (k + 1)
        out.append(_text(x0 + lw - 6, y + rh / 2 + 4, e, 10, "end"))
        for c in range(3):
            n = counts[(e, c)]
            out.append(f'<rect x="{x0 + lw + c * cw + 2:.1f}" y="{y + 2:.1f}" width="{cw - 4:.1f}" height="{rh - 4:.1f}" '
                       f'fill="#2B6CB0" fill-opacity="{0.08 + 0.85 * n / mx:.2f}" stroke="#E2E8F0"/>')
            if n: out.append(_text(x0 + lw + c * cw + cw / 2, y + rh / 2 + 4, n, 11, "middle", "bold"))
    return out


def svg_timeline(d, x0, y0, w, h):
    out = [_text(x0, y0 - 8, "Transition pathways", 14, weight="bold")]
    pws = d.get("pathways", [])
    if not pws:
        return out + [_text(x0, y0 + 20, "No pathways yet (built in Workshop 2).", 11)]
    rh = min(h / len(pws), 120)
    for k, p in enumerate(pws):
        y = y0 + k * rh
        out.append(_text(x0, y + 14, f"{p.get('id', '')} {p.get('name', '')}", 11, weight="bold"))
        phs = p.get("phases", []) or [{}]
        pw = w / len(phs)
        for j, ph in enumerate(phs):
            x = x0 + j * pw
            out.append(f'<rect x="{x + 2:.1f}" y="{y + 22:.1f}" width="{pw - 14:.1f}" height="{rh - 34:.1f}" rx="8" fill="#EBF8FF" stroke="#2B6CB0"/>')
            if j < len(phs) - 1:
                out.append(f'<path d="M{x + pw - 11:.1f},{y + 22 + (rh - 34) / 2:.1f} l9,0" stroke="#2B6CB0" stroke-width="2"/>')
            out.append(_text(x + 8, y + 38, _short(ph.get("name", ""), 22), 10, weight="bold"))
            out.append(_text(x + 8, y + 54, _short(", ".join(ph.get("items", [])), 26), 10))
    return out


def svg_map(d):
    m = d["meta"]
    title = f"NSI country map: {m['country']}, {SECTORS.get(m['sector'], (m['sector'],))[0]}"
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="820" viewBox="0 0 1000 820" font-family="Helvetica, Arial, sans-serif">',
             '<rect width="1000" height="820" fill="#FFFFFF"/>', _text(20, 28, title, 18, weight="bold")]
    if m.get("illustrative") or m.get("example_data"):
        parts.append(_text(980, 28, "Example data / ILLUSTRATIVE", 12, "end", "bold", "#C53030"))
    parts.append(_text(20, 52, "Input to JRC Workshop 1 / Workshop 2; not a replacement for workshops", 11))
    parts += svg_multilevel(d, 20, 70, 460, 330) + svg_radar(d, 740, 240, 130)
    parts += svg_heatmap(d, 20, 440, 460, 360) + svg_timeline(d, 520, 440, 460, 360)
    return "\n".join(parts + ["</svg>"]) + "\n"


def cell(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def report_md(d):
    m, fs = d["meta"], d["functions"]
    out = [f"# NSI country report: {m['country']}, {SECTORS[m['sector']][0]}", ""]
    if m.get("illustrative") or m.get("example_data"):
        out += ["> **Example data · internal review only (not NDE sign-off).** Illustrative example; not validated country data.", ""]
    from .references import WORKSHOP_INPUT
    out += [WORKSHOP_INPUT, "", f"Geographic level: {d.get('geo_level', 'national')}; area: {d.get('geo_name', '')}; parent: {d.get('parent_project_id') or 'none'}", ""]
    out += [f"Status: **{m['status']}** · version {m.get('version', 1)}" +
            (f" · internally reviewed by {m['reviewed_by']} (not NDE sign-off)" if m.get("reviewed_by") else ""), "",
            f"*Why this sector:* {SECTORS[m['sector']][1]}", "",
            "## 1. NSI functions", "", "| Function | Priority | Barrier severity (0-3) | Maturity | Evidence | Notes |", "|---|---|---|---|---|---|"]
    mat = d.get("maturity") or {}
    for f, v in fs.items():
        out.append(f"| {f} {FUNCTIONS[f][0]} | {v['priority']} | {round(severity(v), 2) if v.get('barriers') else 'n/a'} | "
                   f"{(mat.get('functions') or {}).get(f) or '-'} | {', '.join(v.get('evidence', [])) or '-'} | {cell(v.get('notes', ''))} |")
    prov = " (provisional vocabulary)" if MATURITY["provisional"] else ""
    out += ["", f"System maturity phase: **{mat.get('system') or 'not agreed'}**{prov}", ""]
    div = model.divergence(d)
    if any(r["barrier_means"] or r["priorities"] for r in div):
        out += ["## 2. Stakeholder divergence", "", "| Function | Priorities by group | Mean barrier by group | Spread |", "|---|---|---|---|"]
        for r in div:
            out.append(f"| {r['function']}{' ⚠' if r['flag'] else ''} | {', '.join(f'{g}: {p}' for g, p in r['priorities'].items()) or '-'} | "
                       f"{', '.join(f'{g}: {b}' for g, b in r['barrier_means'].items()) or '-'} | {r['spread']} |")
        out.append("")
    out += ["## 3. Multilevel perspective and foresight", ""]
    for lvl in LEVELS["values"]:
        out.append(f"**{lvl.capitalize()}**")
        out += [f"- {cell(' · '.join(str(v) for k, v in e.items() if v not in ('', None)))}" for e in d["multilevel"].get(lvl, [])] or ["- -"]
        out.append("")
    if d.get("foresight"):
        out.append("**Foresight & anticipation**")
        out += [f"- {cell(' · '.join(str(v) for k, v in e.items() if v not in ('', None)))}" for e in d["foresight"]]
        out.append("")
    out += ["## 4. Portfolio", "", "| ID | Element | Grid cell | Functions | Level | Owner | Status | Source |", "|---|---|---|---|---|---|---|---|"]
    for i in d["portfolio"]:
        out.append(f"| {i['id']} | {i['element']} | {i['cell']} | {', '.join(i.get('functions', []))} | {i['level']} | "
                   f"{cell(i.get('owner', ''))} | {i['status']} | {cell(i.get('source', ''))} |")
    out += ["", "## 5. Transition pathways", ""]
    for p in d.get("pathways", []):
        out.append(f"**{p['id']} {p.get('name', '')}**: " + " → ".join(f"{ph.get('name', '')} ({', '.join(ph.get('items', []))})" for ph in p.get("phases", [])))
    if not d.get("pathways"): out.append("None yet.")
    out += ["", "## 6. Stress test (Layer A)", ""]
    for r in d.get("stress_results", []):
        out.append(f"- **{r['check']}** [{r['severity']}]: {r['explanation']}")
    if not d.get("stress_results"): out.append("Not run yet.")
    acc = [a for a in d.get("ai_drafts", []) if ai.accepted_is_valid(d, a)]
    if acc:
        out += ["", "## 7. Accepted AI-assisted drafts (reviewed by a person)", ""]
        for a in acc: out += [f"*{a['id']} ({a.get('kind', 'challenge')}), accepted by {a.get('decided_by') or 'n/a'}*", "", a["text"], ""]
    ws = d.get("workshops") or {}
    out += ["", "## 8. Impact and learning (WS1 → WS2)", ""]
    if ws.get("ws1") and ws.get("ws2"):
        df = model.diff(ws["ws1"]["data"], ws["ws2"]["data"])
        for c in df["functions"]: out.append(f"- {c['function']} {c['field']}: {c['from']} → {c['to']}")
        for c in df["maturity"]: out.append(f"- maturity {c['scope']}: {c['from']} → {c['to']}")
        for k in ("portfolio", "pathways"):
            for ch in ("added", "removed", "changed"):
                if df[k][ch]: out.append(f"- {k} {ch}: {', '.join(df[k][ch])}")
        for mch in df.get("multilevel", []):
            out.append(f"- multilevel {mch['level']}: {mch['from_count']} → {mch['to_count']} entries")
        if df.get("foresight"): out.append("- foresight updated between WS1 and WS2")
    else:
        out.append("Both workshop snapshots are needed for the diff.")
    for e in ws.get("log", []):
        out.append(f"- *{e.get('at', '')}* {e.get('what', '')}: {e.get('why', '')}")
    out += ["", "## 9. Evidence", ""]
    out += [f"- **{e['id']}** ({e['type']}) {e.get('title', '')}: {e.get('excerpt', '')} Source: {e.get('url', 'not supplied')}; accessed {e.get('accessed', 'not supplied')}." for e in d.get("evidence", [])] or ["None attached."]
    return "\n".join(out) + "\n"


def _inline(s):
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)


def md_to_html(md):
    """Tiny converter for the Markdown subset emitted above (headings, tables, bullets, quotes, paragraphs)."""
    out, table, ul = [], False, False
    for line in md.splitlines():
        if line.startswith("|"):
            if ul: out.append("</ul>"); ul = False
            cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
            if set("".join(cells)) <= set("-:"): continue
            tag = "th" if not table else "td"
            if not table: out.append("<table>"); table = True
            out.append("<tr>" + "".join(f"<{tag}>{_inline(c)}</{tag}>" for c in cells) + "</tr>")
            continue
        if table: out.append("</table>"); table = False
        if line.startswith("- "):
            if not ul: out.append("<ul>"); ul = True
            out.append(f"<li>{_inline(line[2:])}</li>")
            continue
        if ul: out.append("</ul>"); ul = False
        if m := re.match(r"(#+) (.*)", line): out.append(f"<h{len(m[1])}>{_inline(m[2])}</h{len(m[1])}>")
        elif line.startswith("> "): out.append(f"<blockquote>{_inline(line[2:])}</blockquote>")
        elif line.strip(): out.append(f"<p>{_inline(line)}</p>")
    if table: out.append("</table>")
    if ul: out.append("</ul>")
    return "\n".join(out)


PRINT_CSS = ("body{font-family:Helvetica,Arial,sans-serif;color:#1B2A4A;max-width:1000px;margin:2em auto;padding:0 1em}"
             "table{border-collapse:collapse;width:100%;margin:1em 0}th,td{border:1px solid #CBD5E0;padding:4px 6px;"
             "text-align:left;vertical-align:top}th{background:#E2E8F0}blockquote{border-left:4px solid #C53030;"
             "margin:1em 0;padding:.3em 1em;background:#FFF5F5}svg{max-width:100%;height:auto}"
             "@media print{body{margin:0}h2{break-after:avoid}table,svg{break-inside:avoid}}")


def page(title, body):
    return (f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><title>{html.escape(title)}</title>"
            f"<style>{PRINT_CSS}</style></head><body>\n{body}\n</body></html>\n")


def report_html(d):
    md = report_md(d)
    head, _, rest = md.partition("\n")
    return page(head[2:], md_to_html(head) + "\n" + svg_map(d) + "\n" + md_to_html(rest))


def ctcn_md(d):
    from .ctcn import markdown
    return markdown(d)


def portfolio_csv(d):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "name", "element", "cell", "grid_row", "functions", "level", "owner", "status", "source", "shocks"])
    for i in d["portfolio"]:
        w.writerow([i["id"], i.get("name", ""), i["element"], i["cell"], GRID_ROW[i["cell"]] + 1, ";".join(i.get("functions", [])),
                    i["level"], i.get("owner", ""), i["status"], i.get("source", ""), ";".join(i.get("shocks", []))])
    return buf.getvalue()


def functions_csv(d):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["function", "name", "priority", "barriers", "severity", "evidence", "notes"])
    for f, v in d["functions"].items():
        w.writerow([f, FUNCTIONS[f][0], v["priority"], ";".join(map(str, v.get("barriers", []))),
                    round(severity(v), 2), ";".join(v.get("evidence", [])), v.get("notes", "")])
    return buf.getvalue()


def toolkit_html():
    """Practitioner toolkit generated from framework.py: step guides, agendas, prompts, printable canvases."""
    e = html.escape
    b = ["<h1>NSI practitioner toolkit</h1>",
         "<p>Step-by-step guide to mapping a national system of innovation with the TEC/JRC approach. "
         "Vocabulary marked <em>provisional</em> awaits JRC confirmation.</p>"]
    for s in STAGES:
        b.append(f"<h2>Stage {s['id']}: {e(s['name'])}</h2><p><strong>Who:</strong> {e(s['who'])}</p><h3>Steps</h3><ol>")
        b += [f"<li>{e(x)}</li>" for x in s["guide"]] + ["</ol>"]
        if s["agenda"]: b += ["<h3>Workshop agenda</h3><ul>"] + [f"<li>{e(x)}</li>" for x in s["agenda"]] + ["</ul>"]
        b += ["<h3>Facilitation prompts</h3><ul>"] + [f"<li>{e(x)}</li>" for x in s["prompts"]] + ["</ul>"]
    b.append("<h2>Canvas A: function scoring (one sheet per stakeholder group)</h2><p>Group: ________________</p>"
             "<table><tr><th>Function</th><th>Guiding questions (score 0 = no barrier … 3 = severe)</th><th>Priority H/M/L</th></tr>")
    for f, (n, qs) in FUNCTIONS.items():
        b.append(f"<tr><td>{f} {e(n)}</td><td>" + "<br>".join(f"☐0 ☐1 ☐2 ☐3 {e(q)}" for q in qs) + "</td><td></td></tr>")
    b.append("</table><p>Max 2 High per group.</p>")
    b.append("<h2>Canvas B: multilevel map</h2><table>" +
             "".join(f"<tr><th>{l.capitalize()}</th><td style='height:7em'>{e(t)}</td></tr>" for l, t in LEVELS["values"].items()) + "</table>")
    b.append("<h2>Canvas C: portfolio grid (provisional row grouping)</h2><table><tr><th></th>" +
             "".join(f"<th>Row {r + 1}: {e(' / '.join(row))}</th>" for r, row in enumerate(PORTFOLIO_GRID["rows"])) + "</tr>" +
             "".join(f"<tr><th>{e(el)}</th><td></td><td></td><td></td></tr>" for el in PORTFOLIO) + "</table>")
    b.append("<h2>Maturity phases (provisional)</h2><ul>" + "".join(f"<li><strong>{p}</strong>: {e(t)}</li>" for p, t in MATURITY["phases"].items()) + "</ul>")
    b.append("<h2>Shock scenarios for stress-testing (provisional)</h2><ul>" +
             "".join(f"<li><strong>{e(s['name'])}</strong>: {e(s['description'])}</li>" for s in SCENARIOS.values()) + "</ul>")
    b.append(f"<h2>Default stakeholder groups</h2><p>{e(', '.join(STAKEHOLDER_GROUPS))} (countries may add more, e.g. finance, subnational).</p>")
    return page("NSI practitioner toolkit", "\n".join(b))


def catalyst(d, stage):
    """Two deterministic workshop inputs, with separately accepted optional AI drafts."""
    from . import references, stress, context, decisions
    if stage not in ("I", "II"): raise ValueError("Catalyst stage must be I or II")
    kind = "catalyst_i" if stage == "I" else "catalyst_ii"
    return {"title": "Catalyst Plan (" + stage + ")", "stage": stage,
            "basis": "Assessment" if stage == "I" else "Stress-test",
            "workshop_input": references.WORKSHOP_INPUT,
            "illustrative": d["meta"].get("illustrative", False),
            "geo_level": d.get("geo_level", "national"), "geo_name": d.get("geo_name", ""),
            "parent_project_id": d.get("parent_project_id"),
            "structure": d.get("structure", {}), "functions": d["functions"],
            "sump_stages": d.get("sump_stages", []), "sump_gaps": d.get("sump_gaps", []),
            "assumptions": d.get("assumptions", []), "portfolio": d["portfolio"],
            "stress_results": stress.run(d) if stage == "II" else [],
            "accepted_ai": [a for a in d.get("ai_drafts", []) if a.get("kind") == kind and ai.accepted_is_valid(d, a)],
            "methodology": references.METHODS, "follow_on_pathways": references.follow_on(d),
            "blocking_mechanisms": decisions.mechanisms(d), "inducing_mechanisms": decisions.inducing_mechanisms(d), "decision_skeleton": decisions.skeleton(d), "climate_neutrality": context.green_pathway(d), "related_eu_jrc": context.related_work(d)}


def catalyst_md(d, stage):
    from . import references
    result = catalyst(d, stage)
    out = ["# " + result["title"] + ": " + result["basis"], "", references.WORKSHOP_INPUT, ""]
    if result["illustrative"]: out += ["> **Example data**: illustrative assumptions and scores; not NDE-validated.", ""]
    out += [f"Level: {result['geo_level']}; area: {result['geo_name']}; parent: {result['parent_project_id'] or 'none'}", "",
            plan_md(model.to_legacy(d)), "## Structural context"]
    for k, values in result["structure"].items(): out += ["- " + k + ": " + "; ".join(values)]
    out += ["", "## " + ("SUMP" if d["meta"]["sector"] == "urban_mobility_sump" else "Industry") + " coverage gaps and editable assumptions"]
    out += ["- " + x["text"] + " (" + ", ".join(x["functions"]) + ")" for x in result["sump_gaps"]]
    out += ["- " + x for x in result["assumptions"]]
    out += ["", "## Portfolio dimensions"]
    out += ["- " + x["id"] + ": " + x.get("name", "") + "; tags: " + ", ".join(x.get("tags", [])) for x in result["portfolio"]]
    if stage == "II":
        out += ["", "## Fresh deterministic stress-test"]
        out += ["- " + x["check"] + ": " + x["explanation"] for x in result["stress_results"]]
    out += ["", "## Blocking mechanisms: hypotheses for workshop review"]
    out += ["- " + b["title"] + ": " + b["status"] + "; sources: " + ", ".join(b["sources"]) for b in result["blocking_mechanisms"]]
    if result["inducing_mechanisms"]:
        out += ["", "## Inducing mechanisms: hypotheses for workshop review"]
        out += ["- " + b["title"] + ": " + b["status"] + "; sources: " + ", ".join(b["sources"]) for b in result["inducing_mechanisms"]]
    out += ["", "## CTCN decision focus", result["decision_skeleton"]["status"], result["decision_skeleton"]["review_note"]]
    out += ["", "## Accepted AI contributions (human reviewed; not NDE sign-off)"]
    out += [x["text"] for x in result["accepted_ai"]] or ["None. Deterministic output works with AI off."]
    from . import context
    return "\n".join(out) + references.follow_md(d) + context.green_md(d) + context.related_md(d)
