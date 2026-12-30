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

    def call(self, method, path, body=None, raw=False, headers=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data, {"Content-Type": "application/json", **(headers or {})}, method=method)
        try:
            with urllib.request.urlopen(req) as r:
                text = r.read().decode()
                return r.status, (text if raw else json.loads(text))
        except urllib.error.HTTPError as e:
            with e:
                text = e.read().decode()
                if raw:
                    return e.code, text
                try:
                    return e.code, json.loads(text)
                except json.JSONDecodeError:
                    return e.code, {"errors": [text]}

    def test_seeded_fixtures_and_static(self):
        st, projects = self.call("GET", "/api/projects")
        self.assertEqual(st, 200)
        self.assertEqual({p["id"] for p in projects}, {"montenegro-urban_mobility_sump", "montenegro-urban_mobility_sump-city-podgorica", "chile-water_resilience", "chile-industry-regional-antofagasta"})
        self.assertIn("<script", self.call("GET", "/editor", raw=True)[1])
        self.assertIn("function", self.call("GET", "/app.js", raw=True)[1])
        self.assertIn("Canvas A", self.call("GET", "/toolkit", raw=True)[1])
        st, fw = self.call("GET", "/api/framework")
        self.assertFalse(fw["ai_enabled"])
        self.assertEqual(self.call("GET", "/api/projects/..%2Fsecret")[0], 404)

    def test_local_design_assets(self):
        status, html = self.call("GET", "/editor", raw=True)
        self.assertEqual(status, 200)
        self.assertIn('href="/tokens.css"', html)
        self.assertNotIn("cdn.tailwindcss.com", html)
        self.assertNotIn("fonts.googleapis.com", html)
        for path in ("/tokens.css", "/app.css"):
            status, css = self.call("GET", path, raw=True)
            self.assertEqual(status, 200)
            self.assertNotIn("@import", css)
        css = self.call("GET", "/tokens.css", raw=True)[1]
        self.assertIn("--nsi-partner: #004494", css)
        self.assertIn("--navy: var(--nsi-partner)", css)
        self.assertNotIn("--navy: #0B3A45", css)

        logos = self.call("GET", "/assets/logos/partner-logos.json", raw=True)[1]
        self.assertIn("variant", logos)
        self.assertIn("src_by_variant", logos)
        self.assertIn("placeholder", logos)
        self.assertIn("tec", logos)
        self.assertIn("unfccc-mark-placeholder.svg", logos)
        code, body = self.call("GET", "/assets/logos/unfccc-mark-placeholder.svg", raw=True)
        self.assertEqual(code, 200)
        self.assertIn("UNFCCC", body)
        self.assertIn("Official mark pending", body)
        # Active slot must not be the TEC lockup filename
        self.assertEqual(self.call("GET", "/assets/logos/unfccc-logo.png", raw=True)[0], 404)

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
        self.assertEqual(self.call("POST", f"/api/projects/{pid}/internal_review", {"by": "NDE"})[0], 409)
        self.call("POST", f"/api/projects/{pid}/snapshot/ws2")
        st, df = self.call("GET", f"/api/projects/{pid}/diff")
        self.assertEqual(df["portfolio"]["added"], ["P3"])
        self.assertEqual(df["pathways"]["added"], ["PW1"])
        # Stage 4: validation and exports
        self.assertEqual(self.call("POST", f"/api/projects/{pid}/internal_review", {})[0], 400)
        st, d = self.call("POST", f"/api/projects/{pid}/internal_review", {"by": "NDE Uruguay"})
        self.assertEqual(d["meta"]["status"], "reviewed")
        ET.fromstring(self.call("GET", f"/api/projects/{pid}/export/map.svg", raw=True)[1])
        for kind, needle in [("report.md", "P3"), ("report.html", "P3"), ("ctcn.md", "CTCN"), ("csv", "P3"),
                             ("functions.csv", "F7"), ("json", '"reviewed"')]:
            st, text = self.call("GET", f"/api/projects/{pid}/export/{kind}", raw=True)
            self.assertEqual(st, 200, kind)
            self.assertIn(needle, text, kind)
        # Null meta/workshops on PUT does not crash with 500
        self.assertEqual(self.call("PUT", f"/api/projects/{pid}", {"meta": None, "workshops": None})[0], 200)

    def test_import_legacy(self):
        with open(os.path.join(server.REPO, "examples", "gambia_energy_storage.json")) as f:
            legacy = json.load(f)
        legacy["country"] = "Gambia Copy"
        st, r = self.call("POST", "/api/projects", legacy)
        self.assertEqual(st, 201)
        self.assertEqual(r["project"]["functions"]["F1"]["barriers"], [3, 2, 2])

    def test_ai_stub_through_api(self):
        os.environ["NSI_AI_URL"] = "stub"
        with mock.patch.object(ai, "get_provider", return_value=ai.Stub("Market formation lacks items. [Source: functions.F3.barriers]")):
            st, draft = self.call("POST", "/api/projects/chile-industry-regional-antofagasta/ai")
            self.assertEqual(draft["status"], "pending")
            st, d = self.call("POST", f"/api/projects/chile-industry-regional-antofagasta/ai/{draft['id']}/accept", {"by": "NDE"})
            self.assertEqual(d["status"], "accepted")
            self.assertEqual(self.call("POST", f"/api/projects/chile-industry-regional-antofagasta/ai/{draft['id']}/reject")[0], 409)
        self.assertTrue(self.call("GET", "/api/framework")[1]["ai_enabled"])

    def test_local_origin_host_and_json_guards(self):
        path = '/api/projects/chile-industry-regional-antofagasta'
        for method in ('PUT', 'POST'):
            self.assertEqual(self.call(method, path, {}, headers={'Origin': 'https://foreign.example'})[0], 403)
            self.assertEqual(self.call(method, path, {}, headers={'Origin': self.base + '.evil.example'})[0], 403)
            self.assertEqual(self.call(method, path, {}, headers={'Host': 'foreign.example'})[0], 403)
            self.assertEqual(self.call(method, path, {}, headers={'Content-Type': 'text/plain'})[0], 415)
        self.assertEqual(self.call('PUT', path, {})[0], 200)  # curl: missing Origin
        for origin in (self.base, self.base.replace('127.0.0.1', 'localhost')):
            self.assertEqual(self.call('PUT', path, {}, headers={'Origin': origin})[0], 200)
        self.assertEqual(self.call('GET', path, headers={'Host': 'foreign.example'})[0], 403)
        self.assertEqual(self.call('PUT', path, {}, headers={'Content-Type': 'application/json; charset=utf-8'})[0], 200)

    def test_example_internal_review_is_never_nde_signoff(self):
        path = '/api/projects/chile-industry-regional-antofagasta'
        self.call('POST', path + '/snapshot/ws1')
        self.call('POST', path + '/snapshot/ws2')
        for name in ('', None):
            status, result = self.call('POST', path + '/internal_review', {'by': name})
            self.assertEqual(status, 400)
            self.assertIn('reviewer name is required', str(result))
        status, result = self.call('POST', path + '/internal_review', {'by': 'Example reviewer'})
        self.assertEqual(status, 200)
        self.assertEqual(result['meta']['status'], 'reviewed')
        self.assertEqual(result['meta']['reviewed_by'], 'Example reviewer')
        self.assertNotIn('signed_off_by', result['meta'])
        self.assertEqual(result['audit'][-1]['action'], 'internal review (not NDE sign-off)')
        report = self.call('GET', path + '/export/report.md', raw=True)[1]
        self.assertIn('Example data · internal review only (not NDE sign-off)', report)

    def test_plain_logo_and_placeholder_serve(self):
        logos = self.call('GET', '/assets/logos/partner-logos.json')[1]
        self.assertEqual(logos['partners']['unfccc']['variant'], 'plain')
        for filename in ('unfccc-logo-on-light.svg', 'unfccc-mark-placeholder.svg'):
            self.assertEqual(self.call('GET', '/assets/logos/' + filename, raw=True)[0], 200)


if __name__ == "__main__":
    unittest.main()
