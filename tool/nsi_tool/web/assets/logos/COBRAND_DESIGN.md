# TEC NSI co-brand (unofficial prototype for discussion)

Prepared: 2026-10-28 Europe/Berlin (CET).
Audience: Dietram / Bhava / Karel. Gated. Do not publish.

This document blends three identities with **NDE Germany as the base**, European Commission / JRC as the partner structure colour, and UNFCCC / TEC as the content owner mark. Every colour and rule below is taken from a cited official source. Where a source could not be reached, that is stated; **no hex value or rule was invented**.

Stitch tokens under `/workspace/tec-nsi/design/stitch/` are **final and never edited**. Co-brand tokens live here and are mirrored into `/workspace/tec-nsi/design/visualize/` so tool and deck previews match this blend.

---

## 1. Source log (every URL)

### 1.1 UNFCCC / UN Climate Change

| URL | What was taken | Status |
| --- | --- | --- |
| https://unfccc.int/this-site/terms-of-use | Logo use: download for viewing/printing the site only; any other use, copying or reproduction requires prior written authorization from the UNFCCC secretariat (Communications and Engagement Division, webmaster@unfccc.int). | Fetched |
| https://unfccc.int/about-us/press-and-media/frequently-asked-questions-faq | FAQ: use of the UNFCCC logo requires written authorization from the UNFCCC secretariat. | Fetched |
| https://unfccc.int/ttclear/tec/NSI.html | TEC NSI landing page (must be cited in every footer). | URL known; HTML fetch blocked by Incapsula this session |
| https://unfccc.int/ttclear/misc_/StaticFiles/gnwoerk_static/TEC_NSI/e916e1987f7a4cc48cc2cf67bbeae2f3/68f819ae06bb4ab5a4b708fc6ed555a9.pdf | TEC SPM PDF (NSI). | URL known from prior TIIT notes; live curl blocked by Incapsula this session |
| https://unfccc.int/ttclear/misc_/StaticFiles/gnwoerk_static/tn_meetings/fe31d92402b24c24b8e20773a0fcaeb5/2c18bf7ce0184164adad4af0eff5636b.pdf | JRC/TEC methodological guide PDF (official TT:CLEAR static file). Local: `/workspace/tec-nsi/jrc-guide/unfccc-jrc-methodological-guide.pdf`. Logo wordmark extracted from page 1. | Fetched previously; PDF on disk |
| https://unfccc.int/themes/custom/unfccc/logo.svg (and `.png`) | Intended official site logo download. | **Blocked** by Incapsula (challenge HTML) on 2026-10-28 |

**UNFCCC brand palette:** No published UNFCCC / UN Climate Change brand hex palette was found on unfccc.int this session. Therefore co-brand colours do **not** invent a UNFCCC blue. The UNFCCC contribution is the TEC wordmark (logo) and the content references, not a palette.

### 1.2 European Commission / JRC

| URL | What was taken |
| --- | --- |
| https://commission.europa.eu/resources-partners/european-commission-visual-identity_en | Commission visual identity page: logo packs, third-party use needs prior permission (comm-visual-identity@ec.europa.eu); no confusion with the Commission; not incompatible with EC aims; not used to imply unintended endorsement. |
| https://ec.europa.eu/component-library/v3.13.0/ec/guidelines/colours/ | ECL colours: Blue 100 `#004494`, Blue 5 `#F2F5F9`, Blue 130 `#002F67`, Yellow 100 `#FFD617`, Grey 100 `#404040`, Green 100 `#467A39`, Orange 100 `#F29527`, Red 100 `#DA2131`. |
| https://style-guide.europa.eu/en/guidelines/interinstitutional-style-guide (and EU emblem rules PDF) | EU emblem Reflex Blue `#003399`, Yellow `#FFCC00`; Arial recommended for the word "EUROPEAN UNION"; clear space and size rules for the emblem. Local: `/tmp/brand-fetch/eu_emblem_rules.pdf`. |
| https://joint-research-centre.ec.europa.eu/themes/contrib/oe_theme/dist/ec/images/logo/positive/logo-ec--en.svg | Positive EN Commission logo SVG used by JRC chrome (downloaded). |
| https://joint-research-centre.ec.europa.eu/themes/contrib/oe_theme/dist/ec/images/logo/negative/logo-ec--en.svg | Negative EN logo. |
| https://joint-research-centre.ec.europa.eu/themes/contrib/oe_theme/dist/ec/images/logo/logo-ec--mute.svg | Mute emblem. |

**JRC-specific logo:** No separate public "JRC logo SVG download" page was found beyond the Commission mark used on joint-research-centre.ec.europa.eu. The strip therefore uses the **European Commission EN logo** and labels the partner as **EU JRC**.

### 1.3 NDE Germany

| Source | What was taken |
| --- | --- |
| `/workspace/visualize/brand/nde/DESIGN.md` | Base brand: white background, Open Sans, black `#000000`, red `#DD0000`, gold `#FFCC00`, greys `#1A1A1A` / `#4A4A4A` / `#BABABA` / `#F5F5F5`. Flag bar. Institutional calm. |
| `/workspace/visualize/brands/nde/nde-germany.png` (and solid) | Logo files for the partner strip. |
| https://www.nde-germany.de/ | Public site context for NDE Germany. No separate public logo-licence PDF found. |

### 1.4 What was deliberately dropped

| Token | Why |
| --- | --- |
| Stitch navy `#0B3A45` | Not from UNFCCC, EC, or NDE official sources. Replaced by EC Blue `#004494` for partner structure. |
| Stitch teal `#1F6F7A` | Same. Dropped. Aliases `--nsi-navy` / `--nsi-teal` in tokens.css remap to `--nsi-partner` so older visualize markup still resolves. |
| HEAT colours / HEAT logo | Out of scope for this NSI co-brand. |

---

## 2. Shared palette (NDE base + EC partner)

| Role | Token | Hex | Source |
| --- | --- | --- | --- |
| Background | `--nsi-bg` | `#FFFFFF` | NDE |
| Alt surface | `--nsi-bg-alt` | `#F5F5F5` | NDE |
| Body text | `--nsi-text` | `#1A1A1A` | NDE |
| Secondary text | `--nsi-text-secondary` | `#4A4A4A` | NDE |
| Structure / bars | `--nsi-structure` | `#000000` | NDE |
| Primary CTA / flag red | `--nsi-primary` | `#DD0000` | NDE |
| Accent gold | `--nsi-accent` | `#FFCC00` | NDE (= EU emblem yellow) |
| Partner structure | `--nsi-partner` | `#004494` | EC ECL Blue 100 |
| Partner soft | `--nsi-partner-soft` | `#F2F5F9` | EC ECL Blue 5 |
| Border | `--nsi-border` | `#BABABA` | NDE |
| Risk / Series B | `--nsi-series-b` | `#9B1C2E` | Existing visualize Series B (AA on white); fits NDE red family |
| OK / green | `--nsi-ok` | `#467A39` | EC ECL Green 100 |

### WCAG AA contrast (text pairs, listed)

| Foreground | Background | Ratio | AA (>=4.5:1) |
| --- | --- | --- | --- |
| `#1A1A1A` | `#FFFFFF` | 17.40:1 | Pass |
| `#1A1A1A` | `#F5F5F5` | 15.96:1 | Pass |
| `#4A4A4A` | `#FFFFFF` | 8.86:1 | Pass |
| `#DD0000` | `#FFFFFF` | 5.15:1 | Pass |
| `#000000` | `#FFFFFF` | 21.00:1 | Pass |
| `#FFFFFF` | `#DD0000` | 5.15:1 | Pass |
| `#FFFFFF` | `#004494` | 9.31:1 | Pass |
| `#004494` | `#FFFFFF` | 9.31:1 | Pass |
| `#004494` | `#F2F5F9` | 8.52:1 | Pass |
| `#404040` | `#FFFFFF` | 10.37:1 | Pass |
| `#9B1C2E` | `#FFFFFF` | 8.08:1 | Pass |
| `#467A39` | `#FFFFFF` | 5.12:1 | Pass |
| `#8A6D00` | `#FFF6CC` | 4.52:1 | Pass (EXAMPLE / warn ink) |
| `#FFCC00` on `#FFFFFF` | (gold alone) | ~1.3:1 | **Fail for body text** - gold is decoration / bars / icon fill only; pair gold with `#1A1A1A` or `#000000` when text sits on gold (11.51:1 / 13.89:1) |

---


### EXAMPLE / warn banner colours (not brand-book)

| Hex | Role | Provenance |
| --- | --- | --- |
| `#8A6D00` | EXAMPLE / warn ink | Retained from prior visualize package (WCAG AA on `#FFF6CC`). Not a published UNFCCC, EC, or NDE brand colour. |
| `#FFF6CC` | EXAMPLE / warn background | Same. |
| `#E6D089` | EXAMPLE / warn border | Same. |

These are used only for the EXAMPLE DATA chip so illustrative content is not mistaken for findings.

## 3. Type pairing

| Role | Face | Weight | Why |
| --- | --- | --- | --- |
| UI / body / charts | **Open Sans** (self-hosted under `./fonts/`) | 400 / 600 / 700 | NDE Germany `DESIGN.md` |
| Fallback / EC-aligned | **Arial**, then Segoe UI, system-ui | system | EU emblem rules recommend Arial for "EUROPEAN UNION"; no CDN |
| Display | Open Sans 700 | 28 / 36 px | Same family; no second display face |

**Do not use** EC Square Sans Pro without completing the Commission acceptance form. **No Google Fonts or other CDN.**

---

## 4. Partner logo strip

### Order (left to right)

1. **UNFCCC / UN Climate Change TEC** wordmark  
2. **European Commission** (labelled EU JRC)  
3. **NDE Germany**

**Reasoning:** Content owner first (TEC under UNFCCC), then the methodology partner (JRC / Commission), then the national delivery host (NDE Germany). This matches how the guide and NSI page are framed: TEC product, JRC method support, NDE Germany prototype host. Placing NDE first would over-claim national ownership of a TEC instrument.

### Clear space and minimum sizes

| Rule | Value |
| --- | --- |
| Clear space around each logo | At least the height of the logo's capital letter (approx. 0.5x logo height) on all sides; never less than 12 px |
| Gap between logos | >= 24 px |
| Minimum rendered height (screen) | UNFCCC TEC wordmark 28 px; EC logo 28 px; NDE Germany 28 px |
| Minimum height (print @ 300 dpi) | 10 mm each |
| Background | White (`#FFFFFF`) only for the positive logos |
| Vertical alignment | Optical centre; do not stretch or recolour partner marks |
| Strip height | 48 to 64 px including clear space |

### Mandatory note

Adjacent to or directly under the strip, always show:

> **Unofficial prototype for discussion**

Styled with `.nsi-unofficial` (bordered, muted, not a CTA). This note is required because:

- UNFCCC logo use beyond viewing the site needs prior written authorization (ToU + FAQ).
- Commission logo third-party use needs prior permission.
- The prototype must not imply TEC, UNFCCC, JRC, or Commission endorsement.

### Files

See `logos/SOURCES.md` for path, source URL, and usage terms for every file.

---

## 5. Chart colours (colour-blind safer)

Ordered for deuteranopia / protanopia readability (hue + lightness separation; not red-green alone):

| Series | Hex | Role |
| --- | --- | --- |
| A | `#000000` | Baseline / country A |
| B | `#9B1C2E` | Comparator / risk (deep red, AA on white) |
| C | `#004494` | Partner / activity (EC blue) |
| D | `#4A4A4A` | Neutral / muted series |
| E | `#8A6D00` | Gap / warning (gold ink) |

Radar fills use Series C at low opacity for the filled polygon; stroke uses Series A or C. Never rely on red vs green alone to encode meaning; always pair with labels (F1 to F7 codes).

---

## 6. Footer and reference style

Every NSI visual or deck page footer must include, in 12 px Open Sans, secondary text colour:

1. **Unofficial prototype for discussion.**  
2. Source: TEC NSI, https://unfccc.int/ttclear/tec/NSI.html  
3. Method: JRC / TEC guide, https://unfccc.int/ttclear/misc_/StaticFiles/gnwoerk_static/tn_meetings/fe31d92402b24c24b8e20773a0fcaeb5/2c18bf7ce0184164adad4af0eff5636b.pdf  
4. Host: NDE Germany (prototype).  
5. When data is illustrative: **EXAMPLE DATA** (`.nsi-example-banner`).

Do not use em or en dashes in footer or UI copy. Prefer colon, comma, or hyphen-minus.

---

## 7. Logo usage rules (exact, with URLs)

### UNFCCC logo

From https://unfccc.int/this-site/terms-of-use :

> The UNFCCC logo may be downloaded to view the website and print out information. However, any other use, copying or reproduction in any way requires the prior written authorization of the UNFCCC secretariat. Requests for permission should be sent to the Communications and Engagement Division, webmaster@unfccc.int.

From https://unfccc.int/about-us/press-and-media/frequently-asked-questions-faq :

> Use of the UNFCCC logo requires written authorization from the UNFCCC secretariat.

**Implication for Dietram:** Prototype display with the "Unofficial prototype for discussion" note is still a use beyond viewing the UNFCCC site. Seek Bhava / secretariat clearance before any external share. Live logo.svg download from unfccc.int was blocked by Incapsula this session; the TEC wordmark used here was extracted from the official TT:CLEAR guide PDF (see SOURCES.md).

### European Commission logo

From https://commission.europa.eu/resources-partners/european-commission-visual-identity_en :

Third parties may use the Commission logo only if permission is requested and granted; the logo must not create confusion with the Commission; use must not be incompatible with the aims of the Commission; the logo must not be used to imply unintended endorsement. Contact: comm-visual-identity@ec.europa.eu.

**EU emblem** (if ever used separately from the Commission logo): rules in the Interinstitutional Style Guide / EU emblem PDF require correct colours (`#003399` / `#FFCC00`), clear space, and prohibit distortion. Emblem use by non-EU institutions has its own permission path. This co-brand uses the **Commission logo SVG**, not a redrawn EU flag emblem.

**Implication for Dietram:** Seek Karel / JRC and Commission visual identity clearance before external share.

### NDE Germany logo

Internal NDE presentation rules (white background, Open Sans, flag colours). No separate public logo-licence page found. Treat as NDE Germany property for official NDE communications.

---

## 8. Mapping to the tool and deck

| Context | Guidance |
| --- | --- |
| Tool chrome | NDE white + Open Sans + primary red for CTAs; partner blue for links, tabs, radar activity |
| Flag bar | Optional 4 px black / red / gold under headers (NDE) |
| Radar F1 to F7 | Short codes on the plot (especially mobile); full factor names in the table below (`radar.js`) |
| Finance routes | Default UI shows **EU Global Gateway (example)** only; other funds only with inline official URL + access date |
| Catalyst Plan I / II | Keep those labels |
| Series B | `#9B1C2E` retained |
| Stitch folder | Never edit `/workspace/tec-nsi/design/stitch/` |

---

## 9. Open questions for Dietram

1. **Clearance:** Confirm Bhava (UNFCCC logo) and Karel / comm-visual-identity@ec.europa.eu (Commission logo) before any share beyond the gated group.  
2. **UNFCCC site logo:** Prefer the TEC wordmark from the guide PDF, or retry an authenticated download of `logo.svg` from unfccc.int once Incapsula is cleared?  
3. **JRC mark:** Is the Commission EN logo acceptable as the JRC partner mark, or must a JRC-specific lockup be supplied by Karel?  
4. **Gold `#FFCC00` vs EC Yellow `#FFD617`:** Co-brand keeps NDE / EU emblem gold for the flag bar; EC Yellow is reserved for rare chart accents. Confirm.  
5. **Publish path:** Still none until clearances and a formal decision to leave "unofficial prototype" status.

---

## 10. Files in this folder

| Path | Role |
| --- | --- |
| `DESIGN.md` | This document |
| `tokens.css` | CSS custom properties + helper classes |
| `preview.png` | Palette, type, logo strip, footer, small radar and flow (EXAMPLE DATA) |
| `fonts/` | Self-hosted Open Sans |
| `logos/` | Partner marks + `SOURCES.md` |
