import copy
import json
import tempfile
import unittest
from pathlib import Path
from nsi_fixtures import load, ROOT
from nsi_tool import ai, ctcn, decisions, model, server

class StructuredStub(ai.Stub):
    structured_output = True

class IPlusTest(unittest.TestCase):
    def setUp(self):
        self.d = load('montenegro_sump.json')
        self.d['ctcn'] = {}

    def test_decision_first_and_manual_override(self):
        self.assertIn('Decision required', ctcn.generate(self.d)['fields']['assistance.activities'])
        self.d['ctcn_decisions'] = {'objective':'Example objective','portfolio_ids':['P1'],'gap_indexes':[0]}
        result = ctcn.generate(self.d)
        self.assertIn('P1 (', result['fields']['assistance.activities'])
        self.assertNotIn('P2 (', result['fields']['assistance.activities'])
        self.assertTrue(result['fields']['problem_statement'].startswith('Decision focus'))
        self.assertEqual(result['fields']['assistance.objective'], 'Example objective')
        self.assertTrue(next(a for a in result['audit'] if a['field']=='assistance.activities')['decision_active'])
        self.d['ctcn']['assistance.objective'] = 'Manual Example objective'
        self.assertEqual(ctcn.generate(self.d)['fields']['assistance.objective'],'Manual Example objective')
        self.assertEqual(result['fields']['nde_signature.signature'], '')

    def test_invalid_decision_references(self):
        for bad in ({'portfolio_ids':['missing']},{'gap_indexes':[100]},{'objective':False},{'approved':True}):
            self.d['ctcn_decisions'] = bad
            self.assertTrue(model.validate(self.d))

    def test_strict_live_provider_contract(self):
        good = json.loads((Path(ROOT)/'benchmark/catalyst-valid.json').read_text())
        draft = ai.draft(self.d, StructuredStub(json.dumps(good)))
        self.assertEqual(draft['status'], 'pending')
        self.assertFalse(draft['review_is_nde_signoff'])
        for bad in ('Plain narrative [Source: E1]', '{}', json.dumps({**good,'extra':True}),
                    json.dumps({**good,'kind':'catalyst_ii'}),
                    json.dumps({**good,'claims':[{'text':'x','sources':['E999']}]})):
            result = ai.draft(self.d, StructuredStub(bad))
            self.assertEqual(result['status'],'rejected')
            self.assertTrue(result['schema_errors'])
        self.assertTrue(ai.OpenAICompatible.structured_output)

    def test_blocking_hypotheses_are_traceable(self):
        blocks = decisions.mechanisms(self.d)
        self.assertTrue(blocks)
        for block in blocks:
            self.assertIn('Hypothesis',block['status'])
            self.assertTrue(all(ai.resolves(self.d,r) for r in block['sources']))
        for v in self.d['functions'].values(): v['barriers']=[]
        self.assertEqual(decisions.mechanisms(self.d),[])

    def test_assets_and_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=server.Store(tmp)
            for path,mime in [('photos/MNE_train-lutovo_jev9.jpg','image/jpeg'),('logos/nde-germany.png','image/png'),('logos/ec-commission-logo-en-negative.svg','image/svg+xml')]:
                status,ctype,data=server.route(store,'GET','/assets/'+path,{})
                self.assertEqual((status,ctype),(200,mime))
                self.assertIsInstance(data,bytes)
            with self.assertRaises(server.Err):server.route(store,'GET','/assets/../app.js',{})
            with self.assertRaises(server.Err):server.route(store,'GET','/assets/logos/does-not-exist.svg',{})

    def test_golden_benchmark(self):
        import runpy
        evaluate=runpy.run_path(str(Path(ROOT)/'benchmark/evaluate.py'))['evaluate']
        result=evaluate()
        self.assertEqual(result['field_coverage'],1)
        self.assertEqual(result['audit_coverage'],1)
        self.assertFalse(result['nde_signoff'])

    def test_single_application_theme_and_credits(self):
        web=Path(ROOT)/'tool/nsi_tool/web'
        self.assertNotRegex((web/'app.css').read_text(), r'#[0-9a-fA-F]{3,8}\b|font-family\s*:')
        js=(web/'app.js').read_text()
        for credit in ('Photo: Kabelleger / David Gubler, CC BY-SA 4.0, via Wikimedia Commons (edited)',
                       'Photo: Prensa Presidencial, Gobierno de Chile, CC BY 3.0 CL, via Wikimedia Commons (edited)'):
            self.assertIn(credit, js)
        self.assertIn('not NDE sign-off',js)
