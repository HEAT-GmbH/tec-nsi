import tempfile
import unittest
from nsi_fixtures import load
from nsi_tool import context, model, render, ctcn, server


class ContextTest(unittest.TestCase):
    def test_mobility_mapping_tracks_case_edits(self):
        d = load('montenegro_sump.json')
        d['portfolio'] = []
        d['sump_gaps'] = [{'text': 'Example new gap', 'functions': ['F1']}]
        blocks = context.green_pathway(d)['blocks']
        self.assertEqual([b['id'] for b in blocks], ['overview', 'mobility'])
        self.assertEqual(blocks[1]['gaps'], ['Example new gap'])
        self.assertEqual(blocks[1]['portfolio_ids'], [])
        self.assertIn('sump_gaps.0', blocks[1]['sources'])
        self.assertNotIn('sump_gaps.0', blocks[0]['sources'])

    def test_sector_wiring_and_optional_disable(self):
        d = load('montenegro_sump.json')
        for sector in ('industry', 'hydrogen', 'crm', 'critical_raw_materials'):
            d['meta']['sector'] = sector
            self.assertEqual(len(context.green_pathway(d)['blocks']), 5)
        d['climate_neutrality_enabled'] = False
        self.assertEqual(context.green_pathway(d)['blocks'], [])
        self.assertEqual(context.green_md(d), '')
        d['meta']['sector'] = 'urban_mobility_sump'
        d['climate_neutrality_enabled'] = 'false'
        self.assertTrue(model.validate(d))

    def test_country_context_and_city_emphasis(self):
        city = load('montenegro_podgorica_sump.json')
        refs = context.related_work(city)['items']
        self.assertEqual(refs[0]['id'], 'cities_mission')
        self.assertEqual(len(refs), 4)
        city['meta']['country'] = 'Chile'
        self.assertEqual({r['id'] for r in context.related_work(city)['items']},
                         {'chile_rmis', 'tec_jrc_shortlist', 'shift'})
        city['meta']['country'] = 'Other'
        self.assertEqual(context.related_work(city)['items'], [])

    def test_exports_have_cautions_and_dates(self):
        for filename in ('montenegro_sump.json', 'montenegro_podgorica_sump.json'):
            d = load(filename)
            for stage in ('I', 'II'):
                obj = render.catalyst(d, stage)
                md = render.catalyst_md(d, stage)
                self.assertIn('NOT a compliance check', md)
                self.assertIn('NOT official TEC endorsement', md)
                self.assertIn('2026-10-28', md)
                self.assertEqual(len(obj['climate_neutrality']['blocks']), 2)
                self.assertEqual(len(obj['related_eu_jrc']['items']), 4)
            self.assertNotIn('related_eu_jrc', ctcn.generate(d))
            self.assertNotIn('Related EU / JRC work', ctcn.markdown(d))

    def test_api_toggle_persists_and_export_omits_pathway(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = server.Store(tmp)
            server.seed(store)
            base = '/api/projects/montenegro-urban_mobility_sump'
            self.assertEqual(server.route(store, 'GET', base+'/context', {})[0], 200)
            server.route(store, 'PUT', base, {'climate_neutrality_enabled': False})
            obj = server.route(store, 'GET', base+'/context', {})[2]
            self.assertFalse(obj['climate_neutrality']['enabled'])
            md = server.route(store, 'GET', base+'/export/catalyst-i.md', {})[2]
            self.assertNotIn('## Pathway to climate neutrality', md)
            self.assertIn('Related EU / JRC work', md)
