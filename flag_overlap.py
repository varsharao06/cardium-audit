"""Bound counts of records flagged in at least k selected CARDIUM lab fields."""

import json
from itertools import combinations

from clinical import LABS, check, limits, load


def _maximum(n, counts, k):
    """Remove j largest columns. Each qualifying row still needs k-j flags."""
    ordered = sorted(counts, reverse=True)
    return min(n, *(sum(ordered[j:]) // (k - j) for j in range(k)))


def bounds(n, counts, k):
    """Tight, separate endpoints given only the field totals."""
    counts = tuple(counts)
    limits(n, counts)  # Validate the cohort and each field count.
    if type(k) is not int or not 1 <= k <= len(counts):
        raise ValueError("Choose a threshold from one to the number of fields")
    # Below k flags means at least m-k+1 unflagged fields among the m selected.
    unflagged = [n - c for c in counts]
    low = n - _maximum(n, unflagged, len(counts) - k + 1)
    return low, _maximum(n, counts, k)


def audit():
    data = load()
    check(data)
    n = data["records"]
    counts = data["flagged"]
    results = []
    for size in range(len(LABS), 0, -1):
        for fields in combinations(LABS, size):
            values = [counts[name] for name in fields]
            results.append(
                {
                    "fields": fields,
                    "entries": sum(values),
                    "thresholds": [
                        {"at_least": k, "range": bounds(n, values, k)}
                        for k in range(1, size + 1)
                    ],
                }
            )
    return {"records": n, "flagged": counts, "selections": results}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
