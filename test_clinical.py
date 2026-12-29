import json
import unittest

from clinical import LABS, category, check, limits, load, summarize


class ClinicalChecks(unittest.TestCase):
    def test_totals(self):
        data = load()
        self.assertEqual(check(data), (370, 1092))
        self.assertEqual(
            (data["records"], data["positive"], data["negative"]), (1104, 74, 1030)
        )
        self.assertEqual(data["linked"]["records"], 1103)
        self.assertEqual(data["unlinked"], 1)

    def test_linkage(self):
        data = load()
        data["unlinked"] = 0
        with self.assertRaises(ValueError):
            check(data)

    def test_lab_agreement(self):
        data = load()
        for key in LABS:
            self.assertEqual(
                data["flagged"][key],
                round(data["cleaned_rates"][key] * data["records"]),
            )
        data["flagged"]["platelets"] += 1
        with self.assertRaises(ValueError):
            check(data)

    def test_bounds(self):
        self.assertEqual(limits(10, [8, 6]), (8, 10))
        self.assertEqual(limits(10, [0, 0]), (0, 0))
        with self.assertRaises(ValueError):
            limits(10, [11])

    def test_first_value(self):
        for value in (-1, -1.0, [-1, 0]):
            self.assertEqual(category({"x": value}, "x"), "flagged")
        self.assertEqual(category({"x": [0, -1]}, "x"), "other_numeric")

    def test_separate_states(self):
        self.assertEqual(category({}, "x"), "absent")
        for value, expected in [
            (None, "null"),
            ([], "empty_list"),
            (True, "invalid"),
            ("-1", "invalid"),
            (float("nan"), "invalid"),
        ]:
            self.assertEqual(category({"x": value}, "x"), expected)

    def test_labels(self):
        for rows in [[], [{}], [{"CHD": True}], [{"CHD": 2}], [{"CHD": "0"}]]:
            with self.assertRaises(ValueError):
                summarize(rows)

    def test_no_raw_fields(self):
        result = summarize([{"CHD": 0, "ignored": "private-marker", "platelets": [-1]}])
        text = json.dumps(result)
        self.assertNotIn("private-marker", text)
        self.assertNotIn("ignored", text)
        self.assertEqual(result["lab_counts"]["platelets"]["flagged"], 1)
        for counts in result["lab_counts"].values():
            self.assertEqual(sum(counts.values()), result["records"])

    def test_non_object(self):
        with self.assertRaises(TypeError):
            summarize([None])
