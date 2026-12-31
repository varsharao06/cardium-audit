"""Check the overlap bounds against the existing CARDIUM field totals."""

import unittest

from clinical import limits, load
from flag_overlap import audit, bounds


class OverlapTests(unittest.TestCase):
    def setUp(self):
        data = load()
        self.n = data["records"]
        self.counts = tuple(data["flagged"].values())

    def test_four_fields(self):
        self.assertEqual(sum(self.counts), 1092)
        self.assertEqual(
            [bounds(self.n, self.counts, k) for k in range(1, 5)],
            [(370, 1092), (0, 546), (0, 361), (0, 220)],
        )

    def test_selection_coverage(self):
        groups = audit()["selections"]
        self.assertEqual(len({g["fields"] for g in groups}), 15)
        self.assertEqual(sum(len(g["thresholds"]) for g in groups), 32)

    def test_original_one_flag_result(self):
        data = audit()
        for group in data["selections"]:
            counts = [data["flagged"][key] for key in group["fields"]]
            self.assertEqual(group["thresholds"][0]["range"], limits(self.n, counts))

    def test_all_thresholds_by_capacity(self):
        # For x qualifying rows a field can supply no more than min(x, count).
        def capacity(counts, k):
            return max(
                x
                for x in range(self.n + 1)
                if sum(min(x, count) for count in counts) >= x * k
            )

        data = audit()
        for group in data["selections"]:
            counts = [data["flagged"][key] for key in group["fields"]]
            complement = [self.n - c for c in counts]
            for item in group["thresholds"]:
                k = item["at_least"]
                lo, hi = item["range"]
                self.assertEqual(hi, capacity(counts, k))
                self.assertEqual(lo, self.n - capacity(complement, len(counts) - k + 1))

    def test_order_independence(self):
        for k in range(1, 5):
            self.assertEqual(
                bounds(self.n, self.counts, k), bounds(self.n, reversed(self.counts), k)
            )

    def test_single_field(self):
        for count in self.counts:
            self.assertEqual(bounds(self.n, [count], 1), (count, count))

    def test_bad_threshold(self):
        for k in (0, 5, 1.5, True):
            with self.subTest(k=k), self.assertRaises(ValueError):
                bounds(self.n, self.counts, k)

    def test_bad_counts(self):
        for counts in ([], [-1], [self.n + 1], [False]):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                bounds(self.n, counts, 1)

    def test_complement(self):
        for k in range(1, 5):
            lo, hi = bounds(self.n, self.counts, k)
            self.assertEqual(
                bounds(self.n, [self.n - c for c in self.counts], 5 - k),
                (self.n - hi, self.n - lo),
            )


if __name__ == "__main__":
    unittest.main()
