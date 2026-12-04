"""Human choices and transparent mechanism hypotheses; never NDE approval."""
from .framework import FUNCTIONS

ALLOWED_DECISION_KEYS = {
    'objective', 'portfolio_ids', 'gap_indexes',
    'climate_objective', 'pow_area', 'enablers', 'ta_modalities',
    'deliverables', 'timeframe', 'gender_measures', 'nda_coordination', 'incubator_needed',
}


def validate(d):
    value = d.get('ctcn_decisions', {})
    if not isinstance(value, dict): return ['ctcn_decisions must be an object']
    errors = []
    if set(value) - ALLOWED_DECISION_KEYS: errors.append('Unknown CTCN decision key')
    for text_key in ('objective', 'climate_objective', 'pow_area', 'timeframe', 'nda_coordination'):
        if text_key in value and not isinstance(value.get(text_key, ''), str):
            errors.append(f'Decision {text_key} must be text')
    for list_key in ('enablers', 'ta_modalities', 'deliverables', 'gender_measures'):
        if list_key in value and (not isinstance(value[list_key], list) or any(not isinstance(x, str) for x in value[list_key])):
            errors.append(f'Decision {list_key} must be a list of strings')
    if 'incubator_needed' in value and type(value['incubator_needed']) is not bool:
        errors.append('Decision incubator_needed must be boolean')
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
    if choices.get('climate_objective', '').strip(): links['climate_objective'] = ['ctcn_decisions.climate_objective']
    if choices.get('pow_area', '').strip() or choices.get('enablers'): links['pow_contribution'] = ['ctcn_decisions.pow_area']
    if choices.get('deliverables'): links['assistance.deliverables'] = ['ctcn_decisions.deliverables']
    if choices.get('timeframe', '').strip(): links['timeframe'] = ['ctcn_decisions.timeframe']
    if choices.get('gender_measures'): links['gender_cobenefits'] = ['ctcn_decisions.gender_measures']
    if choices.get('nda_coordination', '').strip(): links['gcf_readiness'] = ['ctcn_decisions.nda_coordination']
    if 'incubator_needed' in choices: links['incubator_support'] = ['ctcn_decisions.incubator_needed']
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
