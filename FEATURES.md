# CARDIUM feature selection audit

**Team project by Varsha S Rao and collaborators**

The clinical experiment excluded the year of the first ultrasound. A second column still told the model whether a year was available. This audit checks how that happened and proposes a narrower selection rule.

## Why one flag passed

The cleaning code derived the first ultrasound year from the earliest parsed date. For numeric columns with missing values, it generated integer indicators ending in `_missing`. The screening filter checked exact names, a prefix and a suffix. The year column was on its exclusion list, but its indicator had a different name.

| Candidate | Original rule | Revised rule |
|---|---|---|
| us_year_first | Exclude | Exclude |
| us_year_first_missing | Include | Exclude |
| neutrophils_missing | Include | Include |

The revised rule checks the parent column of each missingness indicator. Of the 15 flags displayed in the notebook, the original rule allowed 15 and the revision allows 14. The display was limited to the 15 largest missingness rates. Other columns may need review as well.

Knowing that the year is absent cannot reveal the year itself. It may reflect differences in record collection. The saved outputs cannot show whether this flag was associated with the disease label or changed model performance.

## How many records were affected?

The notebook reported a missing-year fraction of 0.286232 across all 1,104 clinical records. Only 316 divided by 1,104 rounds to that fraction at six decimal places. This is an inferred count of records without a usable first year. It does not imply that those records lacked images.

| Cohort | Records | Missing first year |
|---|---:|---:|
| Full cleaning cohort | 1,104 | 316 |
| Records with linked images | 1,103 | 315 or 316 |

One record had no linked image. If that record lacked a year, 315 records with linked images lacked a year. If it had a year, 316 linked records lacked a year. The aggregate outputs leave both cases possible.

## Verify or check a local schema

Use Python 3.12 from the existing cardium-audit repository root. The new checker uses the standard library. The existing repository requirements are needed for the full test suite.

~~~sh
python feature_audit.py
python -m unittest -v
python feature_audit.py --header /path/to/schema.csv
~~~

The default command checks the recorded aggregate rates and prints selection counts and bounds. The optional command parses the first CSV record only. Prefer a header-only export with exact CARDIUM column names. It assumes that columns ending in `_missing` are numeric indicators. It does not inspect values or infer types. The output omits input field names, paths and patient information.

The checker is read-only. It does not change the original model or historical metrics. To use the revised filter in a separate experiment, apply `revised_numeric_rule` only to numeric candidate columns. Review field timing and provenance independently. The rule cannot identify arbitrary aliases or every derived feature.

## Evidence and limitations

The original implementation is in the CARDIUM Week 1–2 notebook. The cleaning function is in cell 7, the rate table in cell 18 and the numeric filter in cell 20, counting from one. The audit replayed the original filter using only the displayed names and their integer type. It checked the full and linked cohort sizes against the repository's clinical summary.

The previously reported AUROC difference of 0.066 came from a different experiment involving the labels used to fit a clinical history encoder. Assigning that difference to the year indicator would be incorrect. Measuring the indicator's effect would require a paired comparison with the same patients, folds and training procedure.

The audit includes only source code, tests, documentation and aggregate values. No clinical rows, image data, patient identifiers, individual predictions or model weights are included.
