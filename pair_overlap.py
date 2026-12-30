"""Check what CARDIUM's aggregate similarity counts imply about fold overlap."""

import json
from collections import Counter
from pathlib import Path

RECORDED = Path(__file__).with_name("recorded.json")


def bounds(total, first, second):
    """Minimum and maximum intersection given two counts in one population."""
    if any(type(x) is not int or not 0 <= x <= total for x in (total, first, second)):
        raise ValueError("Invalid pair totals.")
    return max(0, first + second - total), min(first, second)


def table(total, folds, labels, both):
    low, high = bounds(total, folds, labels)
    if type(both) is not int or not low <= both <= high:
        raise ValueError("Overlap is incompatible with the two margins.")
    return {
        "different_fold_different_label": both,
        "different_fold_same_label": folds - both,
        "same_fold_different_label": labels - both,
        "same_fold_same_label": total - folds - labels + both,
    }


def possible_ranges(record):
    groups, pairs = record["exact_groups"], record["similar_pairs"]
    for item in (groups, pairs):
        values = [item[k] for k in ("total", "within", "across")]
        if (
            any(type(v) is not int or v < 0 for v in values)
            or sum(values[1:]) != values[0]
        ):
            raise ValueError("Check within-patient and cross-patient totals.")
    total, folds, labels = (pairs[k] for k in ("across", "cross_fold", "cross_label"))
    low, high = bounds(total, folds, labels)
    ends = [table(total, folds, labels, x) for x in (low, high)]
    result = {k: sorted(row[k] for row in ends) for k in ends[0]}
    # Each exact group spanning patients contributes at least one distinct
    # cross-patient pair if all exact matches entered the similarity search.
    minimum_exact = groups["across"]
    if groups["within"] > pairs["within"]:
        raise ValueError("Too few within-patient pairs for the exact groups.")
    for key, count in (("different_fold", folds), ("different_label", labels)):
        lower, _ = bounds(total, minimum_exact, count)
        result["exact_" + key] = [lower, count]
    return result


def observed_counts(flags):
    """Count cross-patient pairs. Each input is (different fold, different label, exact)."""
    cells = Counter()
    exact_fold = exact_label = 0
    for fold, label, exact in flags:
        if any(type(v) is not bool for v in (fold, label, exact)):
            raise ValueError("Expected three boolean flags per pair.")
        cells[fold, label] += 1
        exact_fold += int(exact and fold)
        exact_label += int(exact and label)
    both = cells[True, True]
    result = table(
        sum(cells.values()), both + cells[True, False], both + cells[False, True], both
    )
    return {
        **result,
        "exact_different_fold": exact_fold,
        "exact_different_label": exact_label,
    }


if __name__ == "__main__":
    print(json.dumps(possible_ranges(json.loads(RECORDED.read_text())), indent=2))
