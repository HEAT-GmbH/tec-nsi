import csv, io, unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from nsi_fixtures import load, base
from nsi_tool import render, stress
from nsi_tool.framework import FUNCTIONS


class RenderTest(unittest.TestCase):
    def setUp(self):
        self.d = load("chile_energy_storage.json")
        self.d["stress_results"] = stress.run(self.d)

    def test_svg_parses(self):
        for d in (self.d, base()):  # rich fixture and an empty project
            root = ET.fromstring(render.svg_map(d))
            self.assertTrue(root.tag.endswith("svg"))
        self.assertIn("ILLUSTRATIVE", render.svg_map(self.d))

    def test_report_contains_every_function_and_portfolio_id(self):
        md = render.report_md(self.d)
        for f, (name, _) in FUNCTIONS.items():
            self.assertIn(f"{f} {name}", md)
        for i in self.d["portfolio"]:
            self.assertIn(f"| {i['id']} |", md)
        self.assertIn("Illustrative example", md)

    def test_report_html(self):
        h = render.report_html(self.d)
        HTMLParser().feed(h)
        self.assertIn("<svg", h)
        self.assertIn("<table>", h)
        self.assertIn("<ul>\n<li>", h)
        self.assertIn("Battery cost halves by 2030", h)
        for i in self.d["portfolio"]:
            self.assertIn(f"<td>{i['id']}</td>", h)

    def test_ctcn_draft_extends_plan(self):
        t = render.ctcn_md(self.d)
        self.assertIn("Catalyst Action Plan", t)
        self.assertIn("CTCN technical-assistance request", t)
        self.assertIn("PW1", t)
        self.assertIn("E1 (NDC:", t)
        self.assertIn("P1 (Storage remuneration", t)

    def test_consolidated_report_requires_two_final_maps(self):
        d1, d2 = load("chile_energy_storage.json"), load("gambia_energy_storage_v2.json")
        with self.assertRaises(ValueError):
            render.consolidated_md([d1, d2])
        d1["meta"]["status"] = d2["meta"]["status"] = "final"
        md = render.consolidated_md([d1, d2])
        self.assertIn("Chile", md)
        self.assertIn("The Gambia", md)

    def test_csv(self):
        rows = list(csv.DictReader(io.StringIO(render.portfolio_csv(self.d))))
        self.assertEqual([r["id"] for r in rows], [i["id"] for i in self.d["portfolio"]])
        self.assertEqual(len(list(csv.reader(io.StringIO(render.functions_csv(self.d))))), 8)

    def test_toolkit(self):
        h = render.toolkit_html()
        HTMLParser().feed(h)
        for s in ("Workshop 1", "Workshop 2", "Canvas A", "Canvas C", "Facilitation prompts"):
            self.assertIn(s, h)


if __name__ == "__main__":
    unittest.main()
