import copy
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from nsi_fixtures import load
from nsi_tool import model, server, ctcn, render, ai, references

NATIONAL = 'montenegro-urban_mobility_sump'
CITY = NATIONAL + '-city-podgorica'


class AddendaTest(unittest.TestCase):
    def setUp(self):
        self.d = load('montenegro_sump.json')
        self.city = load('montenegro_podgorica_sump.json')

    def test_geo_migration_for_already_tec_document(self):
        d = copy.deepcopy(self.d)
        for k in ('geo_level', 'geo_name', 'parent_project_id'): d.pop(k)
        migrated = model.migrate_functions(d)
        self.assertEqual(migrated['geo_level'], 'national')
        self.assertNotIn('geo_level', d)
        self.assertEqual(model.migrate_functions(migrated), migrated)
        self.assertEqual(model.migrate(load('gambia_energy_storage.json'))['geo_level'], 'national')

    def test_child_id_does_not_collide(self):
        self.assertEqual(model.project_id('Montenegro','urban_mobility_sump'), NATIONAL)
        self.assertEqual(model.project_id('Montenegro','urban_mobility_sump','city','Podgorica'), CITY)
        self.assertNotEqual(CITY, model.project_id('Montenegro','urban_mobility_sump','city','Cetinje'))

    def test_fixtures_structure_stages_and_tags(self):
        for d in (self.d, self.city):
            self.assertEqual(model.validate(d), [])
            self.assertTrue(d['meta']['illustrative'])
            self.assertEqual(set(d['structure']), {'actors','institutions','networks','technologies'})
            self.assertEqual([s['stage'] for s in d['sump_stages']], ['baseline','strategies','targets/goals','results/monitoring'])
            self.assertTrue(all(not s['done'] for s in d['sump_stages']))
            self.assertTrue(all('SUMP' in x['tags'] for x in d['portfolio']))
        self.assertEqual(self.city['parent_project_id'], NATIONAL)

    def test_schema_rejects_bad_addenda(self):
        for key,value in [('geo_level','district'),('structure',[]),('sump_stages',[{'stage':'bad','done':False}]),('sump_gaps',[{'text':'x','functions':['F8']}]),('assumptions','bad'),('follow_on_pathways',['invented'])]:
            d = copy.deepcopy(self.d); d[key]=value
            self.assertTrue(model.validate(d), key)
        d=copy.deepcopy(self.d);d['portfolio'][0]['tags']=['bad'];self.assertTrue(model.validate(d))
        d=copy.deepcopy(self.city);d['geo_name']='';self.assertTrue(model.validate(d))

    def test_prior_and_new_evidence_types(self):
        for kind in ('NDC','LT-LEDS','TNA','BTR','other','actor','activity','risk','gap'):
            self.d['evidence'][0]['type']=kind
            self.assertEqual(model.validate(self.d), [], kind)

    def test_ctcn_scope_gaps_and_methods(self):
        national=ctcn.generate(self.d); city=ctcn.generate(self.city)
        self.assertIn('National: Montenegro',national['fields']['geographical_scope'])
        self.assertIn('Sub-national (city): Podgorica',city['fields']['geographical_scope'])
        self.assertIn(NATIONAL,city['fields']['geographical_scope'])
        for key in ('problem_statement','technology_barriers'):
            self.assertIn(self.city['sump_gaps'][0]['text'],city['fields'][key])
            self.assertIn('sump_gaps',next(a['sources'] for a in city['audit'] if a['field']==key))
        for ref in references.METHODS:
            self.assertIn(ref['url'],city['fields']['background_documents'])
        self.assertIn('not replacements',city['workshop_input'])

    def test_follow_on_defaults_regional_and_chile_selection(self):
        self.assertIn('NOT listed in the JRC/TEC', references.FOLLOW_BANNER)
        self.assertEqual(references.BASE_ROUTES, ['global_gateway'])
        for d in (self.d,self.city):
            r=references.follow_on(d)
            self.assertEqual(len(r['routes']),3)  # GG + wb_eip + wb_eib
            self.assertIn('NOT a funding commitment',r['banner'])
            self.assertTrue(any('not a Montenegro municipal project award' in x['note'] for x in r['routes']))
            for route in r['routes']:
                self.assertEqual(route['accessed'],'2026-10-28')
                self.assertTrue(route['url'].startswith('https://'))
                self.assertTrue(route['illustrative'])
        chile=load('chile_energy_storage.json')
        self.assertEqual(len(references.follow_on(chile)['routes']),1)  # BASE_ROUTES = [global_gateway] only
        chile['follow_on_pathways']=['chile_hydrogen','chile_minerals']
        self.assertEqual(len(references.follow_on(chile)['routes']),3)  # GG + chile pathways

    def test_two_catalyst_outputs_ai_off(self):
        with patch.dict(os.environ,{},clear=True):
            for stage in ('I','II'):
                obj=render.catalyst(self.city,stage)
                md=render.catalyst_md(self.city,stage)
                self.assertIn('Catalyst Plan ('+stage+')',md)
                self.assertIn('Example data',md)
                self.assertIn('Inputs to the JRC workshops',md)
                self.assertIn('Optional follow-on pathways',md)
                self.assertEqual(bool(obj['stress_results']),stage=='II')
                self.assertEqual(obj['accepted_ai'],[])

    def test_ai_only_two_kinds_and_human_acceptance(self):
        self.assertEqual(set(ai.KINDS),{'catalyst_i','catalyst_ii','progression_qa'})
        with self.assertRaises(ValueError): ai.draft(self.d,ai.Stub('x'),kind='narrative')
        seen=[]
        draft=ai.draft(self.d,lambda msgs: seen.append(json.loads(msgs[1]['content'])) or 'Capacity gap. [Source: functions.F5.barriers]\n',kind='catalyst_i')
        self.assertEqual(seen[0]['stress_results'],[])
        self.assertIn('structure',seen[0]['project'])
        self.assertEqual(render.catalyst(self.d,'I')['accepted_ai'],[])
        ai.decide(self.d,draft['id'],'accepted','Example reviewer')
        self.assertEqual(len(render.catalyst(self.d,'I')['accepted_ai']),1)
        self.assertEqual(render.catalyst(self.d,'II')['accepted_ai'],[])
        ai.draft(self.d,lambda msgs: seen.append(json.loads(msgs[1]['content'])) or 'Gap. [Source: functions.F5.barriers]\n',kind='catalyst_ii')
        self.assertTrue(seen[1]['stress_results'])

    def test_store_parent_rules_and_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=server.Store(tmp);server.seed(store)
            self.assertEqual([p['id'] for p in store.list()][:2],[NATIONAL,CITY])
            for parent in ('missing',CITY):
                child=copy.deepcopy(self.city);child['parent_project_id']=parent
                with self.assertRaises(server.Err): store.put(CITY,child)
            wrong=copy.deepcopy(self.city);wrong['meta']['country']='Elsewhere'
            with self.assertRaises(server.Err):store.put(CITY,wrong)
            root=copy.deepcopy(self.d);root.update(geo_level='city',geo_name='X')
            with self.assertRaises(server.Err):store.put(NATIONAL,root)
            self.assertEqual(store.get(NATIONAL)['geo_level'],'national')

    def test_seed_upgrade_preserves_existing_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            store=server.Store(tmp)
            d=copy.deepcopy(self.d);d["functions"]["F1"]["notes"]="User work"
            store.put(NATIONAL,d)
            server.seed(store)
            self.assertEqual(store.get(NATIONAL)["functions"]["F1"]["notes"],"User work")
            self.assertEqual(store.get(CITY)["parent_project_id"],NATIONAL)

    def test_regional_child_creation_and_exports(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,{},clear=True):
            store=server.Store(tmp);server.seed(store)
            payload={'country':'Montenegro','sector':'urban_mobility_sump','geo_level':'regional','geo_name':'Example region','parent_project_id':NATIONAL}
            code,_,result=server.route(store,'POST','/api/projects',payload)
            self.assertEqual(code,201)
            self.assertIn('-regional-',result['id'])
            for pid in (NATIONAL,CITY):
                for kind in ('ctcn.md','ctcn-audit.json','catalyst-i.md','catalyst-ii.md','catalyst-i.json','catalyst-ii.json'):
                    code,_,content=server.route(store,'GET','/api/projects/'+pid+'/export/'+kind,{})
                    self.assertEqual(code,200)
                    if kind.startswith('catalyst-'): self.assertIn('Global Gateway',content)
                    else: self.assertNotIn('Optional follow-on pathways',content)
            with patch.object(ai,'get_provider',return_value=ai.Stub('x')):
                with self.assertRaises(server.Err) as err:
                    server.route(store,'POST','/api/projects/'+CITY+'/ai',{'kind':'gaps'})
                self.assertEqual(err.exception.code,400)
