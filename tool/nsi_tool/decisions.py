"""Human choices and transparent mechanism hypotheses; never NDE approval."""
from .framework import FUNCTIONS

def validate(d):
    value = d.get('ctcn_decisions', {})
    if not isinstance(value, dict): return ['ctcn_decisions must be an object']
    errors = []
    if set(value) - {'objective', 'portfolio_ids', 'gap_indexes'}: errors.append('Unknown CTCN decision key')
    if not isinstance(value.get('objective', ''), str): errors.append('Decision objective must be text')
    for key, allowed in [('portfolio_ids', {p.get('id') for p in d.get('portfolio', []) if isinstance(p, dict)}),
                         ('gap_indexes', set(range(len(d.get('sump_gaps', [])))) )]:
        items = value.get(key, [])
        if not isinstance(items, list) or any(type(i) not in (str, int) or i not in allowed for i in items):
            errors.append('Invalid decision references: '+key)
    return errors


def skeleton(d):
    choices = d.get('ctcn_decisions', {})
    selected = choices.get('portfolio_ids', [])
    gaps = choices.get('gap_indexes', [])
    links = {}
    if choices.get('objective', '').strip(): links['assistance.objective'] = ['ctcn_decisions.objective']
    if selected: links['assistance.activities'] = ['portfolio.'+p for p in selected]
    if gaps:
        for field in ('problem_statement', 'technology_barriers'):
            links[field] = ['sump_gaps.'+str(i) for i in gaps]
    return {'status': 'human choices recorded; NDE review required' if links else 'decision required',
            'choices': choices, 'field_links': links,
            'review_note': 'Reviewer check (human) is not NDE sign-off. Signature remains empty.'}


def mechanisms(d):
    """Local discussion prompts, not a canonical or validated TIS diagnosis."""
    result = []
    for name, fs, icon in [('Knowledge and learning gaps', ['F1','F7'], 'gap'),
                           ('Experimentation and market barriers', ['F2','F3'], 'activity'),
                           ('Direction and legitimacy barriers', ['F4','F6'], 'institutions'),
                           ('Resource constraints', ['F5'], 'risk')]:
        affected = [f for f in fs if any(isinstance(x, (int, float)) and x >= 2 for x in d['functions'][f].get('barriers', []))]
        if affected:
            result.append({'title': name, 'functions': affected, 'icon': icon,
                           'sources': ['functions.'+f+'.barriers' for f in affected],
                           'evidence': sorted({e for f in affected for e in d['functions'][f].get('evidence', [])}),
                           'status': 'Hypothesis for workshop review; not an established causal mechanism'})
    return result


def inducing_mechanisms(d):
    """Low, complete scores suggest enabling hypotheses, never proven causation."""
    result = []
    for name, fs, icon in [('Knowledge and learning opportunities', ['F1', 'F7'], 'gap'),
                           ('Experimentation and market opportunities', ['F2', 'F3'], 'activity'),
                           ('Direction and legitimacy opportunities', ['F4', 'F6'], 'institutions'),
                           ('Resource opportunities', ['F5'], 'risk')]:
        affected = []
        for f in fs:
            scores = d['functions'][f].get('barriers', [])
            if len(scores) == len(FUNCTIONS[f][1]) and all(type(x) in (int, float) and 0 <= x <= 1 for x in scores):
                affected.append(f)
        if affected:
            result.append({'title': name, 'functions': affected, 'icon': icon,
                           'sources': ['functions.'+f+'.barriers' for f in affected],
                           'evidence': sorted({e for f in affected for e in d['functions'][f].get('evidence', [])}),
                           'status': 'Hypothesis for workshop review; not an established causal mechanism'})
    return result
