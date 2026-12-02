"""Public methodological references and illustrative follow-on routes, checked 2026-10-28."""
DATE = '2026-10-28'
WORKSHOP_INPUT = 'Inputs to the JRC workshops (Workshop 1 / Workshop 2); not replacements for workshops.'
METHODS = [
 {'id':'TEC-NSI', 'title':'TEC NSI products: primary methodology', 'url':'https://unfccc.int/ttclear/tec/NSI.html'},
 {'id':'TEC-SPM-2023', 'title':'TEC Summary for Policymakers (2023): Good practices and lessons learned on setup and implementation of NSI', 'url':'https://unfccc.int/ttclear/misc_/StaticFiles/gnwoerk_static/TEC_NSI/e916e1987f7a4cc48cc2cf67bbeae2f3/68f819ae06bb4ab5a4b708fc6ed555a9.pdf'},
 {'id':'JRC-TEC33', 'title':'TEC 33 Agenda item 4.a.i methodological guide (Oppelt + Matti / JRC), Bonn Sep 2026: workshop layer; implementation follows supplied summary and local TEC33 presentation', 'url':'https://unfccc.int/ttclear/tec/meetings.html'},
]
FOLLOW_BANNER = ('Illustrative partnership and investment routes after CTCN TA: NOT listed in the JRC/TEC methodological guide; NOT an endorsement. EU Global Gateway (example) is the default illustrative finance label. NOT an official CTCN or TEC link, NOT a funding commitment. Eligibility and fit require separate review.')
ROUTES = {
 'global_gateway': ('EU Global Gateway (example)', 'https://commission.europa.eu/topics/international-partnerships/global-gateway_en', 'General partnership and investment framework; no project award inferred.'),
 'wb_eip': ('Western Balkans Economic and Investment Plan / Global Gateway (October 2024)', 'https://enlargement.ec.europa.eu/document/download/a162c664-cccd-449f-ae3d-b9bdf4567dd3_en?filename=EIP-WB-GG-october+2024.pdf', 'Regional sustainable transport and Green Agenda framing, including urban mobility; not a Montenegro municipal project award.'),
 'wb_eib': ('EIB: Western Balkans transport under the EIP', 'https://www.eib.org/en/stories/western-balkans-transport-integration-funding-upgrades-rail-road-waterway-eu', 'Regional transport context includes Montenegro rail sections and Port of Bar technical assistance; not a municipal SUMP award.'),
 'chile_hydrogen': ("Developing Chile’s Green Hydrogen potential", 'https://international-partnerships.ec.europa.eu/policies/global-gateway/developing-chiles-green-hydrogen-potential_en', 'Verified public Global Gateway example; relevance to this diagnostic requires review.'),
 'chile_minerals': ('Lithium and copper value chains in Chile and Argentina', 'https://international-partnerships.ec.europa.eu/policies/global-gateway/development-critical-raw-materials-value-chains-lithium-and-copper-chile-and-argentina_en', 'Verified public Global Gateway example; not a commitment to this case.'),
}
BASE_ROUTES = ['global_gateway']
OPTIONAL_ROUTES = []  # non-default climate-fund examples are not offered in UI or exports


def ui_routes():
    """Routes offered in the SPA (excludes non-default climate-fund examples)."""
    return {k: v for k, v in ROUTES.items() if k not in OPTIONAL_ROUTES}




def method_text():
    return '\n'.join(f"- {r['title']}: {r['url']} (accessed {DATE})" for r in METHODS)


def follow_on(d):
    selected = [k for k in dict.fromkeys(BASE_ROUTES + d.get('follow_on_pathways', [])) if k in ROUTES and k not in OPTIONAL_ROUTES]
    return {'banner': FOLLOW_BANNER, 'routes': [dict(id=k, title=ROUTES[k][0], url=ROUTES[k][1], note=ROUTES[k][2], accessed=DATE, illustrative=True) for k in selected]}


def follow_md(d):
    result = follow_on(d)
    return '\n\n## Optional follow-on pathways\n\n' + result['banner'] + '\n\n' + '\n'.join(f"- Example: {r['title']}: {r['note']} {r['url']} (accessed {r['accessed']})" for r in result['routes']) + '\n'
