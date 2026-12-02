"""Fixed, optional policy inspiration and EU/JRC context. No AI or network calls."""
from .references import DATE

GREEN_BANNER = ('Example: inspiration for non-EU countries drawing on European Green Deal elements; '
                'NOT EU law, NOT an official EU/TEC/JRC assessment, NOT a compliance check. '
                'Mappings are illustrative discussion prompts, not a quantified neutrality pathway.')
RELATED_BANNER = ('Example / contextual references: NOT claiming JRC runs the SUMP, '
                  'NOT Horizon Europe consortium co-ownership, NOT official TEC endorsement.')
BLOCKS = {
 'overview': ('European Green Deal overview', ['https://commission.europa.eu/strategy-and-policy/priorities-2019-2024/european-green-deal_en'], ['F4','F5','F6'], 'Discuss direction, capacity and an inclusive transition.'),
 'mobility': ('Sustainable and smart mobility', ['https://transport.ec.europa.eu/transport-themes/mobility-strategy_en','https://commission.europa.eu/topics/transport-and-tourism/transport-and-green-deal_en'], ['F1','F2','F3','F4','F5','F6','F7'], 'Use baseline, delivery and monitoring gaps to discuss sustainable mobility measures.'),
 'industry': ('Clean industry', ['https://commission.europa.eu/topics/competitiveness/clean-industrial-deal_en'], ['F2','F3','F4','F5'], 'Discuss industrial innovation and investment preparation.'),
 'circular': ('Circular economy', ['https://environment.ec.europa.eu/strategy/circular-economy_en'], ['F1','F2','F3','F7'], 'Discuss resource efficiency, shared learning and circular value chains.'),
 'hydrogen': ('Clean energy / hydrogen', ['https://energy.ec.europa.eu/topics/eus-energy-system/hydrogen_en'], ['F1','F2','F3','F5'], 'Assess technology and infrastructure needs; hydrogen suitability is not assumed.'),
 'water_resilience': ('Water resilience and climate adaptation', ['https://climate.ec.europa.eu/eu-action/adaptation-climate-change_en', 'https://environment.ec.europa.eu/topics/water_en'], ['F1','F2','F3','F4','F5','F6','F7'], 'Use basin, urban and industrial water-energy-food nexus gaps to discuss resilience, nature-based solutions, digital monitoring and governance.'),
 'just_transition': ('Just Transition idea', ['https://commission.europa.eu/topics/regional-and-urban-policy/just-transition-mechanism_en'], ['F4','F5','F6'], 'Discuss skills, participation and distributional effects; no EU funding eligibility implied.'),
}
SECTOR_BLOCKS = {
 'water_resilience':['overview','water_resilience','circular','just_transition'],
 'urban_mobility_sump':['overview','mobility'], 'urban_mobility':['overview','mobility'],
 **{k:['overview','industry','circular','hydrogen','just_transition'] for k in ('industry','hydrogen','crm','critical_raw_materials')},
}
RELATED = {
 'montenegro_s3': ('JRC145542: Mapping Montenegro’s potential in Smart Specialisation', ['https://publications.jrc.ec.europa.eu/repository/handle/JRC145542'], 'National innovation context; not a SUMP assessment.'),
 's3_hub': ('S3 Knowledge Hub / Innovation in EU Enlargement and Neighbourhood', ['https://joint-research-centre.ec.europa.eu/projects-and-activities/territorial-development/innovation-eu-enlargement-and-neighbourhood-region_en','https://joint-research-centre.ec.europa.eu/projects-and-activities/territorial-development/innovation-eu-enlargement-and-neighbourhood-region/s3-knowledge-hub_en'], 'JRC smart-specialisation knowledge resources.'),
 'cities_mission': ('Cities Mission / Podgorica context and JRC146633 science support', ['https://publications.jrc.ec.europa.eu/repository/handle/JRC146633','https://research-and-innovation.ec.europa.eu/news/all-research-and-innovation-news/european-commission-awards-eu-mission-label-39-new-cities-2025-05-07_en','https://netzerocities.eu/mission-cities/'], 'Cities Mission context and general JRC scientific support; does not imply JRC operates this illustrative municipal SUMP.'),
 'wb_energy': ('JRC146627: Energy transition in the Western Balkans', ['https://publications.jrc.ec.europa.eu/repository/handle/JRC146627'], 'Regional energy-transition context, not a municipal project award.'),
 'chile_rmis': ('JRC RMIS: Chile fiche and copper/lithium profiles', ['https://rmis.jrc.ec.europa.eu/','https://rmis.jrc.ec.europa.eu/uploads/Chile_country_fiche_revised.pdf','https://rmis.jrc.ec.europa.eu/rmp/Copper','https://rmis.jrc.ec.europa.eu/rmp/Lithium'], 'Raw-materials information resources; no project partnership implied.'),
 'tec_jrc_shortlist': ('TEC × JRC NSI shortlist: TEC 33 Agenda 4.a.i', ['https://unfccc.int/ttclear/misc_/StaticFiles/gnwoerk_static/tn_meetings/fe31d92402b24c24b8e20773a0fcaeb5/2c18bf7ce0184164adad4af0eff5636b.pdf'], 'supplied reference; not independently retrieved'),
 'shift': ('SHIFT / Navigating Opportunity Spaces: JRC141403', ['https://place-based-innovation.ec.europa.eu/projects-0/transformative-innovation-climate-resilience_en','https://publications.jrc.ec.europa.eu/repository/handle/JRC141403'], 'Transformative innovation methods; no Chile project ownership asserted.'),
}
COUNTRY_RELATED = {'Montenegro':['montenegro_s3','s3_hub','cities_mission','wb_energy'],
                   'Chile':['chile_rmis','tec_jrc_shortlist','shift']}


def green_pathway(d):
    enabled = d.get('climate_neutrality_enabled', True)
    blocks = []
    for key in SECTOR_BLOCKS.get(d['meta']['sector'], []) if enabled else []:
        title, urls, functions, prompt = BLOCKS[key]
        fs = [f for f in functions if f in d['functions']]
        items = [p for p in d.get('portfolio', []) if set(p.get('functions', [])) & set(fs)]
        gaps = [(n,g) for n,g in enumerate(d.get('sump_gaps', [])) if set(g['functions']) & set(fs)]
        blocks.append(dict(id=key, title=title, urls=urls, accessed=DATE, illustrative=True,
                           prompt=prompt, functions=fs, portfolio_ids=[p['id'] for p in items],
                           gaps=[g['text'] for _,g in gaps],
                           sources=['functions.'+f for f in fs] + ['portfolio.'+p['id'] for p in items] + ['sump_gaps.'+str(n) for n,_ in gaps]))
    return {'title':'Pathway to climate neutrality', 'banner':GREEN_BANNER, 'enabled':enabled, 'blocks':blocks}


def related_work(d):
    keys = COUNTRY_RELATED.get(d['meta']['country'], [])
    if d.get('geo_level') == 'city' and d.get('geo_name','').lower() == 'podgorica':
        keys = sorted(keys, key=lambda k: k != 'cities_mission')
    return {'title':'Related EU / JRC work', 'banner':RELATED_BANNER,
            'items':[dict(id=k, title=RELATED[k][0], urls=RELATED[k][1], note=RELATED[k][2], accessed=None if k == "tec_jrc_shortlist" else DATE, retrieval_status="supplied, not retrieved" if k == "tec_jrc_shortlist" else "retrieved", illustrative=True) for k in keys]}


def green_md(d):
    section = green_pathway(d)
    if not section['enabled'] or not section['blocks']: return ''
    out = ['\n## Pathway to climate neutrality (optional)', '', GREEN_BANNER]
    for b in section['blocks']:
        out += ['', '- Example: **'+b['title']+'**: '+b['prompt'],
                '  Case mapping: '+', '.join(b['sources'])+'.']
        out += ['  '+url+' (accessed '+DATE+').' for url in b['urls']]
    return '\n'.join(out)+'\n'


def related_md(d):
    section = related_work(d)
    if not section['items']: return ''
    out = ['\n## Related EU / JRC work', '', RELATED_BANNER]
    for item in section['items']:
        out += ['', '- Example: **'+item['title']+'**: '+item['note']]
        out += ['  '+url+' ('+('accessed '+item['accessed'] if item['accessed'] else 'supplied, not retrieved')+').' for url in item['urls']]
    return '\n'.join(out)+'\n'
