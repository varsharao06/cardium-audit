# CARDIUM cross-fold duplicate audit

**Team project · Varsha S Rao and collaborators**

How many similar image pairs span different patients, different test folds and different labels at the same time? The original notebook reports the separate counts. This extension calculates the range they allow and adds a direct count to the local image audit.

## At least nine pairs meet both conditions

Of 425 similar image pairs, 183 were within one patient and **242 were across patients**. Among those 242 pairs, 192 crossed test folds and 59 had different labels.

Only 50 pairs stayed in the same fold. Even if all 50 had different labels, at least 9 of the 59 label disagreements had to cross folds. At the other extreme, all 59 could have crossed folds.

| Among 242 cross-patient pairs | Different labels | Same label | Total |
|---|---:|---:|---:|
| Different test folds | 9–59 | 133–183 | 192 |
| Same test fold | 0–50 | 0–50 | 50 |
| Total | 59 | 183 | 242 |

These are logical bounds from the saved counts. Each pair contributes once. One patient or image may occur in multiple pairs. The original directory checks reported zero fold errors, but they checked IDs and could not rule out shared images.

## How the counts fit together

Let k be the number of pairs that cross folds and have different labels. Then 192 − k cross folds with the same label, 59 − k stay in one fold with different labels, and k − 9 stay in one fold with the same label. All four counts must be nonnegative.

There are 51 integer tables consistent with those margins. Their probabilities are unknown. Determining the observed table requires pair-level information.

## What the exact matches add

The notebook found 269 groups of identical files. Of those groups, 231 spanned multiple patients. Each such group contributes at least one distinct cross-patient pair. A group may contribute several.

The notebook processed all 6,558 images without a reported read failure and searched for similar pairs before removing repeated copies. The search included pairs with zero visual difference hash distance. Assuming every cross-patient exact group contributed a pair to that search, at most 11 of the 242 pairs could be non-exact.

- At least 181 of 192 cross-fold pairs would then be exact matches.
- At least 48 of 59 pairs with different labels would then be exact matches.

These are separate conditional lower bounds. They cannot establish that any particular pair is an incorrect label or that a particular model trained on an evaluation image. Review the source records before changing splits or removing files.

## Verification and private reruns

The standalone report uses the existing recorded.json and the Python 3.12 standard library. Its totals match the saved CARDIUM Week 1 duplicate analysis. The original search compared 256-bit visual difference hashes and retained pairs at Hamming distance 10 or less.

~~~bash
python pair_overlap.py
python -m pip install -r requirements.txt
python -m unittest -v
~~~

For an authorized private rerun, use the existing audit.py command described in the README. The new cross_patient_overlap field gives the four observed counts plus the number of exact matches crossing folds and the number with different labels. It prints aggregates only. This review used the saved notebook counts. The full image search was not repeated.
