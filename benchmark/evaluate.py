"""Offline field coverage and independently specified golden snippets."""
import json
from pathlib import Path
from nsi_tool import ctcn, model
ROOT = Path(__file__).resolve().parents[1]

def evaluate():
    gold = json.loads((ROOT/'benchmark/montenegro-golden.json').read_text())
    d = model.migrate_functions(json.loads((ROOT/'examples'/gold['case']).read_text()))
    d['ctcn_decisions'] = gold['decisions']
    d.get('ctcn', {}).pop('assistance.objective', None)  # benchmark generated mapping, not fixture's editable override
    form = ctcn.generate(d)
    fields = form['fields']
    assert all(fields[k] == v for k,v in gold['expected'].items())
    assert gold['required_activity_id']+' (' in fields['assistance.activities']
    assert gold['excluded_activity_id']+' (' not in fields['assistance.activities']
    covered = set(fields) & set(ctcn.FIELDS)
    audited = {a['field'] for a in form['audit']}
    assert covered == set(ctcn.FIELDS) == audited
    return {'field_coverage': len(covered)/len(ctcn.FIELDS), 'fields': len(covered),
            'audit_coverage': len(audited)/len(ctcn.FIELDS),
            'placeholder_fields': sum(a['origin']=='placeholder' for a in form['audit']),
            'golden_checks': 'passed', 'nde_signoff': False}

if __name__ == '__main__': print(json.dumps(evaluate(), indent=2))
