import json, os, shutil, tempfile, threading, unittest
import urllib.request, urllib.error
import xml.etree.ElementTree as ET
from unittest import mock
from nsi_fixtures import item
from nsi_tool import server, ai


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("NSI_AI_URL", None)  # the whole flow must work with AI off
        self.tmp = tempfile.mkdtemp()
        self.srv = server.make_server(0, self.tmp)
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        shutil.rmtree(self.tmp)
        self.env.stop()

    def call(self, method, path, body=None, raw=False):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data, {"Content-Type": "application/json"}, method=method)
        try:
            with urllib.request.urlopen(req) as r:
                text = r.read().decode()
                return r.status, (text if raw else json.loads(text))
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read().decode())

    def test_seeded_fixtures_and_static(self):
        st, projects = self.call("GET", "/api/projects")
        self.assertEqual(st, 200)
        self.assertEqual({p["id"] for p in projects}, {"the-gambia-energy_storage", "chile-energy_storage"})
        self.assertIn("<script", self.call("GET", "/", raw=True)[1])
        self.assertIn("function", self.call("GET", "/app.js", raw=True)[1])
        self.assertIn("Canvas A", self.call("GET", "/toolkit", raw=True)[1])
        st, fw = self.call("GET", "/api/framework")
        self.assertFalse(fw["ai_enabled"])
        self.assertEqual(self.call("GET", "/api/projects/..%2Fsecret")[0], 404)

    def test_full_workflow_with_ai_off(self):
        st, r = self.call("POST", "/api/projects", {"country": "Uruguay", "sector": "energy_storage"})
        self.assertEqual(st, 201)
        pid = r["id"]
        self.assertEqual(self.call("POST", "/api/projects", {"country": "Uruguay", "sector": "energy_storage"})[0], 409)
        st, d = self.call("GET", f"/api/projects/{pid}")
        # Stage 0/1: scores, group scores; invalid PUT is rejected and leaves the file untouched
        d["functions"]["F1"]["priority"] = d["functions"]["F3"]["priority"] = d["functions"]["F5"]["priority"] = "High"
        st, err = self.call("PUT", f"/api/projects/{pid}", d)
        self.assertEqual(st, 400)
        self.assertTrue(any("at most 2 High" in e for e in err["errors"]))
        d["functions"]["F5"]["priority"] = "Low"
        d["functions"]["F1"]["group_scores"] = {"government": {"priority": "High", "barriers": [0, 0, 0]},
                                                "civil_society": {"priority": "Low", "barriers": [3, 3, 3]}}
        d["portfolio"] = [item("P1", functions=["F1"]), item("P2", cell="Instruments", functions=["F3"])]
        d["stress_results"] = [{"check": "forged"}]  # server-managed field: must be ignored
        st, d = self.call("PUT", f"/api/projects/{pid}", d)
        self.assertEqual(st, 200)
        self.assertEqual(d["stress_results"], [])
        self.assertEqual(self.call("GET", f"/api/projects/{pid}")[1]["portfolio"][1]["id"], "P2")
        st, div = self.call("GET", f"/api/projects/{pid}/divergence")
        self.assertEqual(div[0]["spread"], 3)
        # WS1 snapshot
        self.assertEqual(self.call("POST", f"/api/projects/{pid}/snapshot/ws2")[0], 409)
        st, d = self.call("POST", f"/api/projects/{pid}/snapshot/ws1", {"note": "WS1 done"})
        self.assertEqual(d["meta"]["status"], "ws1")
        self.assertEqual(self.call("GET", f"/api/projects/{pid}/diff")[0], 409)
        # Stage 2: stress test; AI is off
        st, res = self.call("POST", f"/api/projects/{pid}/stress")
        self.assertTrue(any(r["check"] == "single_instrument" for r in res))
        self.assertEqual(self.call("POST", f"/api/projects/{pid}/ai")[0], 404)
        # Stage 3: refine, pathway, learning log; the frozen ws1 cannot be overwritten by PUT
        d["portfolio"].append(item("P3", cell="Projects", functions=["F3"], level="regime"))
        d["pathways"] = [{"id": "PW1", "name": "Pilot then scale", "phases": [{"name": "Pilot", "items": ["P1"]}, {"name": "Scale", "items": ["P2", "P3"]}]}]
        d["workshops"] = {"ws1": None, "log": [{"at": "WS2", "what": "Added P3", "why": "single-instrument trap"}]}
        st, d = self.call("PUT", f"/api/projects/{pid}", d)
        self.assertEqual(st, 200)
        self.assertIsNotNone(d["workshops"]["ws1"])
        self.assertEqual(len(d["workshops"]["log"]), 1)
        self.assertEqual(self.call("POST", f"/api/projects/{pid}/finalize", {"by": "NDE"})[0], 409)
        self.call("POST", f"/api/projects/{pid}/snapshot/ws2")
        st, df = self.call("GET", f"/api/projects/{pid}/diff")
        self.assertEqual(df["portfolio"]["added"], ["P3"])
        self.assertEqual(df["pathways"]["added"], ["PW1"])
        # Stage 4: validation and exports
        self.assertEqual(self.call("POST", f"/api/projects/{pid}/finalize", {})[0], 400)
        st, d = self.call("POST", f"/api/projects/{pid}/finalize", {"by": "NDE Uruguay"})
        self.assertEqual(d["meta"]["status"], "final")
        ET.fromstring(self.call("GET", f"/api/projects/{pid}/export/map.svg", raw=True)[1])
        for kind, needle in [("report.md", "P3"), ("report.html", "P3"), ("ctcn.md", "CTCN"), ("csv", "P3"),
                             ("functions.csv", "F7"), ("json", '"final"')]:
            st, text = self.call("GET", f"/api/projects/{pid}/export/{kind}", raw=True)
            self.assertEqual(st, 200, kind)
            self.assertIn(needle, text, kind)
        # Null meta/workshops on PUT does not crash with 500
        self.assertEqual(self.call("PUT", f"/api/projects/{pid}", {"meta": None, "workshops": None})[0], 200)
        # Consolidated cross-country report requires >= 2 final maps
        self.assertEqual(self.call("GET", "/api/consolidated")[0], 409)
        self.call("POST", "/api/projects/chile-energy_storage/snapshot/ws1")
        self.call("POST", "/api/projects/chile-energy_storage/snapshot/ws2")
        self.call("POST", "/api/projects/chile-energy_storage/finalize", {"by": "NDE Chile"})
        st, cons = self.call("GET", "/api/consolidated", raw=True)
        self.assertEqual(st, 200)
        self.assertIn("Uruguay", cons)
        self.assertIn("Chile", cons)

    def test_import_legacy(self):
        with open(os.path.join(server.REPO, "examples", "gambia_energy_storage.json")) as f:
            legacy = json.load(f)
        legacy["country"] = "Gambia Copy"
        st, r = self.call("POST", "/api/projects", legacy)
        self.assertEqual(st, 201)
        self.assertEqual(r["project"]["functions"]["F1"]["barriers"], [3, 2, 2])

    def test_ai_stub_through_api(self):
        os.environ["NSI_AI_URL"] = "stub"
        with mock.patch.object(ai, "get_provider", return_value=ai.Stub("F3 lacks items. [Source: functions.F3]")):
            st, draft = self.call("POST", "/api/projects/chile-energy_storage/ai")
            self.assertEqual(draft["status"], "pending")
            st, d = self.call("POST", f"/api/projects/chile-energy_storage/ai/{draft['id']}/accept", {"by": "NDE"})
            self.assertEqual(d["status"], "accepted")
            self.assertEqual(self.call("POST", f"/api/projects/chile-energy_storage/ai/{draft['id']}/reject")[0], 409)
        self.assertTrue(self.call("GET", "/api/framework")[1]["ai_enabled"])


if __name__ == "__main__":
    unittest.main()
