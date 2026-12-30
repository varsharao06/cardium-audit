import json
import unittest

from marker_audit import ROOT, Rate, check, gap, read_rows, recover, standardize


class MarkerAudit(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "recorded.json").read_text())
        self.rows = read_rows()
        self.groups = check(self.rows, self.data)

    def test_image_counts(self):
        self.assertEqual(self.groups["images"], (Rate(854, 5468), Rate(297, 1051)))
        self.assertEqual(
            self.data["images"] - sum(x.n for x in self.groups["images"]), 39
        )

    def test_patient_counts(self):
        self.assertEqual(self.groups["patients"], (Rate(411, 1029), Rate(59, 74)))

    def test_strata(self):
        for key, expected in [
            ("without_doppler", 14.69),
            ("with_doppler", 7.74),
            ("images", 12.64),
        ]:
            self.assertAlmostEqual(float(gap(self.groups[key])), expected, places=2)

    def test_common_mix(self):
        a, b = standardize(self.groups)
        self.assertAlmostEqual(float(a), (5387 * 521 / 4472 + 1132 * 333 / 996) / 6519)
        self.assertAlmostEqual(float(b), (5387 * 241 / 915 + 1132 * 56 / 136) / 6519)
        self.assertAlmostEqual(float(100 * (b - a)), 13.482418, places=6)

    def test_reject_bad_rate_or_denominator(self):
        for n, r in [(0, "0.1562"), (10000, "0.1562"), (74, "0.1562"), (74, "1.1")]:
            with self.assertRaises(ValueError):
                recover(n, r)

    def test_reject_missing_or_duplicate(self):
        for rows in (self.rows[:-1], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                check(rows, self.data)

    def test_check_odds_ratio(self):
        self.rows[0]["odds_ratio"] = self.rows[1]["odds_ratio"]
        with self.assertRaisesRegex(ValueError, "odds ratio"):
            check(self.rows, self.data)

    def test_swapped_strata(self):
        a, b = self.rows[2:4]
        a["group"], b["group"] = b["group"], a["group"]
        with self.assertRaisesRegex(ValueError, "Doppler denominator"):
            check(self.rows, self.data)

    def test_check_patient_total(self):
        self.data["chd"] += 1
        with self.assertRaisesRegex(ValueError, "Patient denominator"):
            check(self.rows, self.data)
