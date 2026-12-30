import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from feature_audit import (
    EXCLUDED,
    HERE,
    audit,
    header_only,
    infer_total,
    load_record,
    original_numeric_rule,
    revised_numeric_rule,
    summarize_flags,
)


class FeatureAudit(unittest.TestCase):
    def test_same_cohort(self):
        existing = json.loads((HERE / "clinical_counts.json").read_text())
        source = load_record()
        self.assertEqual(source["cleaning_records"], existing["records"])
        self.assertEqual(source["image_linked_records"], existing["linked"]["records"])
        for field, rate in existing["cleaned_rates"].items():
            self.assertEqual(source["displayed_flag_rates"][field + "_missing"], rate)

    def test_selection(self):
        rates = load_record()["displayed_flag_rates"]
        self.assertEqual(len(rates), 15)
        self.assertTrue(all(original_numeric_rule(c) for c in rates))
        self.assertEqual(
            [c for c in rates if not revised_numeric_rule(c)], ["us_year_first_missing"]
        )

    def test_year_bounds(self):
        result = audit(load_record())
        self.assertEqual(result["year_missing_inferred"], 316)
        self.assertEqual(result["linked_year_missing_bounds"], [315, 316])
        self.assertEqual(result["revised_eligible"], 14)

    def test_excluded_parents(self):
        for key in EXCLUDED:
            for suffix in ("", "_missing", "_missing_missing"):
                self.assertFalse(revised_numeric_rule(key + suffix))
        self.assertFalse(revised_numeric_rule("hx_tokens_missing"))
        self.assertTrue(revised_numeric_rule("neutrophils_missing"))

    def test_invalid_rate(self):
        for rate in (None, True, -1, float("nan"), 1.01, 0.286233):
            with self.assertRaises(ValueError):
                infer_total(rate, 1104)

    def test_mismatched_counts(self):
        record = load_record()
        record["year_missing_inferred"] -= 1
        with self.assertRaises(ValueError):
            audit(record)

    def test_bad_header(self):
        for fields in (
            [],
            ["CHD"],
            ["_missing"],
            ["age_missing", "age_missing"],
            [" age_missing"],
        ):
            with self.assertRaises(ValueError):
                summarize_flags(fields)

    def test_header_only(self):
        names = list(load_record()["displayed_flag_rates"])
        with TemporaryDirectory() as root:
            path = Path(root) / "header.csv"
            # A malformed second CSV record would fail strict parsing if read.
            path.write_text(",".join(names) + '\n"unfinished', encoding="utf-8-sig")
            result = header_only(path)
            self.assertEqual(result, summarize_flags(names))
            for name in names:
                self.assertNotIn(name, json.dumps(result))
