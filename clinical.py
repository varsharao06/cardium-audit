"""CARDIUM record counts and numeric -1 flags. Print aggregates only."""

import argparse
import json
import math
from pathlib import Path

LABS = ("platelets", "hemoglobin", "white_blood_cells", "neutrophils")


def load():
    return json.loads(Path(__file__).with_name("clinical_counts.json").read_text())


def category(row, field):
    """Follow the notebook's first-element rule and separate nonnumeric entries."""
    if field not in row:
        return "absent"
    item = row[field]
    if isinstance(item, list):
        if not item:
            return "empty_list"
        item = item[0]
    if item is None:
        return "null"
    if type(item) not in (int, float) or (
        type(item) is float and not math.isfinite(item)
    ):
        return "invalid"
    return "flagged" if item == -1 else "other_numeric"


def summarize(rows):
    """Process a local JSON array without exposing source identifiers or values."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty record array")
    fields = {
        key: dict.fromkeys(
            ("flagged", "absent", "empty_list", "null", "invalid", "other_numeric"), 0
        )
        for key in LABS
    }
    positive = 0
    for row in rows:
        if not isinstance(row, dict):
            raise TypeError("Expected objects")
        label = row.get("CHD")
        if type(label) not in (int, float) or label not in (0, 1):
            raise ValueError("Expected numeric binary labels")
        positive += int(label)
        for key in LABS:
            fields[key][category(row, key)] += 1
    return {
        "records": len(rows),
        "positive": positive,
        "negative": len(rows) - positive,
        "lab_counts": fields,
    }


def limits(total, counts):
    """Bounds on records with one or more flags when overlaps are unknown."""
    counts = tuple(counts)
    if (
        type(total) is not int
        or total <= 0
        or not counts
        or any(type(n) is not int or not 0 <= n <= total for n in counts)
    ):
        raise ValueError("Invalid totals")
    return max(counts), min(total, sum(counts))


def check(record):
    n = record["records"]
    linked = record["linked"]
    for group in (record, linked):
        if (
            any(
                type(group[k]) is not int or group[k] < 0
                for k in ("records", "positive", "negative")
            )
            or group["positive"] + group["negative"] != group["records"]
        ):
            raise ValueError("Inconsistent label totals")
    if linked["records"] + record["unlinked"] != n or any(
        linked[k] > record[k] for k in ("positive", "negative")
    ):
        raise ValueError("Inconsistent linkage")
    flags = record["flagged"]
    rates = record["cleaned_rates"]
    if set(flags) != set(LABS) or set(rates) != set(LABS):
        raise ValueError("Expected four lab fields")
    bounds = limits(n, flags.values())
    for key in LABS:
        if round(flags[key] / n, 6) != rates[key]:
            raise ValueError("Flag fraction and recorded cleaned rate differ")
    return bounds


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Optional private JSON array")
    args = parser.parse_args()
    if args.input is not None:
        try:
            data = summarize(json.loads(args.input.read_text(encoding="utf-8")))
        except (OSError, TypeError, ValueError, RecursionError):
            parser.exit(
                1, "Cannot read input. Check JSON structure and numeric CHD labels.\n"
            )
        print(json.dumps(data, indent=2))
        return
    data = load()
    low, high = check(data)
    n = data["records"]
    print(
        f"{n:,} clinical records, {data['positive']} CHD-positive, {data['linked']['records']:,} linked to images"
    )
    for key, count in data["flagged"].items():
        print(f"{key:18} {count:4}  {count / n:.2%}")
    print(f"Records with one or more numeric -1 flags range from {low:,} to {high:,}.")


if __name__ == "__main__":
    main()
