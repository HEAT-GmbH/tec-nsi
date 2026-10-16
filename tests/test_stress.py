import unittest
from nsi_fixtures import base, item
from nsi_tool import stress
from nsi_tool.framework import SCENARIOS


def checks(results, name):
    return [r for r in results if r["check"] == name]


class ChecksTest(unittest.TestCase):
    def setUp(self):
        # F1 and F3 High, each covered by two different grid rows; all levels and rows present.
        self.d = base()
        self.d["portfolio"] = [item("P1", cell="Services", functions=["F1"], level="niche"),
                               item("P2", cell="Projects", functions=["F1", "F4"], level="regime"),
                               item("P3", cell="Strategies", functions=["F3"], level="landscape"),
                               item("P4", cell="Services", functions=["F3"], level="niche")]

    def test_result_shape(self):
        for r in stress.run(self.d):
            self.assertEqual(set(r), {"check", "severity", "items", "explanation"})

    def test_clean_portfolio_has_no_structural_findings(self):
        res = stress.check_coverage(self.d) + stress.check_single_instrument(self.d) + stress.check_maturity(self.d) + stress.check_balance(self.d)
        self.assertEqual(res, [])

    def test_removing_only_f3_items_flags_f3_uncovered(self):
        self.d["portfolio"] = [i for i in self.d["portfolio"] if "F3" not in i["functions"]]
        cov = checks(stress.run(self.d), "coverage")
        self.assertEqual(cov[0]["items"], ["F3"])
        self.assertEqual(cov[0]["severity"], "high")

    def test_orphan_item(self):
        self.d["portfolio"].append(item("P9", functions=[]))
        orphans = [r for r in stress.check_coverage(self.d) if r["severity"] == "medium"]
        self.assertEqual(orphans[0]["items"], ["P9"])

    def test_single_instrument_trap(self):
        self.d["portfolio"][3]["cell"] = "Instruments"  # F3 now only in row 1 (Instruments, Strategies)
        r = stress.check_single_instrument(self.d)
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["items"][0], "F3")

    def test_maturity_mismatch(self):
        self.d["maturity"]["system"] = "emergence"
        self.d["functions"]["F1"]["barriers"] = [3, 2, 1]
        self.d["portfolio"] += [item("P5", functions=["F3"]), item("P6", functions=["F3"])]
        r = stress.check_maturity(self.d)
        self.assertEqual(r[0]["check"], "maturity_mismatch")
        self.assertIn("F1", r[0]["items"])
        self.d["maturity"]["system"] = "acceleration"
        self.assertEqual(stress.check_maturity(self.d), [])
        self.d["maturity"]["functions"]["F3"] = "emergence"
        self.assertEqual(stress.check_maturity(self.d)[0]["check"], "maturity_mismatch")

    def test_balance_levels_and_rows(self):
        for i in self.d["portfolio"]:
            i["level"], i["cell"] = "niche", "Services"
        names = [r["check"] for r in stress.check_balance(self.d)]
        self.assertEqual(names, ["balance_levels", "balance_grid_rows"])
        self.d["portfolio"] = []
        self.assertEqual(stress.check_balance(self.d)[0]["severity"], "high")


class ScenarioTest(unittest.TestCase):
    def test_each_scenario_hits_only_its_tagged_item(self):
        for sid in SCENARIOS:
            with self.subTest(sid):
                d = base(high=("F1",))
                d["portfolio"] = [item("P1", functions=["F1"], shocks=[sid]), item("P2", functions=["F2"])]
                d["pathways"] = [{"id": "PW1", "phases": [{"name": "a", "items": ["P1"]}, {"name": "b", "items": ["P2"]}]}]
                r = stress.run_scenario(d, sid)
                self.assertEqual(r["check"], f"scenario:{sid}")
                self.assertEqual(r["severity"], "high")
                self.assertEqual(r["items"], ["P1", "F1", "PW1"])  # weakened, uncovered High, broken pathway
                others = [stress.run_scenario(d, o) for o in SCENARIOS if o != sid]
                self.assertTrue(all(o["severity"] == "info" for o in others))

    def test_affinity_rules(self):
        d = base(high=("F6",))
        d["portfolio"] = [item("P1", element="Funding & resources", functions=["F6"]),
                          item("P2", element="Skills & training", functions=["F6"])]
        r = stress.run_scenario(d, "finance_shock")
        self.assertEqual(r["severity"], "medium")  # P1 weakened, but P2 still covers F6
        self.assertEqual(r["items"], ["P1"])
        self.assertEqual(len([x for x in stress.run(d) if x["check"].startswith("scenario:")]), 6)


if __name__ == "__main__":
    unittest.main()
