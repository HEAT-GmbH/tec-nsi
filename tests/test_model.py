import unittest
from nsi_fixtures import base, item, load, clone
from nsi_tool import model


class SchemaTest(unittest.TestCase):
    def setUp(self):
        self.d = base()
        self.d["portfolio"] = [item("P1"), item("P2", functions=["F3"])]
        self.d["pathways"] = [{"id": "PW1", "name": "x", "phases": [{"name": "a", "items": ["P1", "P2"]}]}]

    def assertRejected(self, d, fragment):
        errs = model.validate(d)
        self.assertTrue(any(fragment in e for e in errs), errs)

    def test_valid(self):
        self.assertEqual(model.validate(self.d), [])

    def test_more_than_two_high(self):
        self.d["functions"]["F5"]["priority"] = "High"
        self.assertRejected(self.d, "at most 2 High")

    def test_more_than_two_high_in_a_group(self):
        for f in ("F1", "F2", "F3"):
            self.d["functions"][f]["group_scores"]["industry"] = {"priority": "High", "barriers": []}
        self.assertRejected(self.d, "group industry")

    def test_custom_group_key_allowed(self):
        self.d["functions"]["F1"]["group_scores"]["finance"] = {"priority": "Low", "barriers": [1]}
        self.assertEqual(model.validate(self.d), [])
        self.assertIn("finance", model.groups(self.d))

    def test_barrier_out_of_range(self):
        self.d["functions"]["F1"]["barriers"] = [4, 0, 0]
        self.assertRejected(self.d, "barrier scores")
        self.d["functions"]["F1"]["barriers"] = [-1]
        self.assertRejected(self.d, "barrier scores")

    def test_barrier_not_int(self):
        self.d["functions"]["F1"]["barriers"] = ["2"]
        self.assertRejected(self.d, "integers")

    def test_unknown_element(self):
        self.d["portfolio"][0]["element"] = "Magic"
        self.assertRejected(self.d, "unknown element")

    def test_unknown_grid_cell(self):
        self.d["portfolio"][0]["cell"] = "Row 4"
        self.assertRejected(self.d, "unknown grid cell")

    def test_dangling_pathway_ref(self):
        self.d["pathways"][0]["phases"][0]["items"].append("P9")
        self.assertRejected(self.d, "unknown portfolio id P9")

    def test_dangling_evidence_ref(self):
        self.d["functions"]["F1"]["evidence"] = ["E9"]
        self.assertRejected(self.d, "unknown evidence id E9")

    def test_duplicate_portfolio_id(self):
        self.d["portfolio"].append(item("P1"))
        self.assertRejected(self.d, "unique")

    def test_bad_status_and_maturity(self):
        self.d["meta"]["status"] = "done"
        self.d["maturity"]["system"] = "nascent"
        self.assertRejected(self.d, "meta.status")
        self.assertRejected(self.d, "maturity.system")


    def test_duplicate_or_missing_pathway_id_and_bad_foresight(self):
        self.d["pathways"].append({"id": "PW1", "name": "dup", "phases": []})
        self.assertRejected(self.d, "pathway ids")
        self.d["pathways"][-1]["id"] = ""
        self.assertRejected(self.d, "pathway ids")
        self.d["pathways"].pop()
        self.d["foresight"] = "not a list"
        self.assertRejected(self.d, "foresight")

    def test_slug_fallback_for_non_ascii(self):
        self.assertEqual(model.project_id("---", "energy_storage"), "project-energy_storage")


class LegacyAndFixturesTest(unittest.TestCase):
    def test_legacy_v1_validates_and_migrates(self):
        legacy = load("gambia_energy_storage.json")
        self.assertEqual(model.validate(legacy), [])
        d = model.migrate(legacy)
        self.assertEqual(model.validate(d), [])
        self.assertEqual(d["functions"]["F3"]["barriers"], [2, 3, 2])
        self.assertEqual(d["functions"]["F2"]["priority"], legacy["priorities"]["F4"])
        self.assertEqual(d["legacy_function_archive"]["document"]["functions"]["F7"]["priority"], legacy["priorities"]["F7"])

    def test_fixtures_validate_and_are_illustrative(self):
        for name in ("gambia_energy_storage_v2.json", "chile_energy_storage.json", "montenegro_sump.json"):
            d = load(name)
            self.assertEqual(model.validate(d), [], name)
            self.assertTrue(d["meta"]["illustrative"], name)


class SnapshotDiffTest(unittest.TestCase):
    def test_snapshot_and_diff(self):
        d = base()
        d["portfolio"] = [item("P1")]
        with self.assertRaises(ValueError): model.snapshot(d, "ws2")
        model.snapshot(d, "ws1")
        self.assertEqual(d["meta"]["status"], "ws1")
        with self.assertRaises(ValueError): model.snapshot(d, "ws1")
        d["functions"]["F2"]["priority"] = "Low"
        d["portfolio"][0]["owner"] = "Ministry"
        d["portfolio"].append(item("P2"))
        d["maturity"]["system"] = "emergence"
        d["multilevel"]["niche"].append({"initiative": "Pilot", "function": "F4"})
        d["foresight"].append({"driver": "Cost drop", "horizon": "2030", "implication": "Revise tariff"})
        model.snapshot(d, "ws2")
        df = model.diff(d["workshops"]["ws1"]["data"], d["workshops"]["ws2"]["data"])
        self.assertEqual(df["functions"], [{"function": "F2", "field": "priority", "from": "Medium", "to": "Low"}])
        self.assertEqual(df["portfolio"], {"added": ["P2"], "removed": [], "changed": ["P1"]})
        self.assertEqual(df["maturity"][0]["to"], "emergence")
        self.assertEqual(df["multilevel"], [{"level": "niche", "from_count": 0, "to_count": 1}])
        self.assertTrue(df["foresight"])

    def test_divergence(self):
        d = clone(load("chile_energy_storage.json"))
        rows = {r["function"]: r for r in model.divergence(d)}
        self.assertTrue(rows["F6"]["flag"])
        self.assertEqual(rows["F6"]["spread"], round(7 / 3 - 1, 2))
        self.assertFalse(rows["F4"]["flag"])


if __name__ == "__main__":
    unittest.main()
