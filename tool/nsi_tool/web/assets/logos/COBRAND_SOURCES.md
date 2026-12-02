# Logo sources (cobrand)

Prepared: 2026-10-28 Europe/Berlin (CET). Gated prototype only. Do not publish.

| File | Organisation | Source URL | What was taken | Usage terms |
| --- | --- | --- | --- | --- |
| `unfccc-logo.svg` / `unfccc-logo-on-light.svg` / `unfccc-un-climate-change.png` / `unfccc-un-climate-change-on-dark.png` | United Nations Climate Change (plain, no TEC line) | **Default strip mark.** Official site logo SVG at https://unfccc.int/themes/custom/unfccc/logo.svg (live fetch blocked by Incapsula 2026-10-28). Bytes retrieved via Wayback Machine capture https://web.archive.org/web/20260316115938/https://unfccc.int/themes/custom/unfccc/logo.svg (same path as the live logo). `unfccc-logo.svg` keeps the original white fill for dark backgrounds; `unfccc-logo-on-light.svg` and the PNG renders remap fill to `#1A1A1A` for white strip backgrounds (geometry unchanged). | Plain UN Climate Change / UNFCCC lockup (emblem + wordmark, no TEC) | Same UNFCCC logo rule: prior written authorization required for use beyond viewing/printing the site (https://unfccc.int/this-site/terms-of-use ; FAQ https://unfccc.int/about-us/press-and-media/frequently-asked-questions-faq). Prototype use unofficial and pending Bhava clearance. |
| `unfccc-tec-wordmark.png` / `unfccc-tec-wordmark-on-light.png` / `unfccc-tec-wordmark-white.png` | United Nations Climate Change / TEC | **Alternative** TEC lockup. Embedded images extracted with `pdfimages` from the official TT:CLEAR PDF https://unfccc.int/ttclear/misc_/StaticFiles/gnwoerk_static/tn_meetings/fe31d92402b24c24b8e20773a0fcaeb5/2c18bf7ce0184164adad4af0eff5636b.pdf (local copy `/workspace/tec-nsi/jrc-guide/unfccc-jrc-methodological-guide.pdf`, page 1 image). Light variant recolour of white mark to `#1A1A1A` for light backgrounds. | UN Climate Change TEC lockup (emblem + wordmark + TEC) | Same UNFCCC logo rule as above. |
| `ec-commission-logo-en.svg` | European Commission (JRC uses this chrome) | https://joint-research-centre.ec.europa.eu/themes/contrib/oe_theme/dist/ec/images/logo/positive/logo-ec--en.svg | Positive EN horizontal Commission logo SVG | https://commission.europa.eu/resources-partners/european-commission-visual-identity_en : third-party use only if permission is requested and granted; no confusion with the Commission; not incompatible with EC aims; not used to imply unintended endorsement. Request: comm-visual-identity@ec.europa.eu. Prototype use pending JRC (Karel) clearance. Label as EU JRC / European Commission. |
| `ec-commission-logo-en-negative.svg` | European Commission | https://joint-research-centre.ec.europa.eu/themes/contrib/oe_theme/dist/ec/images/logo/negative/logo-ec--en.svg | Negative EN logo for dark surfaces | Same as above |
| `ec-commission-logo-mute.svg` | European Commission | https://joint-research-centre.ec.europa.eu/themes/contrib/oe_theme/dist/ec/images/logo/logo-ec--mute.svg | Mute (emblem-only) variant | Same as above |
| `nde-germany.png` / `nde-germany-solid.png` | NDE Germany | `/workspace/visualize/brands/nde/` (original tender-hub `PARTNERS/Logos/NDE.png`). Public site context https://www.nde-germany.de/ | NDE Germany wordmark PNG | Internal NDE presentation rules (white bg, Open Sans, flag colours). No separate public logo-licence page found. NDE Germany property for official NDE communications. |

## Official download attempts that failed

| Intended asset | URL tried | Result (2026-10-28 Europe/Berlin) |
| --- | --- | --- |
| UNFCCC site logo SVG/PNG | https://unfccc.int/themes/custom/unfccc/logo.svg and `.png` | Incapsula challenge HTML (212 bytes); curl and automated fetch blocked. Playwright MCP browser lock prevented an interactive retry this session. |
| UNFCCC NSI landing HTML | https://unfccc.int/ttclear/tec/NSI.html | Same Incapsula block via curl; SPM download button not scrapeable this session. SPM PDF URL is still known from prior TIIT notes (see DESIGN.md references). |
| EC EN horizontal zip | https://commission.europa.eu/resources-partners/european-commission-visual-identity_en (Download EN zip) | Positive SVG taken from the JRC site theme path above instead (same Commission mark). |

## Do not invent substitutes

No placeholder UN emblem, no redrawn stars, no HEAT mark. If a partner file is missing clearance, keep the slot and the "Unofficial prototype for discussion" note; do not publish.

## UNFCCC slot update (2026-10-28 ~02:05 CET)

Default strip mark is now the **plain** UNFCCC / UN Climate Change logo (`unfccc-logo-on-light.svg` / `unfccc-un-climate-change.png`), sourced from the official site path via Wayback (live Incapsula still blocks). TEC wordmark files remain as **alternatives**.
