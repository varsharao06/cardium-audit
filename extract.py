"""Read only the aggregate text from saved Week 1–2 cells. Never run the notebook."""

import json
import re
import sys
from pathlib import Path


def extract(path):
    cells = json.loads(Path(path).read_text(encoding="utf8"))["cells"]

    def lines(n):
        return "\n".join("".join(o.get("text", [])) for o in cells[n]["outputs"])

    def values(n, pattern, kind=int):
        return list(map(kind, re.search(pattern, lines(n)).groups()))

    images, patients, chd, other = values(
        9,
        r"images: (\d+)\s+\| patients with images: (\d+)\s+\(CHD (\d+), Non-CHD (\d+)\)",
    )
    dup = values(
        15,
        r"exact-duplicate groups: (\d+)\s+\(within one patient: (\d+), ACROSS patients: (\d+)",
    )
    pairs = values(
        15,
        r"Hamming<=10\): (\d+); within patient (\d+), across patients (\d+) \(of which across DIFFERENT test folds: (\d+), with DIFFERENT labels: (\d+)",
    )

    def fields(names, vals):
        return dict(zip(names.split(), vals, strict=True))

    pilots = re.findall(
        r"AUROC ([.\d]+) \[([.\d]+)–([.\d]+)\], AUPRC ([.\d]+)", lines(19)
    )
    flags = {
        k: values(21, rf"- {k}: Non-CHD ([.\d]+) vs CHD ([.\d]+)", float)
        for k in ("has_caliper", "is_doppler", "any_caliper", "any_doppler")
    }
    return {
        "images": images,
        "patients": patients,
        "chd": chd,
        "non_chd": other,
        "fold_errors": values(9, r"fold integrity problems: (\d+)")[0],
        "median_images_chd_non_chd": values(
            10, r"CHD median (\d+).*Non-CHD median (\d+)"
        ),
        "exact_groups": fields("total within across", dup),
        "similar_pairs": fields("total within across cross_fold cross_label", pairs),
        "flags_non_chd_then_chd": flags,
        "experiments": {
            key: fields("auroc low high auprc", map(float, p))
            for key, p in zip(
                ["visit_counts", "train_only", "all_rows_invalid", "suspect_features"],
                pilots,
                strict=True,
            )
        },
    }


if __name__ == "__main__":
    print(json.dumps(extract(sys.argv[1]), indent=2))
