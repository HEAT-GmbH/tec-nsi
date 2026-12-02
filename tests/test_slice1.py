import copy
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from nsi_fixtures import load, EXAMPLES
from nsi_tool import ctcn, model, render, server, ai, stress, assess
from nsi_tool.framework import FUNCTIONS, FUNCTION_FRAMEWORK


class Slice1Test(unittest.TestCase):
    def setUp(self):
        self.d = load('montenegro_sump.json')

    def test_cli_assessment_accepts_new_fixture(self):
        self.assertIn("Catalyst Action Plan", assess.run(os.path.join(EXAMPLES, "montenegro_sump.json")))

    def test_tec_titles(self):
        self.assertEqual([v[0] for v in FUNCTIONS.values()], [
            'Knowledge development and diffusion', 'Entrepreneurial experimentation',
            'Market formation', 'Influence on the direction of search', 'Resource mobilization',
            'Legitimation', 'Development of positive externalities'])

    def test_public_example_evidence(self):
        self.assertEqual(model.validate(self.d), [])
        self.assertTrue(self.d['meta']['illustrative'])
        for e in self.d['evidence']:
            self.assertTrue(e['url'].startswith('https://'))
            self.assertRegex(e['accessed'], r'^\d{4}-\d{2}-\d{2}$')
            self.assertIn('Example data', e['title'])
        self.d['meta']['illustrative'] = False
        self.assertIn('Example data must remain illustrative', model.validate(self.d))

    def test_migration_preserves_and_remaps(self):
        with open(os.path.join(EXAMPLES, 'chile_energy_storage.json')) as f:
            old = json.load(f)
        original = copy.deepcopy(old)
        old['workshops']['ws1'] = {'data': {k: copy.deepcopy(old[k]) for k in model.SNAPSHOT_FIELDS}}
        migrated = model.migrate_functions(old)
        self.assertEqual(migrated['meta']['function_framework'], FUNCTION_FRAMEWORK)
        for src, dst in [('F4','F2'), ('F5','F4'), ('F6','F5'), ('F7','F6')]:
            self.assertEqual(migrated['functions'][dst]['barriers'], old['functions'][src]['barriers'])
        self.assertEqual(migrated['functions']['F7']['barriers'], [])
        self.assertEqual(migrated['functions']['F1']['evidence'], ['E3'])
        self.assertIn('F2', migrated['portfolio'][2]['functions'])
        self.assertEqual(migrated['multilevel']['niche'][0]['function'], 'F2')
        self.assertIn('F6', migrated['maturity']['functions'])
        self.assertEqual(migrated['workshops']['ws1']['data']['functions']['F6']['barriers'], old['functions']['F7']['barriers'])
        self.assertEqual(migrated['legacy_function_archive']['document'], old)
        self.assertEqual(model.migrate_functions(migrated), migrated)
        self.assertEqual(old['functions'], original['functions'])
        self.assertEqual(model.validate(migrated), [])

    def test_diffusion_is_not_externalities(self):
        with open(os.path.join(EXAMPLES, 'chile_energy_storage.json')) as f:
            d = json.load(f)
        for v in d['functions'].values(): v['priority'] = 'Low'
        d['functions']['F2'].update(priority='High', evidence=['E2'])
        m = model.migrate_functions(d)
        self.assertEqual(m['functions']['F1']['priority'], 'High')
        self.assertIn('E2', m['functions']['F1']['evidence'])
        self.assertEqual(m['functions']['F7']['barriers'], [])

    def test_all_ctcn_fields_and_audit(self):
        form = ctcn.generate(self.d)
        self.assertEqual(set(form['fields']), set(ctcn.FIELDS))
        self.assertEqual({a['field'] for a in form['audit']}, set(ctcn.FIELDS))
        for a in form['audit']: self.assertIsInstance(a['sources'], list)
        md = render.ctcn_md(self.d)
        for label in ctcn.FIELDS.values(): self.assertIn('## ' + label, md)
        for key in ('nde.organization','nde.email','applicant.name'):
            self.assertEqual(form['fields'][key], ctcn.PLACEHOLDER)
        self.assertIn('Sustainable Mobility', md)
        self.assertIn('National Systems of Innovation', md)
        self.assertIn(ctcn.BANNER, md)
        self.assertIn('Example data', md)
        self.assertNotIn('online portal', md.lower())

    def test_overrides_and_blank_signature(self):
        self.d['ctcn']['assistance.objective'] = 'Example data: edited objective'
        self.d['meta'].update(status='final', signed_off_by='Example reviewer')
        form = ctcn.generate(self.d)
        self.assertEqual(form['fields']['assistance.objective'], self.d['ctcn']['assistance.objective'])
        self.assertEqual(next(a for a in form['audit'] if a['field']=='assistance.objective')['sources'], ['ctcn.assistance.objective'])
        for k in form['fields']:
            if k.startswith('nde_signature.'): self.assertEqual(form['fields'][k], '')
        for key, value in [('nde.email','not-a-placeholder'), ('nde_signature.signature','signed'), ('unknown','x'), ('request_title','x'*201)]:
            with self.subTest(key=key):
                d = copy.deepcopy(self.d)
                d['ctcn'][key] = value
                self.assertTrue(model.validate(d))

    def test_ai_off_and_no_key_exposure(self):
        with patch.dict(os.environ, {'NSI_AI_KEY':'test-secret'}, clear=True):
            self.assertIsNone(ai.get_provider())
            self.assertFalse(server.framework_json()['ai_enabled'])
            self.assertNotIn('test-secret', json.dumps(server.framework_json()))
            self.assertTrue(stress.run(self.d))
            self.assertTrue(render.ctcn_md(self.d))
        with open(os.path.join(server.WEB, 'app.js')) as f:
            js = f.read()
        self.assertNotIn('NSI_AI_KEY', js)
        self.assertNotIn('api.openai.com', js)

    def test_store_migration_does_not_write_on_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = server.Store(tmp)
            server.seed(store)
            # Legacy fixture is loaded explicitly; no longer seeded or in the picker.
            with open(os.path.join(server.REPO, 'examples', 'chile_energy_storage.json')) as source:
                legacy = json.load(source)
            path = store.path('chile-energy_storage')
            with open(path, 'w') as target: json.dump(legacy, target)
            with open(path, 'rb') as f: before = f.read()
            d = store.get('chile-energy_storage')
            with open(path, 'rb') as f: self.assertEqual(f.read(), before)
            store.put('chile-energy_storage', d)
            self.assertEqual(store.get('chile-energy_storage'), d)
            self.assertEqual(store.list()[0]['id'], 'montenegro-urban_mobility_sump')

    def test_ctcn_export_roundtrip_ai_off(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {}, clear=True):
            store = server.Store(tmp)
            server.seed(store)
            base = '/api/projects/montenegro-urban_mobility_sump'
            server.route(store, 'PUT', base, {'ctcn': {'assistance.objective':'Example data: edited'}})
            md = server.route(store, 'GET', base+'/export/ctcn.md', {})[2]
            audit = json.loads(server.route(store, 'GET', base+'/export/ctcn-audit.json', {})[2])
            self.assertIn('Example data: edited', md)
            self.assertEqual(audit['fields']['assistance.objective'], 'Example data: edited')
            with self.assertRaises(server.Err) as caught:
                server.route(store, 'POST', base+'/ai', {})
            self.assertEqual(caught.exception.code, 404)
            with self.assertRaises(server.Err):
                server.route(store, 'PUT', base, {'meta': {'illustrative':False}})
            self.assertTrue(store.get('montenegro-urban_mobility_sump')['meta']['illustrative'])


if __name__ == '__main__': unittest.main()
