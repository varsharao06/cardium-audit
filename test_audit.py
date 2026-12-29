import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import audit

R = json.loads(Path(__file__).with_name("recorded.json").read_text())


class Review(unittest.TestCase):
    def test_cohort(self):
        self.assertEqual(R["patients"], R["chd"] + R["non_chd"])
        self.assertEqual(round(R["chd"] / R["patients"], 3), 0.067)

    def test_duplicate_units(self):
        for key in ["exact_groups", "similar_pairs"]:
            d = R[key]
            self.assertEqual(d["within"] + d["across"], d["total"])
        for k in ["cross_fold", "cross_label"]:
            self.assertLessEqual(R["similar_pairs"][k], R["similar_pairs"]["across"])

    def test_leakage_control(self):
        e = R["experiments"]
        for m in e.values():
            self.assertTrue(0 <= m["low"] <= m["auroc"] <= m["high"] <= 1)
        self.assertAlmostEqual(
            e["all_rows_invalid"]["auroc"] - e["train_only"]["auroc"], 0.066
        )

    def test_flag_order(self):
        non, chd = R["flags_non_chd_then_chd"]["any_caliper"]
        self.assertAlmostEqual(chd - non, 0.398)

    def test_distance_threshold(self):
        # Integer bit patterns only. Check the boundary and block indexing.
        vals = [0, 1023, 2047, (1 << 255) + 1023]
        expected = [
            (i, j, (x ^ y).bit_count())
            for i, x in enumerate(vals)
            for j, y in enumerate(vals)
            if i < j and (x ^ y).bit_count() <= 10
        ]
        self.assertEqual(
            list(
                audit.near_duplicate_pairs(vals, block=2).itertuples(
                    index=False, name=None
                )
            ),
            expected,
        )

    def test_empty_pairs(self):
        self.assertTrue(audit.near_duplicate_pairs([]).empty)

    def test_incomplete_folds(self):
        with TemporaryDirectory() as d:
            rows, issues = audit.read_folds(Path(d))
            self.assertTrue(rows.empty)
            self.assertEqual(len(issues), 12)
