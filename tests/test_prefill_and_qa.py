"""Tests for Stage 1-2-3 good-practice dropdowns, goal-seeking guidance, selection scoring & progression QA."""
import json
import re
import tempfile
import threading
import unittest
import urllib.request
from nsi_fixtures import load
from nsi_tool import ai, good_practices, progression_qa, server


class PrefillAndQATest(unittest.TestCase):
    def setUp(self):
        self.chile = load("chile_water_resilience.json")

    def test_good_practices_catalog_scopes_and_scoring(self):
        gp = good_practices.for_project(self.chile)
        self.assertGreaterEqual(gp["counts"]["stage1_foresight"], 15)
        self.assertGreaterEqual(gp["counts"]["stage2_local"], 5)
        self.assertGreaterEqual(gp["counts"]["stage2_regional"], 2)
        self.assertGreaterEqual(gp["counts"]["stage2_international"], 5)
        self.assertGreaterEqual(gp["counts"]["stage3_pathways"], 2)
        # Scores strictly 1-10 and sorted descending
        scores = [x["selection_score"] for x in gp["stage2"]["portfolio"]]
        self.assertTrue(all(1.0 <= s <= 10.0 for s in scores))
        self.assertEqual(scores, sorted(scores, reverse=True))
        # Chile local PACC-RH and Tocopilla pilot included
        blob = json.dumps(gp, ensure_ascii=False)
        self.assertIn("PACC-RH", blob)
        self.assertIn("Tocopilla", blob)
        # Copy hygiene: no em-dash, en-dash, or AI vendor names
        self.assertNotRegex(blob, "[\u2013\u2014]")
        self.assertNotRegex(blob, re.compile(r"\b(?:Claude|OpenAI|Anthropic|ChatGPT|Gemini)\b", re.I))

    def test_progression_qa_rules_and_goal_guidance(self):
        res = progression_qa.run(self.chile)
        ids = [c["id"] for c in res["checks"]]
        self.assertEqual(ids, [f"QA-{i:02d}" for i in range(1, 9)])
        self.assertIn("goal_guidance", res)
        self.assertTrue(0 <= res["goal_guidance"]["readiness_score"] <= 100)
        self.assertGreater(len(res["portfolio_scores"]), 0)
        p_scores = [r["selection_score"] for r in res["portfolio_scores"]]
        self.assertEqual(p_scores, sorted(p_scores, reverse=True))
        self.assertTrue(all(1.0 <= s <= 10.0 for s in p_scores))

    def test_progression_qa_detects_failures_and_unvalidated_suggestions(self):
        d = load("chile_water_resilience.json")
        # Break QA-01 (divergence with no notes/intermediation) & QA-02 (remove portfolio) & QA-08 (suggested item)
        d["functions"]["F1"]["notes"] = ""
        d["multilevel"]["regime"] = [{"actor": "Legacy Utility", "role": "Water ops", "stance": "resistant", "validation_status": "suggested"}]
        d["portfolio"] = []
        d["pathways"] = []
        d["workshops"]["log"] = []
        res = progression_qa.run(d)
        by_id = {c["id"]: c for c in res["checks"]}
        self.assertEqual(by_id["QA-02"]["status"], "fail")
        self.assertEqual(by_id["QA-03"]["status"], "warn")
        self.assertEqual(by_id["QA-05"]["status"], "fail")
        self.assertEqual(by_id["QA-08"]["status"], "fail")
        self.assertEqual(res["summary"]["unvalidated_suggestions"], 1)
        self.assertEqual(res["summary"]["overall"], "action_required")

    def test_qa07_premature_f3_scaling_in_phase1(self):
        d = load("chile_water_resilience.json")
        d["maturity"]["system"] = "emergence"
        d["functions"]["F1"]["barriers"] = [3, 2, 2]
        d["portfolio"] = [
            {"id": "P1", "name": "Tariff scale-up", "element": "Coordination", "cell": "Instruments",
             "functions": ["F3"], "level": "regime", "owner": "Regulator", "status": "proposed", "source": "Test", "shocks": []},
        ]
        d["pathways"] = [{"id": "PW1", "name": "Fast scale", "phases": [{"name": "Phase 1", "items": ["P1"]}]}]
        by_id = {c["id"]: c for c in progression_qa.run(d)["checks"]}
        self.assertEqual(by_id["QA-07"]["status"], "warn")

    def test_layer_b_ai_progression_qa_citations(self):
        line = "Review barrier-to-portfolio alignment and pathway sequencing. [Source: functions.F4.barriers, portfolio.P1, progression_qa.QA-02, pathways.PW1]\n"
        item = ai.draft(self.chile, ai.Stub(line), kind="progression_qa")
        self.assertEqual(item["status"], "pending", item["uncited"])
        self.assertEqual(item["kind"], "progression_qa")
        bad = ai.draft(self.chile, ai.Stub("Unsupported claim without citation.\n"), kind="progression_qa")
        self.assertEqual(bad["status"], "rejected")

    def test_server_endpoints_good_practices_and_progression_qa(self):
        with tempfile.TemporaryDirectory() as tmp:
            srv = server.make_server(0, tmp)
            port = srv.server_address[1]
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                for path in ("/api/projects/chile-water_resilience/good-practices",
                             "/api/projects/chile-water_resilience/progression-qa"):
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as r:
                        self.assertEqual(r.status, 200)
                        body = json.loads(r.read())
                        self.assertTrue(body)
            finally:
                srv.shutdown()
                srv.server_close()


if __name__ == "__main__":
    unittest.main()
