import copy
import json
import tempfile
import unittest
from nsi_fixtures import load
from nsi_tool import public_evidence as evidence, server


class PrdEvidenceTest(unittest.TestCase):
    def test_ctcn_snapshot_coverage_and_montenegro_peers(self):
        result=evidence.peers('Montenegro')
        self.assertEqual((result['snapshot_total'],result['country_count']),(407,0))
        self.assertEqual({r['countries'] for r in result['items']},{'Panama','Albania'})
        self.assertIn('not a Montenegro',result['framing'])
        self.assertTrue(all(r['relationship']=='peer, not Montenegro history' for r in result['items']))
        self.assertEqual(result['source_url'],'https://www.ctc-n.org/open-data-export.csv')
        self.assertEqual(result['credit'],'CTCN/UNEP')
        self.assertNotIn('licence',result)

    def test_chile_history_includes_multi_country_rows(self):
        result=evidence.peers('Chile')
        self.assertEqual(result['country_count'],9)
        self.assertEqual(len(result['items']),3)
        self.assertTrue(all(r['countries']=='Chile' for r in result['items']))
        self.assertIn('multi-country',result['framing'])

    def test_raw_indicator_values_and_missingness(self):
        chl={v['id']:v for v in evidence.indicators('Chile')}
        mne={v['id']:v for v in evidence.indicators('Montenegro')}
        self.assertEqual(chl['GB.XPD.RSDV.GD.ZS']['value'],0.39205)
        self.assertEqual(mne['GB.XPD.RSDV.GD.ZS']['year'],2019)
        self.assertEqual(chl['STIP-count']['value'],126)
        self.assertEqual(mne['STIP-count']['value'],33)
        self.assertEqual(chl['GII-rank']['value'],51)
        self.assertEqual(mne['GII-rank']['value'],76)
        self.assertIsNone(mne['SE.XPD.TOTL.GD.ZS']['value'])
        self.assertIn('not zero',mne['SE.XPD.TOTL.GD.ZS']['note'])

    def test_every_context_value_has_provenance(self):
        for country in ('Montenegro','Chile'):
            d=load('montenegro_sump.json');d['meta']['country']=country
            pack=evidence.pack(d)
            for item in pack['indicators']+pack['stip_examples']+pack['ctcn']['items']+pack['links']:
                self.assertEqual(item['accessed'],'2026-10-28')
                self.assertTrue(item['url'].startswith(('https://','http://')))
            self.assertTrue(all(i['scope']=='national' for i in pack['indicators']))

    def test_city_context_not_scores_and_link_only_sources(self):
        city=load('montenegro_podgorica_sump.json');before=copy.deepcopy(city)
        pack=evidence.pack(city)
        self.assertEqual(city,before)
        self.assertIn('national context',pack['scope_note'])
        self.assertTrue(any('S3' in r['title'] for r in pack['links']))
        self.assertTrue(all(set(r)=={'title','url','accessed'} for r in pack['links']))
        city['meta']['country']='Chile'
        self.assertFalse(any('S3' in r['title'] for r in evidence.pack(city)['links']))
        self.assertFalse(any('IEA' in r['source'] for r in pack['indicators']))

    def test_local_endpoint_and_thin_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=server.Store(tmp);server.seed(store)
            status,_,pack=server.route(store,'GET','/api/projects/montenegro-urban_mobility_sump/public-evidence',{})
            self.assertEqual(status,200)
            self.assertEqual(pack['ctcn']['country_count'],0)
            status,_,text=server.route(store,'GET','/api/evidence-citations',{})
            self.assertEqual(status,200)
            self.assertIn('CTCN/UNEP',text)
        self.assertNotIn('Request NDE',evidence.rows('ctcn-open-data-export.csv')[0])
        self.assertEqual(evidence.indicators('Unknown'),[])
