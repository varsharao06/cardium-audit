import json
import unittest

from pair_overlap import RECORDED, bounds, observed_counts, possible_ranges, table


class PairOverlapTests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(RECORDED.read_text())

    def test_range(self):
        self.assertEqual(bounds(242, 192, 59), (9, 59))
        self.assertEqual(
            possible_ranges(self.record)["different_fold_same_label"], [133, 183]
        )

    def test_all_feasible_tables(self):
        feasible = []
        for k in range(243):
            counts = (k, 192 - k, 59 - k, 242 - 192 - 59 + k)
            if min(counts) < 0:
                with self.assertRaises(ValueError):
                    table(242, 192, 59, k)
            else:
                feasible.append(k)
                self.assertEqual(tuple(table(242, 192, 59, k).values()), counts)
        self.assertEqual(feasible, list(range(9, 60)))

    def test_conditional_bounds(self):
        ranges = possible_ranges(self.record)
        self.assertEqual(ranges["exact_different_fold"], [181, 192])
        self.assertEqual(ranges["exact_different_label"], [48, 59])

    def test_group_pair_conflict(self):
        self.record["exact_groups"].update(across=243, total=281)
        with self.assertRaises(ValueError):
            possible_ranges(self.record)

    def test_margins(self):
        for v in (-1, True, 0.5, 243):
            with self.assertRaises(ValueError):
                bounds(242, v, 59)

    def test_empty_search(self):
        self.assertEqual(set(observed_counts([]).values()), {0})

    def test_boolean_truth_table(self):
        for fold in (True, False):
            for label in (True, False):
                for exact in (True, False):
                    counts = observed_counts([(fold, label, exact)])
                    self.assertEqual(
                        counts.pop("exact_different_fold"), int(exact and fold)
                    )
                    self.assertEqual(
                        counts.pop("exact_different_label"), int(exact and label)
                    )
                    self.assertEqual(
                        counts, table(1, int(fold), int(label), int(fold and label))
                    )

    def test_missing_status(self):
        with self.assertRaises(ValueError):
            observed_counts([(True, None, False)])
