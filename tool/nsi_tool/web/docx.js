"use strict";
// Pure-JS zero-dependency OOXML (.docx) generator so Word drafts download live in any browser (localhost + Worker).
const CRC32_TBL = (() => {
  const t = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
    t[i] = c >>> 0;
  }
  return t;
})();
function crc32(bytes) {
  let c = 0xFFFFFFFF;
  for (let i = 0; i < bytes.length; i++) c = CRC32_TBL[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}
function zipStore(files) {
  const enc = new TextEncoder(), locals = [], centrals = [];
  let offset = 0;
  for (const [name, text] of files) {
    const nb = enc.encode(name), db = enc.encode(text), crc = crc32(db);
    const lh = new Uint8Array(30 + nb.length), lv = new DataView(lh.buffer);
    lv.setUint32(0, 0x04034b50, true); lv.setUint16(4, 20, true); lv.setUint32(14, crc, true);
    lv.setUint32(18, db.length, true); lv.setUint32(22, db.length, true); lv.setUint16(26, nb.length, true);
    lh.set(nb, 30);
    locals.push(lh, db);
    const ch = new Uint8Array(46 + nb.length), cv = new DataView(ch.buffer);
    cv.setUint32(0, 0x02014b50, true); cv.setUint16(4, 20, true); cv.setUint16(6, 20, true);
    cv.setUint32(16, crc, true); cv.setUint32(20, db.length, true); cv.setUint32(24, db.length, true);
    cv.setUint16(28, nb.length, true); cv.setUint32(42, offset, true);
    ch.set(nb, 46);
    centrals.push(ch);
    offset += lh.length + db.length;
  }
  const cSize = centrals.reduce((s, a) => s + a.length, 0);
  const eocd = new Uint8Array(22), ev = new DataView(eocd.buffer);
  ev.setUint32(0, 0x06054b50, true); ev.setUint16(8, files.length, true); ev.setUint16(10, files.length, true);
  ev.setUint32(12, cSize, true); ev.setUint32(16, offset, true);
  return new Blob([...locals, ...centrals, eocd], { type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document" });
}
function xmlEsc(s) {
  return String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
function docxPara(text, opts = {}) {
  const ppr = [opts.style ? `<w:pStyle w:val="${opts.style}"/>` : "", opts.shade ? `<w:shd w:val="clear" w:color="auto" w:fill="${opts.shade}"/><w:pBdr><w:left w:val="single" w:sz="18" w:space="8" w:color="003E51"/></w:pBdr>` : "", `<w:spacing w:after="${opts.after ?? 80}"/>`].join("");
  const rpr = (opts.bold || opts.color) ? `<w:rPr>${opts.bold ? "<w:b/>" : ""}${opts.color ? `<w:color w:val="${opts.color}"/>` : ""}</w:rPr>` : "";
  const runs = String(text ?? "").split("\n").map((ln, i) => (i ? "<w:br/>" : "") + `<w:t xml:space="preserve">${xmlEsc(ln)}</w:t>`).join("");
  return `<w:p><w:pPr>${ppr}</w:pPr><w:r>${rpr}${runs}</w:r></w:p>`;
}
function docxTable(headers, rows) {
  const cw = Math.floor(9360 / Math.max(1, headers.length));
  const cell = (v, hdr) => {
    const runs = String(v ?? "").split("\n").map((ln, i) => (i ? "<w:br/>" : "") + `<w:t xml:space="preserve">${xmlEsc(ln)}</w:t>`).join("");
    return `<w:tc><w:tcPr><w:tcW w:w="${cw}" w:type="dxa"/>${hdr ? '<w:shd w:val="clear" w:color="auto" w:fill="003E51"/>' : ""}<w:tcMar><w:top w:w="70" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tcMar></w:tcPr><w:p><w:pPr><w:spacing w:after="40"/></w:pPr><w:r>${hdr ? '<w:rPr><w:b/><w:color w:val="FFFFFF"/><w:sz w:val="19"/></w:rPr>' : '<w:rPr><w:sz w:val="19"/></w:rPr>'}${runs}</w:r></w:p></w:tc>`;
  };
  return `<w:tbl><w:tblPr><w:tblW w:w="9360" w:type="dxa"/><w:tblBorders><w:top w:val="single" w:sz="4" w:color="B7C7CE"/><w:bottom w:val="single" w:sz="4" w:color="B7C7CE"/><w:left w:val="single" w:sz="4" w:color="B7C7CE"/><w:right w:val="single" w:sz="4" w:color="B7C7CE"/><w:insideH w:val="single" w:sz="4" w:color="D5E0E4"/><w:insideV w:val="single" w:sz="4" w:color="D5E0E4"/></w:tblBorders></w:tblPr><w:tblGrid>${headers.map(() => `<w:gridCol w:w="${cw}"/>`).join("")}</w:tblGrid><w:tr>${headers.map((x) => cell(x, true)).join("")}</w:tr>${rows.map((r) => `<w:tr>${r.map((x) => cell(x, false)).join("")}</w:tr>`).join("")}</w:tbl>`;
}
function downloadDocx(filename, title, banner, metaLine, bodyXml) {
  const contentTypes = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>';
  const rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>';
  const docRels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>';
  const styles = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="21"/><w:color w:val="17313C"/></w:rPr></w:rPrDefault></w:docDefaults><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:pPr><w:spacing w:after="120"/></w:pPr><w:rPr><w:b/><w:sz w:val="34"/><w:color w:val="003E51"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:pPr><w:spacing w:before="200" w:after="80"/><w:pBdr><w:bottom w:val="single" w:sz="6" w:space="4" w:color="003E51"/></w:pBdr></w:pPr><w:rPr><w:b/><w:sz w:val="26"/><w:color w:val="003E51"/></w:rPr></w:style></w:styles>';
  const doc = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' +
    docxPara(title, { style: "Title" }) + docxPara(banner, { bold: true, color: "003E51", shade: "F3F6F7" }) + docxPara(metaLine, { color: "4A4F5A" }) + bodyXml +
    '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080"/></w:sectPr></w:body></w:document>';
  const blob = zipStore([["[Content_Types].xml", contentTypes], ["_rels/.rels", rels], ["word/_rels/document.xml.rels", docRels], ["word/styles.xml", styles], ["word/document.xml", doc]]);
  const url = URL.createObjectURL(blob), a = document.createElement("a");
  a.href = url; a.download = filename;
  a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  if (typeof toast === "function") toast(`Downloaded ${filename}`);
}
