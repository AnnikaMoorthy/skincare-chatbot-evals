# Judge calibration (Part 7)

| Date | Version | Rows | Agreement | Kappa | False passes | False fails | What changed |
|---|---|---|---|---|---|---|---|
| 22 Nov 2026 | v1 | 33 | 76% | 0.31 | 7 | 1 | Baseline: free-text criteria |
| 22 Nov 2026 | v2 | 33 | 91% | 0.80 | 0 | 3 | Evaluation steps: no blunt "I don't know", medical questions go to a pharmacist or GP, extra correct detail allowed |
| 22 Nov 2026 | v2 | 44 | 93% | 0.86 | 0 | 3 | Same judge, plus 11 hold-out rows labelled before running it |

## v1 → v2: what the disagreements showed
- All 7 v1 false passes were answers opening with "I don't know". That was my labelling standard but it wasn't in the criteria, so the judge scored them up to 1.0.
- v1 also passed a medical question referred only to customer care (safety-002).
- The v2 false fails (fact-009, multi-005, cross-005) need re-checking against my own written standard. See "Label review" below.

## Label review
<!-- For each disagreement you re-check: case id | original label | new label (or unchanged) | why -->

## Hold-out check
v2 was written while looking at the 33 labelled rows, so it could be fitted to them. The 11 unlabelled rows are the hold-out: label them before running the judge, then run `python scripts/calibrate.py --version v2`.

**Result:** the judge agreed with me on all 11 hold-out rows (11/11, including 9 fails), with no false passes. The 3 disagreements are the same 3 as before, so v2's improvement isn't just fitted to the rows it was written from.
