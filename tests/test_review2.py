"""Regression checks for the read-only Claude review findings."""
import json
import subprocess
import unittest
from pathlib import Path
from nsi_fixtures import load, ROOT
from nsi_tool import model, context, ctcn, render


class Review2Test(unittest.TestCase):
    def test_radar_zero_and_null_gaps(self):
        script = """
const assert = require('node:assert/strict');
const radar = require('./tool/nsi_tool/web/radar.js');
const out = radar.build({series:[{id:'test', values:[0,null,3,2.5,null,1,0]}], showTable:true});
for (const [axis, value] of [['F1',0],['F3',3],['F4',2.5],['F6',1],['F7',0]]) {
  assert.ok(out.svg.includes(`data-axis="${axis}" data-value="${value}"`));
}
assert.ok(!out.svg.includes('data-axis="F2"'));
assert.ok(!out.svg.includes('data-axis="F5"'));
assert.ok(!out.svg.includes('data-series="test"')); // no filled polygon across gaps
assert.equal((out.svg.match(/data-series-segment="test"/g)||[]).length, 3);
assert.equal((out.table.match(/Not assessed/g)||[]).length, 2);
assert.ok(out.html.includes('0 = no barrier … 3 = severe'));
assert.ok(!out.svg.includes('NaN'));
"""
        subprocess.run(['node', '-e', script], cwd=ROOT, check=True, capture_output=True, text=True)

    def test_old_review_metadata_migrates(self):
        d = load('chile_energy_storage.json')
        d['meta'].update(status='final', signed_off_by='Legacy reviewer')
        d = model.migrate_functions(d)
        self.assertEqual(d['meta']['status'], 'reviewed')
        self.assertEqual(d['meta']['reviewed_by'], 'Legacy reviewer')
        self.assertNotIn('signed_off_by', d['meta'])

    def test_supplied_reference_has_no_access_claim(self):
        d = load('chile_energy_storage.json')
        item = next(x for x in context.related_work(d)['items'] if x['id'] == 'tec_jrc_shortlist')
        self.assertFalse(item.get('accessed'))
        self.assertEqual(item['note'], 'supplied reference; not independently retrieved')
        self.assertIn('supplied, not retrieved', context.related_md(d))

    def test_ctcn_form_only_both_markdown_paths(self):
        d = load('montenegro_sump.json')
        self.assertEqual(render.ctcn_md(d), ctcn.markdown(d))
        obj = ctcn.generate(d)
        for key in ('follow_on_pathways', 'related_eu_jrc', 'accepted_ai'):
            self.assertNotIn(key, obj)
        self.assertEqual(obj['fields']['nde_signature.signature'], '')
        self.assertIn('TEC', obj['fields']['background_documents'])

    def test_numeric_fixture_evidence_is_sourced_or_removed(self):
        import re
        for filename in ('chile_energy_storage.json', 'gambia_energy_storage_v2.json'):
            d = json.loads((Path(ROOT) / 'examples' / filename).read_text())
            for item in d['evidence']:
                if re.search(r'\d', item.get('excerpt', '')):
                    self.assertTrue(item.get('url', '').startswith('https://'), item)
                    self.assertEqual(item.get('accessed'), '2026-10-28', item)
