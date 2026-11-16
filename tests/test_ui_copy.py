"""Practitioner copy stays neutral and uses simple punctuation."""
import json
import re
import tempfile
import unittest
from pathlib import Path
from nsi_fixtures import ROOT, load
from nsi_tool import ctcn, render, server, public_evidence, copy_text

ROOT = Path(ROOT)
MODULES = ['ctcn', 'render', 'context', 'decisions', 'public_evidence', 'references', 'framework']
EXAMPLES = ['montenegro_sump.json', 'montenegro_podgorica_sump.json', 'chile_antofagasta_industry.json']
VENDORS = r'\b(?:Claude|OpenAI|Anthropic|ChatGPT|Gemini)\b'


class UICopyTest(unittest.TestCase):
    def assert_copy(self, text):
        self.assertNotRegex(text, '[\u2013\u2014]')
        self.assertNotRegex(text, re.compile(VENDORS, re.I))

    def test_main_sources_and_examples(self):
        paths = [ROOT/'tool/nsi_tool'/f'{name}.py' for name in MODULES]
        paths += [ROOT/'tool/nsi_tool/web'/name for name in ('app.js', 'radar.js', 'index.html')]
        paths += [ROOT/'examples'/name for name in EXAMPLES]
        for path in paths:
            with self.subTest(path=path.name):
                self.assert_copy(path.read_text())
                if path.suffix == '.json':
                    self.assert_copy(json.dumps(json.loads(path.read_text()), ensure_ascii=False))

    def test_generated_exports_and_public_context(self):
        for filename in EXAMPLES + ['chile_energy_storage.json', 'gambia_energy_storage_v2.json']:
            d = load(filename)
            outputs = [ctcn.markdown(d), json.dumps(ctcn.generate(d), ensure_ascii=False),
                       render.report_md(d), render.report_html(d), render.svg_map(d),
                       json.dumps(public_evidence.pack(d), ensure_ascii=False)]
            for stage in ('I', 'II'):
                outputs += [render.catalyst_md(d, stage), json.dumps(render.catalyst(d, stage), ensure_ascii=False)]
            for i, output in enumerate(outputs):
                with self.subTest(fixture=filename, output=i): self.assert_copy(output)

    def test_saved_case_is_normalized_without_rewriting(self):
        d = load('chile_antofagasta_industry.json')
        d['functions']['F1']['notes'] = 'Example data \u2014 F1\u2013F7; 0\u20133'
        with tempfile.TemporaryDirectory() as tmp:
            store = server.Store(tmp)
            path = Path(store.path('saved-case'))
            path.write_text(json.dumps(d, ensure_ascii=False))
            before = path.read_bytes()
            loaded = store.get('saved-case')
            self.assertEqual(loaded['functions']['F1']['notes'], 'Example data: F1-F7; 0-3')
            self.assertEqual(path.read_bytes(), before)
            self.assert_copy(render.report_md(loaded))
        self.assertEqual(copy_text.clean('Human or ' + 'Claude review'), 'Reviewer check (human)')

    def test_selector_has_full_width_row(self):
        css = (ROOT/'tool/nsi_tool/web/app.css').read_text()
        self.assertRegex(css, r'\.project-toolbar > label\s*\{[^}]*flex:\s*1 1 100%;[^}]*min-width:\s*0;')
        self.assertRegex(css, r'\.project-toolbar > label > #project\s*\{[^}]*width:\s*100%;[^}]*min-width:\s*0;')
        html = (ROOT/'tool/nsi_tool/web/index.html').read_text()
        for name in ('project', 'badges', 'save'): self.assertIn(f'id="{name}"', html)

    def test_finance_names_need_citation(self):
        """GCF / GEF / Adaptation Fund need an inline official URL and access date, or must be absent."""
        names = re.compile(r'\b(?:GCF|GEF|Adaptation Fund)\b')
        url = re.compile(r'https?://\S+')
        accessed = re.compile(r'access(?:ed)?\s+[0-9]{4}-[0-9]{2}-[0-9]{2}', re.I)
        paths = [ROOT / 'tool/nsi_tool' / f'{name}.py' for name in MODULES]
        paths += [ROOT / 'tool/nsi_tool/web' / name for name in ('app.js', 'radar.js', 'index.html')]
        paths += [ROOT / 'examples' / name for name in EXAMPLES]
        for path in paths:
            text = path.read_text()
            for i, line in enumerate(text.splitlines(), 1):
                if not names.search(line):
                    continue
                window = '\n'.join(text.splitlines()[max(0, i - 2): i + 2])
                ok = bool(url.search(window) and accessed.search(window))
                with self.subTest(path=path.name, line=i, snippet=line.strip()[:120]):
                    self.assertTrue(ok, f'Uncited finance name in {path.name}:{i}: {line.strip()[:160]}')
        from nsi_tool import references
        for banned in ('gcf', 'gef', 'adaptation_fund'):
            self.assertNotIn(banned, references.ui_routes())
            self.assertNotIn(banned, references.ROUTES)
        self.assertEqual(references.ROUTES['global_gateway'][0], 'EU Global Gateway (example)')
        d = load('chile_antofagasta_industry.json')
        d['follow_on_pathways'] = ['global_gateway', 'gcf', 'gef', 'adaptation_fund']
        titles = ' '.join(r['title'] for r in references.follow_on(d)['routes'])
        self.assertNotRegex(titles, names)
        self.assertIn('EU Global Gateway (example)', titles)
        blob = (ctcn.markdown(d) + json.dumps(ctcn.generate(d), ensure_ascii=False)
                + references.follow_md(d) + render.catalyst_md(d, 'I') + references.FOLLOW_BANNER
                + (ROOT / 'tool/nsi_tool/web/app.js').read_text())
        for m in names.finditer(blob):
            window = blob[max(0, m.start() - 220): m.end() + 220]
            self.assertTrue(url.search(window) and accessed.search(window),
                            f'Uncited in generated/UI text near {m.group()!r}: {window[:200]!r}')

    def test_podgorica_scores_differ_from_national(self):
        """City sub-case must not mirror national F1-F7 means (national-to-city story)."""
        import json
        nat = json.loads((ROOT / 'examples/montenegro_sump.json').read_text())
        city = json.loads((ROOT / 'examples/montenegro_podgorica_sump.json').read_text())
        self.assertEqual(city.get('parent_project_id'), 'montenegro-urban_mobility_sump')
        self.assertEqual(city.get('geo_level'), 'city')
        differed = 0
        for fid in ('F1', 'F2', 'F3', 'F4', 'F5', 'F6', 'F7'):
            nb = nat['functions'][fid]['barriers']
            cb = city['functions'][fid]['barriers']
            nm = sum(nb) / len(nb)
            cm = sum(cb) / len(cb)
            if nm != cm:
                differed += 1
                self.assertIn('Differs from national', city['functions'][fid]['notes'], fid)
            # sourced or assumption marked
            note = city['functions'][fid]['notes']
            self.assertTrue('https://' in note or '[Assumption]' in note, fid)
        self.assertGreaterEqual(differed, 5)
        # Example data label
        self.assertTrue(city['meta'].get('example_data') or city['meta'].get('illustrative'))

    def test_radar_axis_codes_readable_and_compare_ui(self):
        radar = (ROOT / 'tool/nsi_tool/web/radar.js').read_text()
        self.assertRegex(radar, r'font-size="(?:1[6-9]|[2-9]\d)"')
        app = (ROOT / 'tool/nsi_tool/web/app.js').read_text()
        self.assertIn('function compareRadarSection', app)
        self.assertIn('#000000', app)
        self.assertIn('#9B1C2E', app)
        self.assertIn('#004494', app)
        self.assertIn('data-compare', app)
        self.assertIn('national vs Podgorica', app)
        self.assertRegex(radar, r'legendFont = 14|font-size="(?:1[4-9]|[2-9]\\d)"')
        self.assertIn('legendRows', radar)
