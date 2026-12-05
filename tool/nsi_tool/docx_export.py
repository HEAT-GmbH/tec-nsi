"""Zero-dependency OOXML (.docx) generator for editable CTCN Annex 3 and multi-window public application packs.

Produces clean, standards-compliant Word documents (OOXML WordprocessingML) using only Python stdlib
(zipfile + xml.sax.saxutils) so ministries, NDEs and NDAs can open and edit drafts directly in
Microsoft Word, LibreOffice Writer or Google Docs.
"""
import io
import zipfile
from xml.sax.saxutils import escape
from . import applications, ctcn
from .framework import SECTORS

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>"""

RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

DOC_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="21"/><w:color w:val="17313C"/></w:rPr></w:rPrDefault>
  </w:docDefaults>
  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/>
    <w:pPr><w:spacing w:before="0" w:after="120"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="34"/><w:color w:val="003E51"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:pPr><w:spacing w:before="220" w:after="80"/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="4" w:color="003E51"/></w:pBdr></w:pPr>
    <w:rPr><w:b/><w:sz w:val="26"/><w:color w:val="003E51"/></w:rPr>
  </w:style>
  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:pPr><w:spacing w:before="160" w:after="60"/></w:pPr>
    <w:rPr><w:b/><w:sz w:val="22"/><w:color w:val="003E51"/></w:rPr>
  </w:style>
</w:styles>"""


def _p(text, style=None, bold=False, color=None, shade=None, space_after=80):
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if shade:
        ppr.append(f'<w:shd w:val="clear" w:color="auto" w:fill="{shade}"/>')
        ppr.append('<w:pBdr><w:left w:val="single" w:sz="18" w:space="8" w:color="003E51"/></w:pBdr>')
    ppr.append(f'<w:spacing w:after="{space_after}"/>')
    rpr = []
    if bold:
        rpr.append("<w:b/>")
    if color:
        rpr.append(f'<w:color w:val="{color}"/>')
    rpr_xml = f"<w:rPr>{''.join(rpr)}</w:rPr>" if rpr else ""
    runs = []
    lines = str(text or "").split("\n")
    for idx, line in enumerate(lines):
        if idx:
            runs.append("<w:br/>")
        runs.append(f'<w:t xml:space="preserve">{escape(line)}</w:t>')
    return f"<w:p><w:pPr>{''.join(ppr)}</w:pPr><w:r>{rpr_xml}{''.join(runs)}</w:r></w:p>"


def _table(headers, rows):
    col_count = len(headers)
    col_w = int(9360 / max(1, col_count))
    grid = "".join(f'<w:gridCol w:w="{col_w}"/>' for _ in range(col_count))
    def _cell(val, header=False):
        shd = '<w:shd w:val="clear" w:color="auto" w:fill="003E51"/>' if header else ""
        rpr = '<w:rPr><w:b/><w:color w:val="FFFFFF"/><w:sz w:val="19"/></w:rPr>' if header else '<w:rPr><w:sz w:val="19"/></w:rPr>'
        lines = str(val or "").split("\n")
        runs = []
        for idx, line in enumerate(lines):
            if idx:
                runs.append("<w:br/>")
            runs.append(f'<w:t xml:space="preserve">{escape(line)}</w:t>')
        return (
            f'<w:tc><w:tcPr><w:tcW w:w="{col_w}" w:type="dxa"/>{shd}'
            '<w:tcMar><w:top w:w="80" w:type="dxa"/><w:bottom w:w="80" w:type="dxa"/>'
            '<w:left w:w="110" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tcMar></w:tcPr>'
            f'<w:p><w:pPr><w:spacing w:after="40"/></w:pPr><w:r>{rpr}{"".join(runs)}</w:r></w:p></w:tc>'
        )
    tr_head = "<w:tr>" + "".join(_cell(h, header=True) for h in headers) + "</w:tr>"
    tr_rows = "".join("<w:tr>" + "".join(_cell(c) for c in row) + "</w:tr>" for row in rows)
    return (
        '<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/>'
        '<w:tblBorders><w:top w:val="single" w:sz="4" w:color="B7C7CE"/><w:bottom w:val="single" w:sz="4" w:color="B7C7CE"/>'
        '<w:left w:val="single" w:sz="4" w:color="B7C7CE"/><w:right w:val="single" w:sz="4" w:color="B7C7CE"/>'
        '<w:insideH w:val="single" w:sz="4" w:color="D5E0E4"/><w:insideV w:val="single" w:sz="4" w:color="D5E0E4"/>'
        f"</w:tblBorders></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{tr_head}{tr_rows}</w:tbl>"
    )


def _pack(body_xml):
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body_xml}"
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080"/></w:sectPr>'
        "</w:body></w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", RELS_XML)
        zf.writestr("word/_rels/document.xml.rels", DOC_RELS_XML)
        zf.writestr("word/styles.xml", STYLES_XML)
        zf.writestr("word/document.xml", doc_xml)
    return buf.getvalue()


def ctcn_docx(d):
    """Build an editable Microsoft Word (.docx) draft of the CTCN Annex 3 Request Submission Form."""
    form = ctcn.generate(d)
    m = d["meta"]
    sector_name = SECTORS.get(m["sector"], (m["sector"], ""))[0]
    parts = [
        _p(f"CTCN Technical Assistance Request (Annex 3): {m['country']} ({sector_name})", style="Title"),
        _p(form["banner"], bold=True, color="003E51", shade="F3F6F7"),
        _p(f"Operating Manual for NDEs (2026): {form['manual_url']} (accessed {form['citation_date']}). {form['workshop_input']}", color="4A4F5A"),
        _p("Annex 3 Editable Fields (Pre-Filled from NSI Diagnostic)", style="Heading1"),
    ]
    rows = []
    audit_by_field = {a["field"]: a for a in form["audit"]}
    for key, label in form["labels"].items():
        origin = audit_by_field.get(key, {}).get("origin", "diagnostic")
        rows.append([label, form["fields"].get(key, ""), origin])
    parts.append(_table(["Annex 3 Field", "Editable Draft Value", "Provenance / Origin"], rows))
    parts.append(_p("NDE Submission Safeguard", style="Heading2"))
    parts.append(_p("Contact blocks remain illustrative placeholders and the NDE signature block is intentionally empty. Formal review, validation and official transmission to ctcn@un.org remain exclusively with the country's National Designated Entity (NDE)."))
    return _pack("".join(parts))


def application_docx(d, window_id):
    """Build an editable Microsoft Word (.docx) draft or concept skeleton for any supported public window."""
    dr = applications.generate(d, window_id)
    m = d["meta"]
    sector_name = SECTORS.get(m["sector"], (m["sector"], ""))[0]
    parts = [
        _p(f"{dr['name']}: {m['country']} ({sector_name})", style="Title"),
        _p(dr["disclaimer"], bold=True, color="003E51", shade="F3F6F7"),
        _p(f"Tier: {dr['tier_label']} | National Gatekeeper: {dr['gatekeeper']} | Official Template: {dr['official_url']} (accessed {dr['accessed']})", color="4A4F5A"),
    ]
    for sec in dr["sections"]:
        parts.append(_p(sec["title"], style="Heading1"))
        parts.append(_p(sec["body"]))
    parts.append(_p("Mandatory Human, Institutional and Fiduciary Gaps (Required Before Submission)", style="Heading1"))
    gap_rows = [[f"Gap {idx}", g, "Pending human / authority action"] for idx, g in enumerate(dr["human_gaps"], 1)]
    parts.append(_table(["#", "Required Action / Document", "Status"], gap_rows))
    return _pack("".join(parts))
