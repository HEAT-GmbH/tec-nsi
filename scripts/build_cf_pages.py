#!/usr/bin/env python3
"""Build the gated Cloudflare Workers Static Assets staging bundle from the Python NSI app."""
import base64
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tool"))
from nsi_tool import server, render, stress, model, ctcn, context, public_evidence, decisions, good_practices, progression_qa, applications, docx_export, tipping  # noqa: E402

DIST = ROOT / "dist-pages"
WORKER = ROOT / "worker"


def build():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    WORKER.mkdir(parents=True, exist_ok=True)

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
                "good_practices": good_practices.for_project(doc),
                "progression_qa": progression_qa.run(doc),
                "context": {
                    "climate_neutrality": context.green_pathway(doc),
                    "related_eu_jrc": context.related_work(doc),
                    "blocking_mechanisms": decisions.mechanisms(doc),
                    "inducing_mechanisms": decisions.inducing_mechanisms(doc),
                },
                "ctcn": ctcn.generate(doc),
                "applications": applications.bundle(doc),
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
                    "ctcn.docx": base64.b64encode(docx_export.ctcn_docx(doc)).decode("ascii"),
                    "ctcn-audit.json": json.dumps(ctcn.generate(doc), indent=2, ensure_ascii=False),
                    "catalyst-i.md": render.catalyst_md(doc, "I"),
                    "catalyst-ii.md": render.catalyst_md(doc, "II"),
                    "catalyst-i.json": json.dumps(render.catalyst(doc, "I"), indent=2),
                    "catalyst-ii.json": json.dumps(render.catalyst(doc, "II"), indent=2),
                    **{f"app-{wid}.md": applications.markdown(doc, wid) for wid in applications.SUPPORTED_IDS},
                    **{f"app-{wid}.docx": base64.b64encode(docx_export.application_docx(doc, wid)).decode("ascii") for wid in applications.SUPPORTED_IDS},
                },
            }

        bundle = {
            "framework": server.framework_json(),
            "technologies": tipping.catalogue(),
            "evidence_citations": (public_evidence.DATA / "CITATIONS.md").read_text(encoding="utf-8"),
            "projects_list": projects_list,
            "projects": projects,
            "computed": computed,
        }

    # Embed seed bundle as a JS module imported by worker/index.js (gitignored)
    (WORKER / "_seed_data.js").write_text(
        "export const SEED_BUNDLE = " + json.dumps(bundle, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    print(f"Built Cloudflare Worker staging bundle: {DIST} + {WORKER / '_seed_data.js'}")


if __name__ == "__main__":
    build()
