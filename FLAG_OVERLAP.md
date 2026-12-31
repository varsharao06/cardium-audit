# CARDIUM · How many records could have multiple lab flags?

**Team project · Varsha S Rao and collaborators**

## Four fields, 1,092 flagged entries

The [clinical profile](CLINICAL.md) counted numeric −1 markers in four fields across 1,104 clinical records. Each record can contribute once per field. At most **361 records** could have markers in three or more fields. The totals also allow **zero** records with multiple markers because the 1,092 entries could all occur in different records.

| Minimum number of flagged fields | Fewest possible records | Most possible records |
|---|---:|---:|
| 1 | 370 | 1,092 |
| 2 | 0 | 546 |
| 3 | 0 | 361 |
| 4 | 0 | 220 |

Each range applies separately. The groups overlap, so adding their counts would double-count records. No joint counts were saved.

## Why the upper bound is 361

Dividing 1,092 by three gives 364, but that calculation ignores how the flags are distributed across fields. A record can have only one neutrophil flag. To reach three flags, it must have at least two from the remaining fields.

Platelets, hemoglobin and white blood cells contributed 225, 220 and 277 flags respectively. Together they supply 722 flags, enough for at most 361 records with two each. That endpoint is feasible because each of those three totals is at most 361, their sum is exactly twice 361 and there are 370 neutrophil flags available.

## Method and limits

The analysis checks the [saved totals](clinical_counts.json) with [clinical.py](clinical.py). It uses all 1,104 clinical records, including the one without linked images. A flag follows the original numeric −1 rule for a scalar or the first element of a list. Other missing values and clinical validity are outside this analysis.

For a threshold of k flags, remove the j most frequently flagged fields for each j from zero through k − 1. Every qualifying record still needs at least k − j flags among the remaining fields. Divide their total by k − j, round down and take the smallest result, capped at the record count.

For a proposed count x, each field can contribute up to the smaller of x and its flag count. If these capacities sum to at least k times x, the flags can be allocated evenly across x records by cycling through those records one field at a time. No field repeats within a record. Any remaining flags for a field fit outside those x records. This establishes attainability. For the lower bound, apply the same upper-bound calculation to unflagged fields and subtract from the record count.

## Reproduce the ranges

Run with Python 3.12 and the standard library from the existing cardium-audit repository root.

```sh
python flag_overlap.py
python -m unittest -v test_clinical test_flag_overlap
```

The script reports 32 ranges across the 15 nonempty selections of four fields. The tests check each endpoint against a separate capacity calculation. The analysis uses aggregate counts only. No individual records were read or reconstructed.
