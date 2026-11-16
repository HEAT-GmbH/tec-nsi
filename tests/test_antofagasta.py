"""Current Chile industry example; storage/Gambia remain direct-load legacy fixtures."""
import copy
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from nsi_fixtures import load, ROOT
from nsi_tool import model, server, context, decisions, ctcn, render, public_evidence

PID = 'chile-industry-regional-antofagasta'


class AntofagastaTest(unittest.TestCase):
    def setUp(self):
        self.d = load('chile_antofagasta_industry.json')

    def test_fixture_schema_scope_and_context(self):
        self.assertEqual(model.validate(self.d), [])
        m = self.d['meta']
        self.assertTrue(m['illustrative'] and m['example_data'])
        self.assertEqual(m['sector'], 'industry')
        self.assertEqual(m['status'], 'draft')
        self.assertEqual(model.project_id(m['country'], m['sector'], self.d['geo_level'], self.d['geo_name']), PID)
        self.assertIsNone(self.d['parent_project_id'])
        self.assertEqual({b['id'] for b in context.green_pathway(self.d)['blocks']},
                         {'overview', 'industry', 'circular', 'hydrogen', 'just_transition'})
        self.assertEqual({b['id'] for b in context.related_work(self.d)['items']},
                         {'chile_rmis', 'shift', 'tec_jrc_shortlist'})

    def test_evidence_provenance_and_national_scope(self):
        evidence = {e['id']: e for e in self.d['evidence']}
        for e in evidence.values():
            self.assertTrue(e['url'].startswith(('http://', 'https://')))
            self.assertEqual(e['accessed'], '2026-10-28')
            self.assertTrue(e['locator'] and e['document_type'])
            self.assertIn('supplied', e['retrieval_status'])
        for f in self.d['functions'].values():
            self.assertTrue(f['evidence'])
            self.assertTrue(set(f['evidence']) <= evidence.keys())
            self.assertIn('Example data', f['notes'])
            self.assertIn('Test hypothesis', f['notes'])
        # Every indicator quoted in this fixture comes from the actual local snapshot.
        text = json.dumps(self.d, ensure_ascii=False)
        for item in public_evidence.indicators('Chile'):
            if item['id'] in ('GB.XPD.RSDV.GD.ZS', 'SP.POP.SCIE.RD.P6', 'NV.IND.MANF.ZS', 'TX.VAL.TECH.MF.ZS', 'GII-rank', 'STIP-count'):
                matched = next(e for e in evidence.values() if item['id'] in e['locator'])
                self.assertIn(str(item['value']), matched['excerpt'])
                self.assertEqual(matched['scope'], 'national')
        self.assertNotIn('[URL required]', text)
        self.assertNotIn('[date required]', text)
        for peer in public_evidence.peers('Chile')['items']:
            self.assertIn(peer['id'], self.d['ctcn']['past_ongoing_efforts'])
            self.assertTrue(any(e['url'] == peer['url'] for e in evidence.values()))

    def test_seed_and_legacy_upgrade_preserves_user_work(self):
        self.assertIn('chile_antofagasta_industry.json', [os.path.basename(x) for x in server.SEEDS])
        with tempfile.TemporaryDirectory() as tmp:
            store = server.Store(tmp)
            # Simulate an old pre-flag store and a user's unrelated non-example case.
            old = load('chile_energy_storage.json'); old.pop('legacy')
            old['functions']['F1']['notes'] = 'User edits to archived case'
            store.put('chile-energy_storage', old)
            before = Path(store.path('chile-energy_storage')).read_bytes()
            store.put('user-case', model.new_project('Userland', 'industry'))
            server.seed(store)
            ids = {p['id'] for p in store.list()}
            self.assertIn(PID, ids)
            self.assertIn('user-case', ids)
            self.assertNotIn('chile-energy_storage', ids)
            self.assertEqual(Path(store.path('chile-energy_storage')).read_bytes(), before)
            self.assertEqual(store.get('chile-energy_storage')['functions']['F1']['notes'], 'User edits to archived case')
            d = store.get(PID); d['functions']['F1']['notes'] = 'Keep my changes'
            store.put(PID, d); server.seed(store)
            self.assertEqual(store.get(PID)['functions']['F1']['notes'], 'Keep my changes')
            self.assertEqual(store.list()[0]['id'], 'montenegro-urban_mobility_sump')
            self.assertIn('montenegro-urban_mobility_sump-city-podgorica', ids)

    def test_all_legacy_files_flagged_and_hidden(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = server.Store(tmp)
            for i, name in enumerate(('chile_energy_storage.json', 'gambia_energy_storage.json', 'gambia_energy_storage_v2.json')):
                raw = json.loads((Path(ROOT)/'examples'/name).read_text())
                self.assertTrue(raw['legacy'])
                d = model.migrate(raw) if model.is_legacy(raw) else model.migrate_functions(raw)
                self.assertTrue(d['legacy'])
                store.put('archived-'+str(i), d)
            self.assertEqual(store.list(), [])
            server.seed(store)
            self.assertEqual(len(store.list()), 3)
            self.assertEqual(server.route(store, 'GET', '/api/projects', {})[2], store.list())

    def test_inducing_requires_complete_low_scores(self):
        self.assertTrue(decisions.mechanisms(self.d))
        low = decisions.inducing_mechanisms(self.d)
        self.assertEqual({f for b in low for f in b['functions']}, {'F2', 'F4'})
        for scores in ([], [1], [None, 1, 1], [1, 2, 1]):
            d = copy.deepcopy(self.d)
            for f in d['functions'].values(): f['barriers'] = scores
            self.assertEqual(decisions.inducing_mechanisms(d), [], scores)
        for f in self.d['functions'].values(): f['barriers'] = [0]*3
        self.assertEqual({f for b in decisions.inducing_mechanisms(self.d) for f in b['functions']}, set(self.d['functions']))
        self.assertEqual(decisions.mechanisms(self.d), [])

    def test_mechanism_api_and_catalyst_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = server.Store(tmp); server.seed(store)
            obj = server.route(store, 'GET', '/api/projects/'+PID+'/context', {})[2]
            self.assertTrue(obj['blocking_mechanisms'])
            self.assertTrue(obj['inducing_mechanisms'])
            for stage in ('I', 'II'):
                self.assertTrue(render.catalyst(self.d, stage)['inducing_mechanisms'])
                md = render.catalyst_md(self.d, stage)
                self.assertIn('## Blocking mechanisms', md)
                self.assertIn('## Inducing mechanisms', md)
                self.assertIn('not an established causal mechanism', md)
        js = (Path(ROOT)/'tool/nsi_tool/web/app.js').read_text()
        self.assertIn('TIS blocking and inducing mechanisms', js)
        self.assertIn("['inducing_mechanisms','Inducing hypotheses']", js)
        self.assertIn('.filter(p => !p.legacy)', js)

    def test_ctcn_industry_form_only_ai_off(self):
        with patch.dict(os.environ, {}, clear=True):
            obj = ctcn.generate(self.d); md = ctcn.markdown(self.d)
        self.assertIn(ctcn.BANNER, md)
        self.assertIn('**Example data**', md)
        self.assertEqual(set(obj['fields']), set(ctcn.FIELDS))
        for key in ('name', 'date', 'signature'):
            self.assertEqual(obj['fields']['nde_signature.'+key], '')
        for key, value in obj['fields'].items():
            if key.startswith(('nde.', 'applicant.')): self.assertEqual(value, ctcn.PLACEHOLDER)
        self.assertIn('Antofagasta', obj['fields']['geographical_scope'])
        self.assertIn('Recommended CTCN request', obj['fields']['assistance.objective'])
        self.assertIn('water/desalination', obj['fields']['technology_barriers'].lower())
        self.assertNotIn('SUMP', md)
        self.assertNotIn('energy storage', md.lower())
        for heading in ('## Inducing mechanisms', '## Blocking mechanisms', '## Related EU / JRC work', '## Optional follow-on pathways'):
            self.assertNotIn(heading, md)
