"""Audit CARDIUM numeric missingness flags without reading clinical records."""

import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXCLUDED = {
    "chromosomal_abnormality",
    "screening_procedures",
    "n_visit_entries",
    "n_us_dates",
    "n_images",
    "us_year_first",
    "age_n",
    "gestational_week_of_imaging_n",
    "body_mass_index_n",
    "gestational_age_n",
    "CHD",
    "test_fold",
    "label_dir",
    "has_images",
    "label_json_vs_dir_mismatch",
}
SUFFIX = "_missing"


def original_numeric_rule(name):
    """Apply the notebook's name checks assuming integer or floating-point data."""
    return (
        name not in EXCLUDED
        and not name.startswith("post")
        and not name.endswith("_tokens")
    )


def revised_numeric_rule(name):
    """Require every parent of a missingness indicator to pass the same checks."""
    while name and original_numeric_rule(name):
        if not name.endswith(SUFFIX):
            return True
        name = name.removesuffix(SUFFIX)
    return False


def summarize_flags(columns):
    """Only audit candidate numeric indicators, never print input column names."""
    columns = list(columns)
    if (
        not columns
        or any(
            not isinstance(c, str) or not c.strip() or c != c.strip() for c in columns
        )
        or len(set(columns)) != len(columns)
    ):
        raise ValueError("Expected distinct, nonempty column names")
    flags = [c for c in columns if c.endswith(SUFFIX)]
    if not flags or SUFFIX in flags:
        raise ValueError("No usable missingness indicators")
    old = sum(original_numeric_rule(c) for c in flags)
    new = sum(revised_numeric_rule(c) for c in flags)
    return {
        "flags": len(flags),
        "original_eligible": old,
        "revised_eligible": new,
        "newly_excluded": old - new,
    }


def infer_total(rate, n):
    """Require a unique integer count consistent with a six-decimal rate."""
    if (
        type(n) is not int
        or n < 1
        or type(rate) not in (int, float)
        or not 0 <= rate <= 1
    ):
        raise ValueError("Invalid cohort size or rate")
    possible = [i for i in range(n + 1) if round(i / n, 6) == rate]
    if len(possible) != 1:
        raise ValueError("Rounded rate cannot identify a unique count")
    return possible[0]


def load_record():
    return json.loads((HERE / "feature_review.json").read_text(encoding="utf-8"))


def audit(record):
    rates = record["displayed_flag_rates"]
    total, linked = record["cleaning_records"], record["image_linked_records"]
    if type(linked) is not int or type(total) is not int or not 0 < linked <= total:
        raise ValueError("Inconsistent record totals")
    flags = summarize_flags(rates)
    if (
        flags["original_eligible"] != record["original_rule_eligible"]
        or flags["newly_excluded"] != record["original_rule_retained_proxy_flags"]
    ):
        raise ValueError("Selection counts differ from the notebook replay")
    counts = {name: infer_total(rate, total) for name, rate in rates.items()}
    missing = counts["us_year_first_missing"]
    if missing != record["year_missing_inferred"]:
        raise ValueError("Inferred year count differs from the saved record")
    return {
        **flags,
        "cleaning_records": total,
        "year_missing_inferred": missing,
        "linked_year_missing_bounds": [
            max(0, missing - (total - linked)),
            min(missing, linked),
        ],
    }


def header_only(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        columns = next(csv.reader(f, strict=True), [])
    return summarize_flags(columns)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--header", type=Path, help="Local CSV with CARDIUM-style headers"
    )
    args = parser.parse_args()
    try:
        report = header_only(args.header) if args.header else audit(load_record())
        print(json.dumps(report, indent=2))
    except (OSError, ValueError, KeyError, csv.Error):
        parser.exit(2, "Check header names or aggregate record. No report generated.\n")
