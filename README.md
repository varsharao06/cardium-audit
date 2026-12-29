# CARDIUM data quality audit

This repository contains audit code and aggregate results from the [CARDIUM](https://bcv-uniandes.github.io/CardiumPage/) fetal heart dataset. See the [dataset authors’ repository](https://github.com/BCV-Uniandes/Cardium) for the original project.

Can the same scan appear under different patient IDs? Could the number of visits or on-screen measurements reveal the label? The Week 1–2 data engineering notebook examined these questions using three patient folds. The smaller [fetal heart classification experiments](https://github.com/varsharao06/fetal-heart-experiments) used different samples and splits.

## What needs review

The notebook recorded 6,558 images from 1,103 patients, including 74 with a congenital heart disease (CHD) label. The patient directory check reported zero fold errors. A comparison of the images still flagged **192 pairs across patient IDs and test folds**. Directory checks alone cannot establish independence.

| Comparison | Total | Within one patient | Across patient IDs |
|---|---:|---:|---:|
| Groups of byte-identical files | 269 | 38 | 231 |
| Visually similar image pairs | 425 | 183 | 242 |

The second row counts pairs whose 256-bit difference hashes differ in at most 10 positions. Exact copies can also be included. Of the 242 cross-patient pairs, 192 crossed test folds and 59 had different labels. Those subsets may overlap. A candidate match needs visual and provenance review before anyone changes a label or removes a file.

## Could acquisition patterns predict the label?

| Recorded measure | Non-CHD | CHD |
|---|---:|---:|
| Median images per patient | 4 | 11 |
| Images flagged for measurement markers | 15.6% | 28.3% |
| Patients with at least one flagged image | 39.9% | 79.7% |
| Images flagged for Doppler colour | 18.2% | 12.9% |

The marker detector uses colour and geometry. It can mistake other screen content for measurements. Patients with more images also have more opportunities to trigger a flag. Confirm the detector on a private sample before drawing conclusions.

## Recorded controls

The original notebook fitted logistic regression across three patient folds. It pooled out-of-fold predictions and bootstrapped AUROC intervals. Average precision reflects a 6.7% positive share.

| Inputs | AUROC (95% interval) | Average precision |
|---|---:|---:|
| Visit and image counts alone | 0.815 (0.767–0.861) | 0.276 |
| Clinical variables, encoder fitted on training rows | 0.584 (0.514–0.652) | 0.089 |
| Encoder deliberately fitted on all rows, invalid evaluation | 0.650 (0.580–0.718) | 0.138 |
| Clinical variables plus potentially post-diagnosis fields | 0.624 (0.551–0.697) | 0.124 |

The invalid control used held-out labels to encode clinical history. This raised the recorded AUROC by 0.066. Counts alone also predicted the label well, so acquisition patterns deserve investigation. These are checks for bias and leakage. They do not establish clinical performance or explain results from a separate experiment.

## Verify the record

Use Python 3.12. Seven tests cover aggregate arithmetic, feature-encoding comparisons, similarity thresholds and missing folds.

~~~bash
python -m pip install -r requirements.txt
python -m unittest -v
~~~

The included `recorded.json` was extracted from saved text in cells 10, 11, 16, 20 and 22, counting from one. The extractor depends on the original order. It reads notebook JSON without executing cells. The original notebook is excluded.

~~~bash
python extract.py /path/to/private/week12.ipynb
~~~

## Optional private image audit

The local runner adapts the image checks from `cardium_prep.py` embedded in cell 7. It expects `flat/CLASS/PATIENT/*.png` and `folds/fold_K/SPLIT/CLASS/PATIENT/` directories. CLASS is CHD or Non_CHD, K is 1 through 3 and SPLIT is train or test. Keep the source directories outside the project.

~~~bash
python audit.py /path/to/private/flat /path/to/private/folds
~~~

The runner checks folder consistency, compares files and calculates image and patient flag rates. It uses SHA-256 for exact file grouping in place of the original SHA-1. It removes repeat copies within a patient only when calculating flag rates. It prints aggregates and omits the original clinical records, clinical model fitting, row exports, thumbnails and contact sheets. No private image pass or clinical fitting was repeated for this review.

## Before evaluating another model

1. Have an authorized reviewer examine cross-fold candidates locally. Resolve conflicting labels against source records.
2. Keep related scans together and document any changes to the official split. Fit all transformations inside training folds.
3. Repeat evaluation with patient-level weighting and compare against a count-only baseline. Check the effect of masking measurement markers.
