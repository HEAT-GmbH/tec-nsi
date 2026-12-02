/**
 * TEC NSI Accelerator - F1-F7 radar / spider chart (vanilla JS, no CDN).
 * Scale: 0-3 barriers (higher = worse). Comparison overlay (e.g. national vs city).
 * Labels: TEC SPM / JRC guide Table 1 (TEC 33, Sep 2026).
 *
 * Usage:
 * <div id="radar"></div>
 * <script src="js/radar.js"></script>
 * <script>
 * NsiRadar.mount('#radar', {
 * title: 'NSI functions (Example data)',
 * axes: NsiRadar.DEFAULT_AXES,
 * series: [
 * { id: 'national', label: 'National', values: [0,3,null,2,2,3,1], color: '#000000', dash: null, marker: 'circle' },
 * { id: 'city', label: 'City', values: [3,1,2,null,3,2,0], color: '#9B1C2E', dash: '6 4', marker: 'square' }
 * ],
 * example: true,
 * showTable: true
 * });
 * </script>
 *
 * Or custom element:
 * <nsi-radar data-config='{"series":[...]}'></nsi-radar>
 */
(function (global) {
 'use strict';

 var DEFAULT_AXES = [
 { id: 'F1', short: 'F1', label: 'Knowledge development and diffusion' },
 { id: 'F2', short: 'F2', label: 'Entrepreneurial experimentation' },
 { id: 'F3', short: 'F3', label: 'Market formation' },
 { id: 'F4', short: 'F4', label: 'Influence on the direction of search' },
 { id: 'F5', short: 'F5', label: 'Resource mobilization' },
 { id: 'F6', short: 'F6', label: 'Legitimation' },
 { id: 'F7', short: 'F7', label: 'Development of positive externalities' }
 ];

 var DEFAULT_COLORS = ['#000000', '#9B1C2E', '#004494', '#4A4A4A'];
 var DEFAULT_MARKERS = ['circle', 'square', 'triangle', 'diamond'];
 var DEFAULT_DASHES = [null, '6 4', '2 3', '8 3 2 3'];

 function clamp(v, lo, hi) {
 v = Number(v);
 if (isNaN(v)) return lo;
 return Math.max(lo, Math.min(hi, v));
 }

 function polar(cx, cy, r, angleRad) {
 return { x: cx + r * Math.cos(angleRad), y: cy + r * Math.sin(angleRad) };
 }

 function esc(s) {
 return String(s == null ? '' : s)
 .replace(/&/g, '&amp;')
 .replace(/</g, '&lt;')
 .replace(/>/g, '&gt;')
 .replace(/"/g, '&quot;');
 }

 function markerPath(type, x, y, s) {
 s = s || 5;
 if (type === 'square') {
 return '<rect x="' + (x - s) + '" y="' + (y - s) + '" width="' + (s * 2) + '" height="' + (s * 2) + '" />';
 }
 if (type === 'triangle') {
 return '<polygon points="' + x + ',' + (y - s) + ' ' + (x + s) + ',' + (y + s) + ' ' + (x - s) + ',' + (y + s) + '" />';
 }
 if (type === 'diamond') {
 return '<polygon points="' + x + ',' + (y - s) + ' ' + (x + s) + ',' + y + ' ' + x + ',' + (y + s) + ' ' + (x - s) + ',' + y + '" />';
 }
 return '<circle cx="' + x + '" cy="' + y + '" r="' + s + '" />';
 }

 function build(config) {
 config = config || {};
 var axes = config.axes || DEFAULT_AXES;
 var series = (config.series || []).map(function (s, i) {
 return {
 id: s.id || ('s' + i),
 label: s.label || ('Series ' + (i + 1)),
 values: (s.values || []).map(function (v) { return v == null || v === "" || !Number.isFinite(Number(v)) ? null : clamp(v, 0, 3); }),
 color: s.color || DEFAULT_COLORS[i % DEFAULT_COLORS.length],
 dash: s.dash !== undefined ? s.dash : DEFAULT_DASHES[i % DEFAULT_DASHES.length],
 marker: s.marker || DEFAULT_MARKERS[i % DEFAULT_MARKERS.length],
 fillOpacity: s.fillOpacity != null ? s.fillOpacity : 0.12
 };
 });
 var n = axes.length;
 var size = config.size || 640;
 var chartSize = config.chartSize || (size - 40);
 var pad = config.pad || 86;
 var topBand = config.topBand != null ? config.topBand : 64;
 var bottomBand = config.bottomBand != null ? config.bottomBand : 64;
 var max = 3;
 var levels = 3;
 var height = topBand + chartSize + bottomBand;
 var cx = size / 2;
 var cy = topBand + chartSize / 2;
 var R = (chartSize / 2) - pad;
 var title = config.title || 'NSI functions F1-F7';
 var desc = config.desc || 'Radar chart of Technological Innovation System functions on a 0-3 barrier scale: 0 = no barrier … 3 = severe; higher = worse. Null values are unassessed gaps.';
 var example = config.example !== false;
 var showTable = config.showTable !== false;
 var uid = 'nsi-radar-' + Math.random().toString(36).slice(2, 9);

 var angle0 = -Math.PI / 2;
 var step = (Math.PI * 2) / n;

 function axAngle(i) { return angle0 + i * step; }

 var grid = '';
 for (var lv = 1; lv <= levels; lv++) {
 var r = (R * lv) / levels;
 var pts = [];
 for (var i = 0; i < n; i++) {
 var p = polar(cx, cy, r, axAngle(i));
 pts.push(p.x.toFixed(2) + ',' + p.y.toFixed(2));
 }
 grid += '<polygon points="' + pts.join(' ') + '" fill="none" stroke="#BABABA" stroke-width="1" />';
 }
 /* Ring labels off-axis (halfway F1->F2) with white halo so markers never cover them */
 var ticks = '';
 var tickAng = angle0 + step / 2;
 for (var ti = 0; ti < 4; ti++) {
 var tlv = [0, 1, 2, 3][ti];
 var tr = (R * Math.max(0, tlv - 0.35)) / levels;
 var tp = polar(cx, cy, tr, tickAng);
 ticks += '<text x="' + tp.x.toFixed(1) + '" y="' + (tp.y + 4).toFixed(1) + '" text-anchor="middle" font-size="11" font-weight="600" fill="#4A4A4A" stroke="#FFFFFF" stroke-width="5" paint-order="stroke fill" stroke-linejoin="round">' + tlv + '</text>';
 }

 /* Mobile: always short F1-F7 on the plot; full names live in the table below. */
 var isMobile = false;
 if (typeof matchMedia !== 'undefined') {
 try { isMobile = matchMedia('(max-width: 640px)').matches; } catch (e) { isMobile = false; }
 }
 var useShortLabels = config.shortLabels != null ? !!config.shortLabels : true;
 if (isMobile) useShortLabels = true;

 var spokes = '';
 var labels = '';
 for (var i = 0; i < n; i++) {
 var a = axAngle(i);
 var tip = polar(cx, cy, R, a);
 var lab = polar(cx, cy, R + 28, a);
 spokes += '<line x1="' + cx + '" y1="' + cy + '" x2="' + tip.x.toFixed(2) + '" y2="' + tip.y.toFixed(2) + '" stroke="#BABABA" stroke-width="1" />';
 var anchor = 'middle';
 if (Math.cos(a) > 0.35) anchor = 'start';
 else if (Math.cos(a) < -0.35) anchor = 'end';
 var dy = Math.sin(a) > 0.55 ? 12 : (Math.sin(a) < -0.55 ? -4 : 4);
 var axisText = useShortLabels ? axes[i].short : axes[i].short;
 labels += '<text x="' + lab.x.toFixed(2) + '" y="' + (lab.y + dy).toFixed(2) + '" text-anchor="' + anchor + '" fill="#1A1A1A" font-size="16" font-weight="700" stroke="#FFFFFF" stroke-width="3" paint-order="stroke fill" stroke-linejoin="round">' + esc(axisText) + '</text>';
 labels += '<title>' + esc(axes[i].id + ': ' + axes[i].label) + '</title>';
 }

 var polys = '';
 series.forEach(function (s) {
 var points = axes.map(function (_, i) {
   return s.values[i] == null ? null : polar(cx, cy, (R * s.values[i]) / max, axAngle(i));
 });
 var dashAttr = s.dash ? ' stroke-dasharray="' + s.dash + '"' : '';
 if (points.every(function(p) { return p !== null; })) {
   polys += '<polygon data-series="' + esc(s.id) + '" points="' + points.map(function(p) { return p.x.toFixed(2)+','+p.y.toFixed(2); }).join(' ') + '" fill="' + s.color + '" fill-opacity="' + s.fillOpacity + '" stroke="' + s.color + '" stroke-width="2.5"' + dashAttr + ' />';
 } else {
   points.forEach(function(p, i) {
     var next = points[(i+1)%n];
     if (p && next) polys += '<line data-series-segment="' + esc(s.id) + '" x1="'+p.x+'" y1="'+p.y+'" x2="'+next.x+'" y2="'+next.y+'" stroke="'+s.color+'" stroke-width="2.5"'+dashAttr+' />';
   });
 }
 points.forEach(function(p, i) {
   if (p) polys += '<g data-axis="'+esc(axes[i].id)+'" data-value="'+s.values[i]+'" fill="'+s.color+'" stroke="var(--surface)" stroke-width="1">'+markerPath(s.marker,p.x,p.y,5)+'</g>';
 });
 });

 /* Legend: wrap to extra rows; text >= 14px; never clip long case labels. */
 var legendFont = 14;
 var legendCharW = 8.2; /* approx for Open Sans 14px bold/regular */
 var legendIcon = 30;
 var legendGap = 18;
 var legendPadX = 24;
 var legendRowH = 22;
 var legendItems = series.map(function (s) {
   return { s: s, w: legendIcon + Math.ceil(String(s.label).length * legendCharW) + legendGap };
 });
 var legendRows = [];
 var row = [];
 var rowW = legendPadX;
 legendItems.forEach(function (it) {
   if (row.length && rowW + it.w > size - 8) {
     legendRows.push(row);
     row = [];
     rowW = legendPadX;
   }
   row.push(it);
   rowW += it.w;
 });
 if (row.length) legendRows.push(row);
 var legendBlockH = Math.max(1, legendRows.length) * legendRowH + 16;
 if (bottomBand < legendBlockH + 8) {
   bottomBand = legendBlockH + 8;
   height = topBand + chartSize + bottomBand;
   /* cy unchanged: chart stays put; extra space is below */
 }
 var legendY0 = topBand + chartSize + 18;
 var legend = '<g font-size="' + legendFont + '" fill="#1A1A1A">';
 legendRows.forEach(function (items, ri) {
   var lx = legendPadX;
   var legendY = legendY0 + ri * legendRowH;
   items.forEach(function (it) {
     var s = it.s;
     var dashAttr = s.dash ? ' stroke-dasharray="' + s.dash + '"' : '';
     legend += '<line x1="' + lx + '" y1="' + legendY + '" x2="' + (lx + 22) + '" y2="' + legendY + '" stroke="' + s.color + '" stroke-width="2.5"' + dashAttr + ' />';
     legend += '<g fill="' + s.color + '" stroke="#fff" stroke-width="1" transform="translate(' + (lx + 11) + ',' + legendY + ')">' + markerPath(s.marker, 0, 0, 4) + '</g>';
     legend += '<text x="' + (lx + 30) + '" y="' + (legendY + 5) + '">' + esc(s.label) + '</text>';
     lx += it.w;
   });
 });
 legend += '</g>';

 var banner = example
 ? '<text x="16" y="22" fill="#8A6D00" font-size="12" font-weight="700">EXAMPLE DATA</text><text x="16" y="44" fill="#1A1A1A" font-size="16" font-weight="700">' + esc(title) + '</text>'
 : '';

 var svg =
 '<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="' + uid + '-title ' + uid + '-desc" viewBox="0 0 ' + size + ' ' + height + '" width="100%" style="max-width:' + size + 'px;font-family:Open Sans,Arial,system-ui,sans-serif">' +
 '<title id="' + uid + '-title">' + esc(title) + '</title>' +
 '<desc id="' + uid + '-desc">' + esc(desc) + '</desc>' +
 '<rect width="100%" height="100%" fill="#FFFFFF" />' +
 banner +
 '<g aria-hidden="true">' + grid + spokes + polys + ticks + labels + legend + '</g>' +
 '</svg>';

 var table = '';
 if (showTable) {
 table += '<table class="nsi-radar-table" style="width:100%;border-collapse:collapse;margin-top:12px;font-size:16px;font-family:Open Sans,Arial,system-ui,sans-serif">';
 table += '<caption style="text-align:left;font-weight:700;margin-bottom:6px;color:#1A1A1A">' + esc(title) + ': data table</caption>';
 table += '<thead><tr><th scope="col" style="text-align:left;border-bottom:1px solid #BABABA;padding:6px 8px">Function</th>';
 series.forEach(function (s) {
 table += '<th scope="col" style="text-align:right;border-bottom:1px solid #BABABA;padding:6px 8px">' + esc(s.label) + '</th>';
 });
 table += '</tr></thead><tbody>';
 axes.forEach(function (ax, i) {
 table += '<tr><th scope="row" style="text-align:left;padding:6px 8px;border-bottom:1px solid #F5F5F5">' + esc(ax.id + ' ' + ax.label) + '</th>';
 series.forEach(function (s) {
 var v = s.values[i] != null ? s.values[i] : 'Not assessed';
 table += '<td style="text-align:right;padding:6px 8px;border-bottom:1px solid #F5F5F5">' + esc(v) + '</td>';
 });
 table += '</tr>';
 });
 table += '</tbody></table>';
 table += '<p style="font-size:15px;color:#4A4A4A;margin:6px 0 0">Scale: 0 = no barrier … 3 = severe (higher = worse). Null/unassessed values are gaps. Source labels: TEC SPM / JRC guide Table 1 (TEC 33, Sep 2026).</p>';
 }

 var wrap =
 '<figure class="nsi-vis nsi-radar" style="margin:0;max-width:' + size + 'px">' +
 svg +
 (example ? '<p class="nsi-example-banner" style="margin:8px 0 0">Example data</p>' : '') +
 table +
 '</figure>';

 return { html: wrap, svg: svg, table: table };
 }

 function mount(target, config) {
 var el = typeof target === 'string' ? document.querySelector(target) : target;
 if (!el) throw new Error('NsiRadar.mount: target not found');
 var out = build(config);
 el.innerHTML = out.html;
 return out;
 }

 function defineElement() {
 if (typeof customElements === 'undefined' || customElements.get('nsi-radar')) return;
 customElements.define('nsi-radar', class extends HTMLElement {
 connectedCallback() {
 var raw = this.getAttribute('data-config');
 var cfg = {};
 if (raw) {
 try { cfg = JSON.parse(raw); } catch (e) { cfg = {}; }
 }
 this.innerHTML = build(cfg).html;
 }
 });
 }

 var api = {
 DEFAULT_AXES: DEFAULT_AXES,
 build: build,
 mount: mount,
 defineElement: defineElement
 };

 if (typeof module !== 'undefined' && module.exports) {
 module.exports = api;
 }
 global.NsiRadar = api;
 if (typeof document !== 'undefined') {
 if (document.readyState === 'loading') {
 document.addEventListener('DOMContentLoaded', defineElement);
 } else {
 defineElement();
 }
 }
})(typeof window !== 'undefined' ? window : globalThis);
