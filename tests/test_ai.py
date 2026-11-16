import os, unittest
from unittest import mock
from nsi_fixtures import load
from nsi_tool import ai, render

CITED = ("# Challenges\n"
         "F3 barriers are severe but few items address them. [Source: functions.F3.barriers, portfolio.P1, E3]\n"
         "F7 barrier scores need review. [Source: functions.F7.barriers, E3]\n")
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
        self.d["maturity"]["system"] = "emergence"
        self.d["functions"]["F1"]["barriers"] = [3, 2, 1]
        self.d["portfolio"][1]["functions"] = ["F3"]
        self.d["portfolio"][2]["functions"] = ["F3"]
        line = ("Regime actors resist and maturity mismatch applies. "
                "[Source: functions.F1.barriers, portfolio.P1, stress_results.maturity_mismatch].\n")
        item = ai.draft(self.d, ai.Stub(line), kind="catalyst_ii")
        self.assertEqual(item["status"], "pending", item["uncited"])
        self.assertEqual(item["kind"], "catalyst_ii")

    def test_stale_stress_results_are_ignored(self):
        self.d["stress_results"] = [{"check": "stale_check", "severity": "info", "items": [], "explanation": "old"}]
        seen = []
        item = ai.draft(self.d, lambda msgs: seen.append(msgs[1]["content"]) or "Old. [Source: stress_results.stale_check]\n")
        self.assertNotIn("stale_check\"", seen[0])
        self.assertEqual(item["status"], "rejected")

    def test_specific_sources_only(self):
        for ref in ('meta', 'functions', 'functions.F1', 'audit.0', 'ai_drafts.0', 'ctcn', 'project.meta.country'):
            self.assertFalse(ai.resolves(self.d, ref), ref)
        for ref in ('functions.F1.barriers', 'functions.F1.barriers.0', 'evidence.E3', 'portfolio.P1'):
            self.assertTrue(ai.resolves(self.d, ref), ref)

    def test_numeric_claim_requires_dated_public_evidence(self):
        text = 'Example target is 25 percent.'
        for refs in (['functions.F1.barriers'], ['E1'], ['meta']):
            obj = {'kind': 'catalyst_i', 'claims': [{'text': text, 'sources': refs}]}
            self.assertTrue(ai.validate_output(self.d, obj, 'catalyst_i'))
            self.assertTrue(ai.check_citations(self.d, text + ' [Source: ' + ', '.join(refs) + ']'))
        obj = {'kind': 'catalyst_i', 'claims': [{'text': text, 'sources': ['evidence.E3']}]}
        self.assertEqual(ai.validate_output(self.d, obj, 'catalyst_i'), [])
        source = next(e for e in self.d['evidence'] if e['id'] == 'E3')
        source.pop('accessed')
        self.assertTrue(ai.validate_output(self.d, obj, 'catalyst_i'))
        source['date'] = '2026-10-28'
        self.assertEqual(ai.validate_output(self.d, obj, 'catalyst_i'), [])
        source['url'] = '[URL required]'
        self.assertTrue(ai.validate_output(self.d, obj, 'catalyst_i'))

    def test_accept_requires_name_and_rechecks_citations(self):
        item = ai.draft(self.d, ai.Stub('Review the portfolio. [Source: portfolio.P1]'))
        for name in ('', '  ', None):
            with self.assertRaisesRegex(ValueError, 'reviewer name is required'):
                ai.decide(self.d, item['id'], 'accepted', name)
        self.d['portfolio'] = []
        with self.assertRaisesRegex(ValueError, 'no longer valid'):
            ai.decide(self.d, item['id'], 'accepted', 'Reviewer')

    def test_accepted_draft_disappears_when_evidence_is_removed(self):
        item = ai.draft(self.d, ai.Stub('Example target is 25 percent. [Source: E3]'))
        ai.decide(self.d, item['id'], 'accepted', 'Reviewer')
        self.assertEqual(len(render.catalyst(self.d, 'I')['accepted_ai']), 1)
        self.d['evidence'] = [e for e in self.d['evidence'] if e['id'] != 'E3']
        self.assertEqual(render.catalyst(self.d, 'I')['accepted_ai'], [])
        self.assertNotIn('Example target is 25 percent.', render.catalyst_md(self.d, 'I'))
        self.assertNotIn('Example target is 25 percent.', render.report_md(self.d))


if __name__ == "__main__":
    unittest.main()
