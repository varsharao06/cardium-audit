# CARDIUM clinical data profile

**Team project · Varsha S Rao and collaborators**

This companion to the CARDIUM imaging audit checks the clinical cohort size, the share of congenital heart disease (CHD) labels and four laboratory fields that use a numeric −1 marker. It uses only saved aggregate outputs. The original clinical file was not reprocessed.

## Which denominator applies?

| Record set | CHD positive | CHD negative | Total |
|---|---:|---:|---:|
| Clinical JSON | 74 | 1,030 | 1,104 |
| With linked images | 74 | 1,029 | 1,103 |

The clinical notebook counted 74 positive labels among 1,104 records (6.70%). The separate image linkage audit reported one record without images. Its 6,558 images represent 1,103 patients. The correct denominator for the laboratory percentages is the full clinical count of 1,104.

## Four laboratory fields

| Field | Numeric −1 flags | Share of all clinical records |
|---|---:|---:|
| Neutrophils | 370 | 33.51% |
| White blood cells | 277 | 25.09% |
| Platelets | 225 | 20.38% |
| Hemoglobin | 220 | 19.93% |

The original statistical notebook checked a scalar or the first item in a list. It counted numeric −1 as missing or padded. The four fractions match the separate data cleaning notebook's missing rates when rounded to six decimal places. Equal totals cannot confirm that the same rows were flagged.

**How many records had at least one flag?** There are 1,092 flagged field entries. A record may contribute to multiple fields. At least 370 records must be represented because the largest field count is 370. At most 1,092 records can be represented if no flags overlap. The saved summaries cannot narrow that range.

## Run locally

Use Python 3.12. The default check uses the standard library. It verifies class totals, image linkage and the four rounded rates, then prints the possible range of records with any flag.

```sh
python clinical.py
python -m unittest -v test_clinical
```

To summarize a separate authorized local file, pass a JSON array of record objects. Keep this file outside version control. Each object must have a numeric binary CHD field. The four optional keys are platelets, hemoglobin, white_blood_cells and neutrophils.

```sh
python clinical.py --input /path/to/private/records.json
```

The local runner treats an absent field, an empty list, a null and a nonnumeric or nonfinite value as separate categories. A string containing −1 is not a numeric flag. A numeric value other than −1 has no clinical validity check. These distinctions extend the original notebook and are not available from its saved totals. The runner does not perform image linkage or reproduce the separate cleaning pipeline.

## Sources and limits

The class counts and marker counts come from the CARDIUM statistical analysis notebook. The linked cohort and cleaned rates come from the Week 1–2 audit notebook's image manifest and clinical cleaning outputs. Nine tests cover counting rules, consistency, input validation and exclusion of unrequested fields.

This package contains no patient rows, images, identifiers, private paths or individual measurements. Review local aggregate reports before sharing, especially for small groups. This is a data quality check with no model training or diagnostic conclusions.
