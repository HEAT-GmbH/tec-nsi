"""Tests for Goal Profiles, Global Methodology Benchmarks, Plain-English Explainers, What-If Delta, CTCN Rubric & Stateless POST endpoints."""
import copy
import json
import re
import tempfile
import threading
import unittest
import urllib.request
from nsi_fixtures import load
from nsi_tool import framework, good_practices, model, progression_qa, server


class IntelligenceUpgradesTest(unittest.TestCase):
    def setUp(self):
        self.chile = load("chile_water_resilience.json")

    def test_goal_profiles_validation_and_dynamic_weights(self):
        self.assertEqual(set(framework.GOAL_PROFILES), {"balanced", "ctcn_ta", "ndc_investment", "basin_governance"})
        d = model.new_project("Chile", "water_resilience")
        self.assertEqual(d["goal_profile"], "balanced")
        self.assertEqual(d["benchmark_scores"], {})
        self.assertEqual(model.validate(d), [])
        d["goal_profile"] = "invalid_profile"
        self.assertTrue(any("goal_profile" in e for e in model.validate(d)))

        # Dynamic weighting shifts scores between ctcn_ta and ndc_investment
        base = copy.deepcopy(self.chile)
        base["portfolio"] = [
            {"id": "P_TA", "name": "Data & pilot sandbox", "element": "Knowledge", "cell": "Programmes",
             "functions": ["F1", "F2"], "level": "niche", "owner": "ANID", "status": "proposed", "source": "https://example.org", "shocks": []},
            {"id": "P_FIN", "name": "Blended tariff & fund", "element": "Funding & resources", "cell": "Investment",
             "functions": ["F3", "F5"], "level": "regime", "owner": "", "status": "existing", "source": "", "shocks": []},
        ]
        base["goal_profile"] = "ctcn_ta"
        s_ta = {r["id"]: r["selection_score"] for r in progression_qa.score_portfolio_items(base)}
        base["goal_profile"] = "ndc_investment"
        s_ndc = {r["id"]: r["selection_score"] for r in progression_qa.score_portfolio_items(base)}
        self.assertGreater(s_ta["P_TA"], s_ndc["P_TA"])
        self.assertGreater(s_ndc["P_FIN"], s_ta["P_FIN"])

    def test_global_methodology_benchmarks_and_plain_english_explainers(self):
        bms = framework.METHODOLOGY_BENCHMARKS
        self.assertIn("urban_mobility_sump", bms)
        self.assertIn("water_resilience", bms)
        self.assertEqual(len(bms["urban_mobility_sump"]["criteria"]), 7)
        self.assertEqual(len(bms["water_resilience"]["criteria"]), 6)
        self.assertEqual(len(framework.BENCHMARK_LEVELS), 4)
        for sec, bm in bms.items():
            self.assertTrue(bm["url"].startswith("https://"), sec)
            for c in bm["criteria"]:
                self.assertTrue(c["plain"].endswith("?"), c["id"])
                self.assertTrue(all(f in framework.FUNCTIONS for f in c["functions"]), c["id"])
        # Field explainers cover every F1-F7 function and all key UI topics
        ex = framework.FIELD_EXPLAINERS
        self.assertEqual(set(ex["functions"]), set(framework.FUNCTIONS))
        for k in ("goal_profile", "benchmark", "priority_rule", "barrier_scale", "mlp_levels",
                  "maturity", "portfolio_grid", "selection_score", "cff_drawer", "pathways", "ctcn_rubric"):
            self.assertIn(k, ex)
            self.assertGreater(len(ex[k]), 30)
        blob = json.dumps({"bm": bms, "ex": ex, "gp": framework.GOAL_PROFILES}, ensure_ascii=False)
        self.assertNotRegex(blob, "[\u2013\u2014]")
        self.assertNotRegex(blob, re.compile(r"\b(?:Claude|OpenAI|Anthropic|ChatGPT|Gemini)\b", re.I))

    def test_what_if_delta_prediction(self):
        d = copy.deepcopy(self.chile)
        d["portfolio"] = []
        d["multilevel"]["regime"] = [{"actor": "Legacy Utility", "role": "Ops", "stance": "resistant"}]
        cand = {
            "name": "Integrated basin tariff & data reform",
            "element": "Coordination",
            "cell": "Instruments",
            "level": "regime",
            "functions": ["F1", "F2", "F3", "F4", "F5", "F6", "F7"],
        }
        delta = progression_qa.preview_delta(d, cand)
        self.assertGreaterEqual(delta["readiness_delta"], 10)
        self.assertIn("QA-02", delta["qa_resolved"])
        self.assertIn("QA-03", delta["qa_resolved"])
        self.assertTrue(delta["fills_empty_row"])
        self.assertIn("Readiness pts", delta["summary"])
        # Good practices endpoint attaches what_if to every Stage 2 candidate
        gp = good_practices.for_project(self.chile)
        for item in gp["stage2"]["portfolio"]:
            self.assertIn("what_if", item)
            self.assertTrue(item["what_if"]["summary"])

    def test_ctcn_readiness_rubric_scoring(self):
        empty_doc = model.new_project("Chile", "water_resilience")
        r_empty = progression_qa.run(empty_doc)["ctcn_readiness"]
        self.assertLess(r_empty["score"], 40)
        self.assertEqual(len(r_empty["criteria"]), 5)

        full_doc = copy.deepcopy(self.chile)
        full_doc["ctcn_decisions"] = {
            "objective": "Establish basin-scale water leakage analytics and tariff reform in Antofagasta.",
            "portfolio_ids": [p["id"] for p in full_doc["portfolio"][:2]],
            "gap_indexes": [],
        }
        for p in full_doc["portfolio"]:
            p["owner"] = p.get("owner") or "DGA / MMA"
            p["validation_status"] = "validated"
        full_doc["workshops"]["ws1"] = {"frozen_at": "2026-12-03T00:00:00Z", "note": "WS1"}
        full_doc["workshops"]["ws2"] = {"frozen_at": "2026-12-03T01:00:00Z", "note": "WS2"}
        full_doc["workshops"]["log"] = [{"at": "2026-12-03", "what": "Confirmed Phase 1", "why": "Consensus"}]
        full_doc["stress_results"] = [{"check": "coverage", "severity": "info", "items": [], "explanation": "ok"}]
        full_doc["pathways"] = [{"id": "PW1", "name": "Basin pathway", "phases": [{"name": "Phase 1", "items": [full_doc["portfolio"][0]["id"]]}]}]
        r_full = progression_qa.run(full_doc)["ctcn_readiness"]
        self.assertGreaterEqual(r_full["score"], 80)
        self.assertIn("Submission-ready", r_full["grade"])

    def test_stateless_post_endpoints_and_framework_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            srv = server.make_server(0, tmp)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                base = f"http://127.0.0.1:{port}"
                with urllib.request.urlopen(f"{base}/api/framework", timeout=5) as r:
                    fw = json.loads(r.read())
                for k in ("goal_profiles", "benchmark_levels", "methodology_benchmarks", "field_explainers"):
                    self.assertIn(k, fw)

                payload = copy.deepcopy(self.chile)
                payload["goal_profile"] = "basin_governance"
                payload["functions"]["F1"]["group_scores"] = {
                    "government": {"priority": "High", "barriers": [3, 3, 2]},
                    "industry": {"priority": "Low", "barriers": [0, 0, 1]},
                }
                raw = json.dumps(payload).encode("utf-8")
                for ep in ("progression-qa", "good-practices", "divergence"):
                    req = urllib.request.Request(
                        f"{base}/api/projects/chile-water_resilience/{ep}",
                        data=raw,
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with urllib.request.urlopen(req, timeout=5) as r:
                        self.assertEqual(r.status, 200)
                        body = json.loads(r.read())
                    if ep == "progression-qa":
                        self.assertEqual(body["goal_profile"], "basin_governance")
                        self.assertIn("ctcn_readiness", body)
                    elif ep == "good-practices":
                        self.assertTrue(body["stage2"]["portfolio"][0]["what_if"]["summary"])
                    elif ep == "divergence":
                        f1 = next(row for row in body if row["function"] == "F1")
                        self.assertTrue(f1["flag"])
            finally:
                srv.shutdown()
                srv.server_close()


if __name__ == "__main__":
    unittest.main()
