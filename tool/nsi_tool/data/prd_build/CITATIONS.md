# Cached open data — citations (access 28.10.2026 Europe/Berlin)

Keep uncommitted. Do not scrape login-gated pages. Respect CTCN robots.txt Crawl-delay: 10.

## CTCN Technical Assistance open data
- File: `ctcn-open-data-export.csv` (407 TA rows)
- Source URL: https://www.ctc-n.org/open-data-export.csv
- Open-data page: https://www.ctc-n.org/open-data
- Credit: CTCN / UNEP (CTCN publishes TA as open data). **Do not claim a Creative Commons licence** — none found on open-data/disclaimer (28.10.2026).
- Do **not** use https://www.ctc-n.org/api/projects as the benchmark source (returns only ~10 records).
- robots.txt: Crawl-delay: 10; avoid /admin/, /user/login/, /search/.

## EC-OECD STIP Compass
- Full CSV URL: https://stip.oecd.org/assets/downloads/STIP_Survey.csv
- Citation: EC-OECD (2026), STIP Compass, edition 10/2026 · https://stip.oecd.org
- Seed filter: `stip-chl-mne-seed.csv` (Chile + Montenegro initiatives only; regenerated from full CSV if present)

## World Bank WDI
- API pattern: https://api.worldbank.org/v2/country/CHL;MNE/indicator/{CODE}?format=json&date=2015:2025&per_page=60
- Licence: typically CC-BY 4.0 per https://datacatalog.worldbank.org/public-licenses
- Values + dates: see `wb/*.json`; the loader retains observation year and source URL.

## WIPO GII 2026
- Ranks: `rankings_2026.csv`, https://www.wipo.int/gii-ranking/data/rankings_2026.csv (accessed 2026-10-28)
- Do not mirror proprietary GII bulk behind login.

## IEA Policies database
- **Link-out only.** Do not copy or mirror IEA policy records into the repo.
- Chile example page referenced in teardown; use URL citations only.

## JRC Eye@RIS3 / S3
- **Montenegro place-based framing only** (Western Balkans / smart specialisation context).
- Do not treat as a primary indicator store for Chile.

## Local integration (Addendum J)

Access date for every displayed value: **2026-10-28**, inherited from the supplied
prd-build snapshot; no new fetch or independent current-state claim. CTCN counts
are calculated from all 407 rows of the supplied CSV, including multi-country rows.
Only thin metadata is retained; NDE/contact, budget and description fields are omitted.
Attribution: **CTCN/UNEP**. No licence claim is made. If refreshing later, use the
public export and respect crawl-delay 10, not the truncated projects API.

STIP: EC-OECD (2026), STIP Compass, edition 10/2026. Initiative counts are computed
from the supplied country subset (SurveyYear is retained separately from access year).
GII: WIPO GII 2026, https://www.wipo.int/gii-ranking/data/rankings_2026.csv;
only Chile and Montenegro rows are retained. Attribute WIPO; no bulk mirroring.
WDI: values are derived from the supplied raw WB JSON, retaining observation year,
exact numeric value and indicator/source URLs. Latest means latest non-null within
the supplied 2015–2025 window, not a claim about data published since that snapshot.
The rounded narrative evidence-pack.json is not used to replace raw values.

IEA contains URL links only, no cached policy records. S3/Eye@RIS3 is a Montenegro
place-based framing link only; no Chile S3 indicator or score is inferred. Public
country indicators do not measure city scores or certify any F1–F7 assessment.
The F1–F7 association is illustrative analyst framing, not a published TEC scoring rule.
