# CARDIUM measurement marker audit

**Team project by Varsha S Rao and collaborators**

The original CARDIUM notebook used colour and shape rules to flag possible measurement overlays and Doppler colour. Could different proportions of Doppler images explain the difference in measurement flags between images labelled with and without congenital heart disease (CHD)?

## What changes when images are grouped by Doppler flag?

The CHD group had a higher measurement flag rate in both groups. The gap was largest in images without a Doppler flag. All differences below use CHD minus non-CHD and are expressed in percentage points.

| Images | Non-CHD | CHD | Gap |
|---|---:|---:|---:|
| All retained | 854 / 5,468 (15.62%) | 297 / 1,051 (28.26%) | 12.64 |
| Without Doppler flag | 521 / 4,472 (11.65%) | 241 / 915 (26.34%) | 14.69 |
| With Doppler flag | 333 / 996 (33.43%) | 56 / 136 (41.18%) | 7.74 |

The denominators and four-decimal rates come from the notebook. Each rate and denominator admits a single integer numerator at the displayed precision. The table shows those inferred counts. Differences use the fractions before rounding.

## Comparing the same mix of images

Among 6,519 retained images, 1,132 had a Doppler flag and 5,387 did not. The original Doppler flag rates were 18.22% for non-CHD images and 12.94% for CHD images.

This audit adds a calculation that gives both labels the same Doppler mix. Within each label, multiply the two measurement flag rates by 1,132 / 6,519 and 5,387 / 6,519 respectively and add them. The resulting rates are **15.43% for non-CHD and 28.92% for CHD**, a difference of **13.48 percentage points**. The observed difference persists under this weighting. It does not identify a cause.

## Why the unit matters

The notebook reported zero unreadable images and removed subsequent copies of byte-identical images within a patient. Its table covers 6,519 of 6,558 images. Images from the same patient may be correlated. The 39 excluded copies and the number of duplicate groups measure different things.

Counting each patient once, 411 of 1,029 non-CHD patients and 59 of 74 CHD patients had at least one flagged image. The notebook reported medians of four images per non-CHD patient and eleven per CHD patient. More images give a patient more opportunities to trigger a flag.

Both flags are automated estimates. Other on-screen text or colour can trigger them. The results warrant checking whether a model could use acquisition cues. They cannot show what any classifier learned or establish diagnostic performance.

## Reproduce the audit

Use Python 3.12 from the repository root. The new checks require only the standard library and the saved aggregate files.

```sh
python marker_audit.py
python -m unittest -v test_marker_audit
```

The CSV contains six aggregate rows from the Week 2 notebook table. The checker verifies the inferred counts against the reported odds ratios and existing summary, then reconciles the two Doppler groups with the overall image totals. It rejects incompatible counts and denominators of 10,000 or more to avoid ambiguous rounding. No images, patient records or model files are needed.
