import os, unittest
from unittest import mock
from nsi_fixtures import load
from nsi_tool import ai, render

CITED = ("# Challenges\n"
         "F3 barriers are severe but few items address them. [Source: functions.F3.barriers, portfolio.P1]\n"
         "Civil society scores F7 far higher than government. [Source: functions.F7.group_scores, E4]\n")
UNCITED = "F3 is weak. [Source: functions.F3]\nChile should copy Germany's feed-in tariff.\n"
BADREF = "Storage is cheap. [Source: E99]\n"


class AITest(unittest.TestCase):
    def setUp(self):
        self.d = load("chile_energy_storage.json")

    def test_disabled_when_env_unset(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertFalse(ai.enabled())
            self.assertIsNone(ai.get_provider())

    def test_preset_resolution(self):
        with mock.patch.dict(os.environ, {"NSI_AI_URL": "ollama"}, clear=True):
            p = ai.get_provider()
            self.assertEqual(p.url, ai.PRESETS["ollama"]["url"])
            self.assertTrue(ai.enabled())

    def test_prompt_has_no_drafts_or_audit(self):
        self.d["ai_drafts"] = [{"id": "D1", "text": "secret", "status": "pending"}]
        content = ai.messages(self.d, [])[1]["content"]
        self.assertNotIn("secret", content)
        self.assertIn("E4", content)

    def test_uncited_draft_rejected(self):
        for text in (UNCITED, BADREF, ""):
            item = ai.draft(self.d, ai.Stub(text))
            self.assertEqual(item["status"], "rejected", text)
            self.assertTrue(item["uncited"])

    def test_cited_draft_pending_until_person_decides(self):
        item = ai.draft(self.d, ai.Stub(CITED))
        self.assertEqual(item["status"], "pending")
        self.assertNotIn("few items address them", render.report_md(self.d))  # pending drafts never reach outputs
        ai.decide(self.d, item["id"], "accepted", "NDE")
        self.assertIn("few items address them", render.report_md(self.d))
        with self.assertRaises(ValueError):
            ai.decide(self.d, item["id"], "rejected")  # decisions are final
        with self.assertRaises(ValueError):
            ai.decide(self.d, ai.draft(self.d, ai.Stub(UNCITED))["id"], "accepted")  # cannot accept a rejected draft
        self.assertTrue(any("accepted" in a["action"] for a in self.d["audit"]))

    def test_expanded_citation_resolution_and_kinds(self):
        line = ("Regime actors resist and maturity mismatch applies. "
                "[Source: project.multilevel.regime.1, P1, PW1, stress_results.maturity_mismatch].\n")
        item = ai.draft(self.d, ai.Stub(line), kind="gaps")
        self.assertEqual(item["status"], "pending", item["uncited"])
        self.assertEqual(item["kind"], "gaps")

    def test_stale_stress_results_are_ignored(self):
        self.d["stress_results"] = [{"check": "stale_check", "severity": "info", "items": [], "explanation": "old"}]
        seen = []
        item = ai.draft(self.d, lambda msgs: seen.append(msgs[1]["content"]) or "Old. [Source: stress_results.stale_check]\n")
        self.assertNotIn("stale_check\"", seen[0])
        self.assertEqual(item["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
