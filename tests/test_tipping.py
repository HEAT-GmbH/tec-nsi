"""Technologies and tipping points: catalogue, derived conditions, validation and the workbench routes."""
import copy
import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from nsi_tool import model, server, tipping

PID = "chile-water_resilience"


class TippingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.srv = server.make_server(0, cls.tmp)
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.doc = json.loads(cls.get(f"/api/projects/{PID}"))

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        shutil.rmtree(cls.tmp)

    @classmethod
    def get(cls, path, method="GET", body=None):
        data = None if body is None else json.dumps(body).encode()
        with urllib.request.urlopen(urllib.request.Request(cls.base + path, data, {"Content-Type": "application/json"}, method=method)) as r:
            return r.read().decode()

    def test_catalogue_series_are_sourced_shares(self):
        cat = json.loads(self.get("/api/technologies"))
        a = cat["adoption"]
        self.assertTrue(a["source"] and a["url"].startswith("https://") and a["accessed"])
        for t in cat["technologies"]:
            self.assertEqual(t["data"] == "series", t["id"] in a["series"], t["id"])
        for countries in a["series"].values():
            for points in countries.values():
                years = [y for y, _ in points]
                self.assertEqual(years, sorted(set(years)))
                self.assertTrue(all(0 <= v <= 100 for _, v in points))

    def test_stage_limits(self):
        self.assertEqual([tipping.stage(x) for x in (None, 0, 1, 5, 16, 50, 100)],
                         [None, "not_started", "early", "take_off", "growth", "mainstream", "mainstream"])

    def test_condition_is_derived_until_a_workshop_scores_it(self):
        d = copy.deepcopy(self.doc)
        f6 = d["functions"]["F6"]["barriers"]
        r = tipping.readiness(d, "water_reuse")["acceptance"]
        self.assertTrue(r["derived"])
        self.assertAlmostEqual(r["score"], 3 - sum(f6) / len(f6), delta=0.051)
        d["tipping"] = {"technologies": ["water_reuse"], "conditions": {"water_reuse": {"acceptance": 0}}}
        r = tipping.readiness(d, "water_reuse")["acceptance"]
        self.assertEqual((r["score"], r["derived"]), (0, False))

    def test_validation_rejects_bad_input(self):
        for bad in ([], {"technologies": ["warp_drive"]}, {"technologies": [[]]}, {"conditions": []}, {"conditions": {"solar_pv": {"price": 4}}},
                    {"conditions": {"solar_pv": {"price": True}}}, {"conditions": {"solar_pv": {"luck": 1}}}, {"conditions": {"warp_drive": {}}}):
            self.assertTrue(model.validate({**copy.deepcopy(self.doc), "tipping": bad}), bad)

    def test_saved_through_the_api(self):
        d = json.loads(self.get(f"/api/projects/{PID}"))
        d["tipping"] = {"technologies": ["water_reuse"], "conditions": {"water_reuse": {"price": 1}}}
        self.get(f"/api/projects/{PID}", "PUT", d)
        self.assertEqual(json.loads(self.get(f"/api/projects/{PID}"))["tipping"], d["tipping"])
        d = json.loads(self.get(f"/api/projects/{PID}"))
        d["tipping"] = {"technologies": ["warp_drive"]}
        with self.assertRaises(urllib.error.HTTPError) as e:
            self.get(f"/api/projects/{PID}", "PUT", d)
        self.assertIn(e.exception.code, (400, 422))
        e.exception.close()

    def test_bank_inputs_are_checked(self):
        good = {"preset": "taxi", "values": tipping.VEHICLES["taxi"]["values"]}
        doc = lambda money: {**copy.deepcopy(self.doc), "tipping": {"finance": money}}
        self.assertEqual(model.validate(doc({"electric_cars": good})), [])
        for bad in ({"electric_cars": {**good, "preset": "bus"}}, {"solar_pv": good}, {"electric_cars": {"preset": "taxi", "values": {"ev": 1}}},
                    {"electric_cars": {**good, "values": {**good["values"], "ev": "1"}}}, {"electric_cars": None}, []):
            self.assertTrue(model.validate(doc(bad)), bad)

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_tipping_check_rules(self):
        script = """
const TC = require(process.argv[1]), V = JSON.parse(process.argv[2]), taxi = V.taxi.values, bus = V.bus.values;
const ok = [{ name: "A", score: 3 }, { name: "B", score: 2 }], pts = [[2023, 10], [2024, 15], [2025, 25]], run = (o) => TC.check({ conditions: ok, points: pts, values: taxi, ...o });
const state = (o, id) => run(o).tests.find((t) => t.id === id).state, g = TC.grantNeeded(bus);
console.log(JSON.stringify({ bank: TC.bank({ ...taxi, rate: 0, residual: 0 }), g, granted: TC.passes(TC.bank({ ...bus, grant: g })), hopeless: TC.grantNeeded({ ...taxi, tariff: 5 }), free: TC.bank({ ...taxi, ev: taxi.ice, charger: 0 }).payback,
  passed: run({}).verdict, blocked: run({ conditions: [{ name: "A", score: 0 }] }).verdict, nodata: run({ points: [] }).verdict, nocost: run({ values: null }).verdict,
  gap: state({ points: [[2018, 1], [2024, 3], [2025, 4]] }, "growth"), fell: state({ points: [[2024, 3], [2025, 2]] }, "growth"), tiny: state({ points: [[2023, .1], [2024, .2], [2025, .5]] }, "growth"),
  half: TC.outlook({ bands: [{ to: 100, slow: .15, mid: .3, fast: .5 }] }, [[2025, 10]]) }));"""
        r = json.loads(subprocess.run(["node", "-e", script, os.path.join(server.WEB, "tipping-check.js"), json.dumps(tipping.VEHICLES)], capture_output=True, text=True, check=True).stdout)
        # 30,000 + 1,500 - 22,000 = 9,500 extra; 50,000 km saves 5,250 - 1,275 + 1,000 = 4,975 a year for 7 years
        self.assertAlmostEqual(r["bank"]["extra"], 9500)
        self.assertAlmostEqual(r["bank"]["save"], 4975)
        self.assertAlmostEqual(r["bank"]["npv"], 7 * 4975 - 9500)
        self.assertAlmostEqual(r["bank"]["payback"], 9500 / 4975)
        self.assertGreater(r["g"], 0)
        self.assertTrue(r["granted"])
        self.assertIsNone(r["hopeless"])
        self.assertEqual(r["free"], 0)
        self.assertEqual((r["passed"], r["blocked"], r["nodata"], r["nocost"]), ("Tipping point probably passed", "Not at the tipping point yet", "Cannot be judged yet", "Cannot be judged yet"))
        self.assertEqual((r["gap"], r["fell"], r["tiny"]), ("open", "fail", "part"))
        self.assertLess(r["half"]["from"], r["half"]["to"])

    def test_start_page_is_the_workbench_and_the_editor_stays(self):
        self.assertIn("/workbench.js", self.get("/"))
        self.assertIn("/app.js", self.get("/editor"))

    def test_workbench_is_local_and_never_builds_html_from_text(self):
        page = self.get("/workbench")
        self.assertIn('src="/workbench.js"', page)
        self.assertNotIn("https://", page)
        for f in ("/workbench.js", "/workbench-core.js", "/tipping-check.js", "/docx.js"):
            self.assertNotIn("innerHTML", self.get(f))
        self.assertNotIn("http", self.get("/workbench.css").replace("https://", "http"))


if __name__ == "__main__":
    unittest.main()
