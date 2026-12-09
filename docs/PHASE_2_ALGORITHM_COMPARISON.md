# Phase 2 Computer-Vision Refactor

## Module Layout

- `preprocessing.py`: image decoding, resolution/pixel validation, quality assessment and Gaussian/grayscale preprocessing.
- `note_detection.py`: largest plausible quadrilateral detection for currency-note localization.
- `perspective_correction.py`: perspective transform and normalized `1167 x 519` legacy coordinates.
- `feature_matching.py`: guarded ORB descriptors, cross-checked BF matching, homography and RANSAC.
- `ssim_analysis.py`: seven existing Rs. 500 template folders and SSIM extraction.
- `bleed_line_detection.py`: preserved left/right fixed-region and transition-count algorithm.
- `number_panel_detection.py`: preserved repeated thresholding and contour/rectangle filtering.
- `verification.py`: conservative final assessment.
- `visualization.py`: file-based annotated output.
- `analysis_service.py`: unified `analyze_currency(image, ...)` entry point.

## Original Versus Refactored Behavior

| Area | Original behavior | Refactor |
|---|---|---|
| Execution | Tkinter + Matplotlib + module globals | Independent service returning dataclasses |
| Decoding | `cv2.imread` path only | ndarray, path and encoded bytes support |
| Resize | Always resizes every input to `1167 x 519` | Preserves input in quality/preprocessing; uses note-localized perspective normalization to legacy coordinates for original feature logic |
| ORB | Assumes descriptors and sufficient matches | Returns explicit failure reasons when descriptors, matches or homography are unavailable |
| SSIM | Appends averages twice and divides empty lists | Appends exactly one average per feature and emits `INCONCLUSIVE` when no score exists |
| Bleed lines | Fixed crops and threshold 130 | Same crops and threshold, plus empty crop and no-valid-column handling |
| Number panel | Threshold range 95-150 plus contour filtering | Same range/step and filtering, with safe failures and the count still not treated as authenticity proof |
| Final result | Pass count presented as verification | `LIKELY_MATCH`, `POTENTIAL_MISMATCH` or `INCONCLUSIVE`; no authenticity probability |

## Preserved Legacy Constants

The following values came from the original implementation/report and remain configurable in `CVConfig`:

- ORB: 700 features, scale factor 1.2, 8 levels, edge threshold 15.
- Search areas and feature-area ranges: unchanged from `500_Testing.py`.
- Feature minimum SSIM values: `0.40, 0.40, 0.50, 0.40, 0.50, 0.45, 0.50`.
- Maximum SSIM override: `0.79`.
- Bleed threshold: 130.
- Bleed pass range: `4.7` through `5.6`.
- Number panel thresholds: 95 through 150 in increments of five.
- Legacy final rule: at least nine passing checks for `LIKELY_MATCH`.

These thresholds are not calibrated probability thresholds. They are preserved engineering conventions from the existing dataset and report.

## Result Policy

- `LIKELY_MATCH`: image quality is acceptable, sufficient evidence exists, and at least nine feature checks pass under the legacy rule.
- `POTENTIAL_MISMATCH`: sufficient evidence exists but fewer than nine checks pass.
- `INCONCLUSIVE`: quality is poor or fewer than seven evidence-bearing checks are available.

No result claims official authenticity.
