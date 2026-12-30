"""Tests for CLIMTEC Water Resilience anchor, Chile Water Resilience seed, and staging preview gate."""
import json, os, re, shutil, tempfile, threading, unittest
import urllib.request, urllib.error
from pathlib import Path
from unittest import mock
from nsi_fixtures import load, ROOT
from nsi_tool import framework, model, context, ctcn, render, stress, server


class WaterResilienceTest(unittest.TestCase):
    def setUp(self):
        self.d = load("chile_water_resilience.json")

    def test_framework_has_water_resilience_and_15_steep_factors(self):
        self.assertIn("water_resilience", framework.SECTORS)
        steep = framework.WATER_RESILIENCE_STEEP
        self.assertEqual(len(steep["factors"]), 15)
        self.assertEqual(len(steep["narratives"]), 3)
        for item in steep["factors"]:
            self.assertIn(item["dim"], ("Social", "Technological", "Environmental", "Economic", "Political"))
            self.assertTrue(set(item["functions"]) <= set(framework.FUNCTIONS))

    def test_chile_water_resilience_schema_divergence_and_exports(self):
        self.assertEqual(model.validate(self.d), [])
        self.assertEqual(self.d["meta"]["country"], "Chile")
        self.assertEqual(self.d["meta"]["sector"], "water_resilience")
        self.assertTrue(self.d["meta"]["illustrative"] and self.d["meta"]["example_data"])
        # Multi-group scores provide live disagreement signal for Workshop 1 demos
        div = model.divergence(self.d)
        self.assertTrue(any(row["spread"] >= 1.5 for row in div))
        # Stress test & exports
        sr = stress.run(self.d)
        self.assertIsInstance(sr, list)
        self.assertIn("Water Resilience", render.report_md(self.d))
        self.assertIn("Water resilience and climate adaptation", render.catalyst_md(self.d, "I"))
        form = ctcn.generate(self.d)
        self.assertEqual(set(form["fields"]), set(ctcn.FIELDS))
        for k in ("name", "date", "signature"):
            self.assertEqual(form["fields"]["nde_signature." + k], "")
        # Copy hygiene: no em/en dashes, no vendor names
        blob = (Path(ROOT) / "examples/chile_water_resilience.json").read_text(encoding="utf-8")
        self.assertNotRegex(blob, "[\u2013\u2014]")
        self.assertNotRegex(blob, re.compile(r"\b(?:Claude|OpenAI|Anthropic|ChatGPT|Gemini)\b", re.I))

    def test_water_resilience_context_blocks(self):
        blocks = context.green_pathway(self.d)["blocks"]
        ids = {b["id"] for b in blocks}
        self.assertEqual(ids, {"overview", "water_resilience", "circular", "just_transition"})


class StagingGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.srv = server.make_server(0, self.tmp)
        self.base = f"http://127.0.0.1:{self.srv.server_address[1]}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        shutil.rmtree(self.tmp)

    def req(self, method, path, headers=None, body=None, content_type="application/json"):
        data = body.encode() if isinstance(body, str) else (json.dumps(body).encode() if body is not None else None)
        hdrs = {"Content-Type": content_type, **(headers or {})}
        r = urllib.request.Request(self.base + path, data, hdrs, method=method)
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **kw): return None
        opener = urllib.request.build_opener(NoRedirect)
        try:
            with opener.open(r) as resp:
                return resp.status, resp.read().decode(), dict(resp.headers)
        except urllib.error.HTTPError as e:
            with e:
                return e.code, e.read().decode(), dict(e.headers)

    def test_healthz_always_ok(self):
        st, body, _ = self.req("GET", "/healthz")
        self.assertEqual(st, 200)
        self.assertIn('"ok": true', body)

    def test_public_host_and_cloudflare_email_allowlist(self):
        env = {
            "NSI_PUBLIC_HOST": "nsi-preview.heat-international.de",
            "NSI_ACCESS_ALLOWLIST": "Reviewer1@example.org, Reviewer2@example.org",
        }
        with mock.patch.dict(os.environ, env, clear=False):
            # Missing email header rejected
            st, _, _ = self.req("GET", "/api/projects", headers={"Host": "nsi-preview.heat-international.de"})
            self.assertEqual(st, 403)
            # Unknown email rejected
            st, _, _ = self.req("GET", "/api/projects", headers={"Host": "nsi-preview.heat-international.de", "Cf-Access-Authenticated-User-Email": "other@example.com"})
            self.assertEqual(st, 403)
            # Allowlisted email accepted (case-insensitive)
            st, body, _ = self.req("GET", "/api/projects", headers={"Host": "nsi-preview.heat-international.de", "Cf-Access-Authenticated-User-Email": "reviewer2@example.org"})
            self.assertEqual(st, 200)
            self.assertIn("chile-water_resilience", body)

    def test_access_code_login_and_header_gate(self):
        with mock.patch.dict(os.environ, {"NSI_ACCESS_CODE": "climtec-preview-2026"}, clear=False):
            # Browser GET redirects to /login; API GET returns 401
            st, _, hdrs = self.req("GET", "/editor")
            self.assertEqual(st, 302)
            self.assertEqual(hdrs.get("Location"), "/login")
            st, _, _ = self.req("GET", "/api/projects")
            self.assertEqual(st, 401)
            # Valid header passes
            st, _, _ = self.req("GET", "/api/projects", headers={"X-NSI-Access": "climtec-preview-2026"})
            self.assertEqual(st, 200)
            # Form POST login sets HttpOnly cookie
            st, _, hdrs = self.req("POST", "/login", body="code=climtec-preview-2026", content_type="application/x-www-form-urlencoded")
            self.assertEqual(st, 302)
            cookie = hdrs.get("Set-Cookie", "").split(";")[0]
            self.assertIn("nsi_access=", cookie)
            st, _, _ = self.req("GET", "/api/projects", headers={"Cookie": cookie})
            self.assertEqual(st, 200)


if __name__ == "__main__":
    unittest.main()
