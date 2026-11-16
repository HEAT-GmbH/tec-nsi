## UNFCCC slot (updated 2026-10-28 ~02:00 CET)

Uses a **plain UNFCCC mark**, not the TEC lockup. Path is configurable in `partner-logos.json`. Until mkt-visualize sources the official file into `cobrand/logos/unfccc-mark.png`, the labelled placeholder `unfccc-mark-placeholder.svg` is shown.

# Partner logos — TEC NSI accelerator prototype

Prepared: 2026-10-28 Europe/Berlin (CET).  
**Use:** gated prototype only. **Wider sharing requires clearance** from UNFCCC (Bhava) and JRC (Karel) before any public or broad circulation. Dietram 28.10.2026 01:40 CET overrides the earlier “no logos” stitch rule for this strip.

UI must show logos in a partner strip (header/footer + About) with the note: **“Unofficial prototype for discussion”** next to them. Do not imply endorsement.

## Files in this folder

| File | Organisation | Source URL | Usage terms (summary) | Status |
| --- | --- | --- | --- | --- |
| `nde-germany.png` / `nde-germany-solid.png` | NDE Germany | From Dietram’s NDE brand kit (`/workspace/visualize/brands/nde/`; original tender-hub `PARTNERS/Logos/NDE.png`). Public site context: https://www.nde-germany.de/ | Internal NDE Germany presentation rules (white bg, Open Sans, flag colours). No separate public logo-licence page found; treat as NDE Germany property for official NDE Germany communications. | Ready |
| `ec-commission-logo-en-negative.svg` | European Commission (used on JRC site chrome) | https://joint-research-centre.ec.europa.eu/themes/contrib/oe_theme/dist/ec/images/logo/negative/logo-ec--en.svg (served by JRC public site) | EC visual identity: https://commission.europa.eu/resources/european-commission-visual-identity_en — third-party use requires prior permission (`comm-visual-identity@ec.europa.eu`). Prototype use is **pending JRC (Karel) clearance**. Label in UI as **EU JRC / European Commission**. | Ready (SVG) |
| `ec-commission-logo-mute.svg` | European Commission (mute) | https://joint-research-centre.ec.europa.eu/themes/contrib/oe_theme/dist/ec/images/logo/logo-ec--mute.svg | Same as above | Ready |
| `EN_EC_logo_Horizontal.zip` | European Commission official pack (EN horizontal) | https://commission.europa.eu/document/download/afe2925d-20e4-4431-b85b-faf1f6cc00bc_en?filename=EN_EC_logo_Horizontal.zip via https://commission.europa.eu/resources/european-commission-visual-identity_en | Same permission rule; keep zip as provenance | Ready |
| `unfccc-logo.svg` / `unfccc-logo.png` | UNFCCC / UN Climate Change | Intended: https://unfccc.int/themes/custom/unfccc/logo.svg (and `.png`) from https://unfccc.int/ | https://unfccc.int/this-site/terms-of-use — logo may be downloaded to view the site; **any other use requires prior written authorization** (webmaster@unfccc.int). FAQ: https://unfccc.int/about-us/press-and-media/frequently-asked-questions-faq. Partnership guidelines likewise require advance written authorization. **Pending UNFCCC (Bhava) clearance.** | **Pending file** — automated fetch blocked by Incapsula challenge (2026-10-28). Obtain via signed-in browser or secretariat; do not invent a substitute mark. |

## Cobrand note (Dietram 28.10.2026 01:42 CET)

Site blends UNFCCC, EU JRC and **NDE Germany as the base**. Theme tokens live in one CSS variables file so `/workspace/tec-nsi/design/cobrand/tokens.css` can replace stitch tokens when ready.

## README line to carry into the app README

Partner logos (UNFCCC, EU JRC / European Commission, NDE Germany) appear on this gated prototype for discussion only. Use is **unofficial** and **pending clearance** from UNFCCC (Bhava) and JRC (Karel) before any wider sharing. See `design/logos/credits.md`.

## I+ local integration update

The later cobrand bundle supplied the PDF-extracted white TEC wordmark. It is copied
as `unfccc-logo.png` and displayed on the dark strip; plain UNFCCC text remains the
load-failure fallback. The separate unverified candidate was not used. See
[COBRAND_SOURCES.md](COBRAND_SOURCES.md) for provenance. Clearance remains pending;
this update supersedes the initial “Pending file” status for the displayed TEC lockup.
