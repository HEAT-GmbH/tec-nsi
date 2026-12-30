"""E-mobility case: calculation rules, honest gaps and copy rules."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / 'tool/nsi_tool/web'
SCRIPT = """
globalThis.localStorage = { getItem: () => null, setItem() {} };
const E = require(process.argv[1]), v = E.PRESETS.taxi, zero = { ...v, rate: 0, residual: 0 };
const ready = Object.fromEntries(E.CONDITIONS.map(([k]) => [k, 0])), pts = [[2024.9, 10], [2025.9, 15], [2026.9, 25]];
const c = (o) => ({ country: "Test", v, scores: ready, points: pts, ...o });
console.log(JSON.stringify({
  zero: E.bank(zero), g: E.grantNeeded(E.PRESETS.bus), withGrant: E.passes(E.bank({ ...E.PRESETS.bus, grant: E.grantNeeded(E.PRESETS.bus) })),
  hopeless: E.grantNeeded({ ...v, tariff: 5 }), free: E.bank({ ...v, ev: v.ice, charger: 0 }).payback,
  passed: E.check(c({})).verdict, nodata: E.check(c({ points: [] })).verdict, blocked: E.check(c({ scores: { ...ready, charging: 3 } })).verdict,
  tiny: E.check(c({ points: [[2024.9, 0.1], [2025.9, 0.2], [2026.9, 0.5]] })).verdict, note: E.note(c({ points: [] })),
  slow: E.project(10, 2026, "slow").at(-1)[1], fast: E.project(10, 2026, "fast").at(-1)[1] }));
"""


class EmobilityTest(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'node not installed')
    def test_rules(self):
        r = json.loads(subprocess.run(['node', '-e', SCRIPT, str(WEB / 'emobility.js')], capture_output=True, text=True, check=True).stdout)
        # 30,000 + 1,500 - 22,000 = 9,500 extra; 50,000 km saves 5,250 - 1,275 + 1,000 = 4,975 a year for 7 years
        self.assertAlmostEqual(r['zero']['extra'], 9500)
        self.assertAlmostEqual(r['zero']['save'], 4975)
        self.assertAlmostEqual(r['zero']['npv'], 7 * 4975 - 9500)
        self.assertAlmostEqual(r['zero']['payback'], 9500 / 4975)
        self.assertGreater(r['g'], 0)
        self.assertTrue(r['withGrant'])
        self.assertIsNone(r['hopeless'])
        self.assertEqual(r['free'], 0)
        self.assertEqual(r['passed'], 'Tipping point probably passed')
        self.assertEqual(r['nodata'], 'Cannot be judged yet')
        self.assertEqual(r['blocked'], 'Not at the tipping point yet')
        self.assertEqual(r['tiny'], 'Not at the tipping point yet')
        self.assertIn('not on file', r['note'][0][1])
        self.assertLess(r['slow'], r['fast'])

    def test_copy(self):
        for name in ('emobility.js', 'emobility-data.js'):
            self.assertNotRegex((WEB / name).read_text(encoding='utf-8'), '[\u2013\u2014]')


if __name__ == '__main__':
    unittest.main()
