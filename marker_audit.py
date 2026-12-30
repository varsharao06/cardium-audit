"""Check the saved CARDIUM marker rates by Doppler flag and unit of analysis."""

import csv
import json
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FLAGS = {
    "images": "has_caliper",
    "doppler": "is_doppler",
    "patients": "any_caliper",
    "patients_doppler": "any_doppler",
}
GROUPS = set(FLAGS) | {"without_doppler", "with_doppler"}


@dataclass(frozen=True)
class Rate:
    flagged: int
    n: int

    @property
    def value(self):
        return Fraction(self.flagged, self.n)


def recover(n, displayed):
    """Find the unique integer compatible with a four-decimal rate."""
    rate = Fraction(displayed)
    if not 0 < n < 10000 or not 0 <= rate <= 1:
        raise ValueError("Expected a probability and a denominator below 10,000")
    # For n below 10,000, adjacent integer counts differ by more than 0.0001.
    count = round(n * rate)
    if round(Fraction(count, n), 4) != rate:
        raise ValueError("Rate incompatible with denominator")
    return Rate(count, n)


def read_rows():
    with (ROOT / "marker_rates.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def check(rows, record):
    result = {}
    for row in rows:
        group = row["group"]
        if group not in GROUPS or group in result:
            raise ValueError("Unexpected or repeated group")
        a, b = (
            recover(int(row[k + "_n"]), row[k + "_rate"]) for k in ("non_chd", "chd")
        )
        if not (0 < a.flagged < a.n and 0 < b.flagged < b.n):
            raise ValueError("Expected nonzero cells for the reported odds ratios")
        odds = Fraction(b.flagged * (a.n - a.flagged), a.flagged * (b.n - b.flagged))
        if round(odds, 4) != Fraction(row["odds_ratio"]):
            raise ValueError("Inconsistent odds ratio")
        if group in FLAGS:
            expected = record["flags_non_chd_then_chd"][FLAGS[group]]
            if [round(float(v.value), 3) for v in (a, b)] != expected:
                raise ValueError("Rate differs from repository summary")
        result[group] = (a, b)
    if set(result) != GROUPS:
        raise ValueError("Missing group")
    for i, label in enumerate(("non_chd", "chd")):
        all_images = result["images"][i]
        no, yes = result["without_doppler"][i], result["with_doppler"][i]
        if (
            no.n + yes.n != all_images.n
            or no.flagged + yes.flagged != all_images.flagged
        ):
            raise ValueError("Doppler groups do not reconstruct the image totals")
        if result["doppler"][i] != Rate(yes.n, all_images.n):
            raise ValueError("Doppler denominator mismatch")
        for group in ("patients", "patients_doppler"):
            if result[group][i].n != record[label]:
                raise ValueError("Patient denominator mismatch")
    return result


def gap(pair):
    """CHD minus non-CHD, in percentage points."""
    return 100 * (pair[1].value - pair[0].value)


def standardize(groups):
    """Apply the pooled image mix to each label's two marker rates."""
    strata = [groups[key] for key in ("without_doppler", "with_doppler")]
    sizes = [a.n + b.n for a, b in strata]
    return tuple(
        sum(pair[i].value * size for pair, size in zip(strata, sizes)) / sum(sizes)
        for i in (0, 1)
    )


def main():
    groups = check(read_rows(), json.loads((ROOT / "recorded.json").read_text()))
    for group in ("images", "without_doppler", "with_doppler", "patients"):
        a, b = groups[group]
        print(
            f"{group:17} Non-CHD {a.flagged}/{a.n}   CHD {b.flagged}/{b.n}   gap {float(gap((a, b))):.2f} pp"
        )
    a, b = standardize(groups)
    print(
        f"Pooled Doppler mix   Non-CHD {float(a):.2%}   CHD {float(b):.2%}   gap {float(100 * (b - a)):.2f} pp"
    )


if __name__ == "__main__":
    main()
