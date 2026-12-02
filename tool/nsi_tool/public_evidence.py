"""Read-only public snapshot context. Never generates or overwrites diagnostic scores."""
from .copy_text import clean
import csv
import json
from pathlib import Path

DATA = Path(__file__).with_name('data') / 'prd_build'
DATE = '2026-10-28'
CTCN_URL = 'https://www.ctc-n.org/open-data-export.csv'
STIP_URL = 'https://stip.oecd.org/assets/downloads/STIP_Survey.csv'
GII_URL = 'https://www.wipo.int/gii-ranking/data/rankings_2026.csv'
CODES = {'Chile':'CHL', 'Montenegro':'MNE'}
FUNCTIONS = {
 'GB.XPD.RSDV.GD.ZS':['F1'], 'SP.POP.SCIE.RD.P6':['F1'], 'IP.JRN.ARTC.SC':['F1'],
 'IC.BUS.NDNS.ZS':['F2'], 'IP.PAT.RESD':['F2'], 'TX.VAL.TECH.MF.ZS':['F3','F7'],
 'NV.IND.MANF.ZS':['F3'], 'TX.VAL.ICTG.ZS.UN':['F3'], 'SE.TER.ENRR':['F4'],
 'FS.AST.PRVT.GD.ZS':['F5'], 'BX.KLT.DINV.WD.GD.ZS':['F5'], 'SE.XPD.TOTL.GD.ZS':['F5'],
}

def rows(name):
    with (DATA/name).open(encoding='utf-8-sig', newline='') as f: return clean(list(csv.DictReader(f)))


def peers(country):
    all_rows = rows('ctcn-open-data-export.csv')
    matches = [r for r in all_rows if country in [c.strip() for c in r['Countries'].split(',')]]
    if country == 'Montenegro':
        selected = [r for r in all_rows if r['Reference number'] in ('2017000033','2015000048')]
        note = 'No Montenegro TAs in this snapshot. Panama mobility is a thematic peer; Albania energy efficiency is a Western Balkans planning peer, not a Montenegro or municipal mobility project.'
    elif country == 'Chile':
        selected = [r for r in matches if r['Reference number'] in ('2015000052','2022000046','2021000010')]
        note = 'Chile history in this snapshot includes multi-country TAs. Selected industry/circular-economy/TNA examples are context, not proof of fit or acceptance for a new request.'
    else:
        selected = []
        note = 'No benchmark selection configured for this country.'
    return {'country':country, 'country_count':len(matches), 'snapshot_total':len(all_rows),
            'source_url':CTCN_URL, 'accessed':DATE, 'credit':'CTCN/UNEP',
            'framing':note, 'items':[{'id':r['Reference number'], 'title':r['Title'], 'url':r['URL'],
              'countries':r['Countries'], 'objective':r['Objective'], 'sectors':r['Sectors'],
              'phase':r['Phase'], 'assistance_type':r['Final type of assistance'],
              'source_url':CTCN_URL, 'accessed':DATE, 'credit':'CTCN/UNEP',
              'relationship':'peer, not Montenegro history' if country=='Montenegro' else 'Chile TA history'} for r in selected]}


def indicators(country):
    code = CODES.get(country)
    if not code: return []
    result = []
    for path in sorted((DATA/'wb').glob('*.json')):
        records = json.loads(path.read_text())[1]
        candidates = [r for r in records if r['countryiso3code']==code and r['value'] is not None]
        latest = max(candidates, key=lambda r:int(r['date'])) if candidates else None
        result.append({'id':path.stem, 'label':records[0]['indicator']['value'],
            'value':latest['value'] if latest else None, 'year':int(latest['date']) if latest else None,
            'functions':FUNCTIONS[path.stem], 'source':'World Bank WDI',
            'url':'https://data.worldbank.org/indicator/'+path.stem,
            'source_url':'https://api.worldbank.org/v2/country/CHL;MNE/indicator/'+path.stem+'?format=json&date=2015:2025&per_page=60',
            'accessed':DATE, 'scope':'national',
            'note':'Latest non-null in supplied 2015-2025 window; not a function score.' if latest else 'No non-null observation in supplied window; not zero.'})
    stip = [r for r in rows('stip-chl-mne-seed.csv') if r['CountryCode']==code]
    result.append({'id':'STIP-count','label':'STIP Compass initiatives in country seed','value':len(stip),
        'year':2026,'functions':['F4','F6'],'source':'EC-OECD (2026), STIP Compass, edition 10/2026',
        'url':STIP_URL,'accessed':DATE,'scope':'national', 'note':'Snapshot count, not function strength; initiative SurveyYear may differ.'})
    gii = next(r for r in rows('rankings_2026.csv') if r['Economy']==country)
    result.append({'id':'GII-rank','label':'GII 2026 overall rank','value':int(gii['GII rank']),
        'year':2026,'functions':['F2','F6'],'source':'WIPO GII 2026','url':GII_URL,'accessed':DATE,
        'scope':'national','note':'Overall national rank; not a city or TEC function score.'})
    return result


def pack(d):
    country=d['meta']['country']
    policies = [r for r in rows('stip-chl-mne-seed.csv') if r['CountryCode']==CODES.get(country)]
    links = []
    if country in CODES:
        links.append({'title':'IEA policies: link-out only', 'url':'https://www.iea.org/policies?country='+country, 'accessed':DATE})
    if country=='Montenegro':
        links.append({'title':'S3 / Eye@RIS3: Montenegro place-based framing only',
            'url':'https://place-based-innovation.ec.europa.eu/projects-0/eyeris3-innovation-priorities-europe_en','accessed':DATE})
    return {'banner':'Public snapshot context for Example assessments. Illustrative indicator-to-function associations; no automatic scoring, NDE validation or submission eligibility inferred.',
        'scope_note':'All indicators are national context, including when viewing a regional or city case.',
        'ctcn':peers(country), 'indicators':indicators(country),
        'stip_examples':[{'title':r['NameEnglish'],'id':r['InitiativeID'],'url':r['InitiativeID'],
            'survey_year':r['SurveyYear'],'source_url':STIP_URL,'accessed':DATE,
            'credit':'EC-OECD (2026), STIP Compass, edition 10/2026'} for r in policies[:3]],
        'links':links}
