# Phase 1 Technical Assessment

## Repository Layout

The repository is nested:

- `README.md` documents installation and the legacy Tkinter workflow.
- `Project_files/500_Testing.py` contains the active Rs. 500 analysis pipeline.
- `Project_files/controller.py` connects the selection GUI to the analysis workflow.
- `Project_files/gui_1.py` provides denomination/image selection.
- `Project_files/gui_2.py` displays extracted feature images and status values.
- `Project_files/Dataset/` contains Rs. 500 and Rs. 2000 source images and feature templates.
- `Project_files/Fake Notes/` contains six fake Rs. 500 and six fake Rs. 2000 samples.
- `Project_files/FAKE_CURRENCY_DETECTOR_REPORT.pdf` describes the original methodology and reported testing.

The repository contains no web backend, frontend, database, PDF-report generator, PDF/video input workflow, webcam integration, or automated test suite.

## Existing Architecture

The current application is a synchronous Tkinter desktop workflow:

1. `gui_1.py` accepts a `.jpg` path and denomination.
2. `controller.py` routes denomination `1` to `500_Testing.py`.
3. `500_Testing.py` opens a Tkinter progress window, prints Matplotlib visualizations, and runs all ten checks.
4. `gui_2.py` displays extracted images and pass/fail values.

The legacy scripts share module-level mutable state and execute a GUI before returning results. `controller.py` also uses `runpy.run_path`, which is unsuitable for embedding the processing logic in FastAPI.

## Existing Computer-Vision Methodology

### Preprocessing

- `cv2.imread` loads the input image.
- The active Rs. 500 pipeline forcibly resizes the note to `1167 x 519`.
- Gaussian blur uses a `5 x 5` kernel.
- The image is converted to grayscale.

This fixed resize discards source proportions and makes the coordinate-based search regions dependent on one exact size.

### Features 1-7: ORB and SSIM

For each of seven security-feature templates, the pipeline:

- Masks the input image to a configured search rectangle.
- Creates ORB with 700 features, scale factor 1.2, 8 levels, and edge threshold 15.
- Uses BFMatcher with Hamming distance and cross-checking.
- Estimates homography with RANSAC.
- Bounds the matched region.
- Rejects regions outside configured area limits.
- Crops the region and calculates grayscale SSIM against the template.
- Compares the average SSIM and maximum SSIM against configured values.

The Rs. 500 feature templates contain six images per feature. The Rs. 2000 template set is present but no active Rs. 2000 analysis script exists.

### Features 8-9: Bleed Lines

The input is resized to the Rs. 500 coordinate system. Fixed regions are cropped from the left and right edges:

- Left: `[120:240, 12:35]`
- Right: `[120:260, 1135:1155]`

Pixels are thresholded at 130. The pipeline counts black-region transitions in each column, rejects columns with ten or more transitions, averages the remaining counts, and passes a count in the range `4.7` to `5.6`.

### Feature 10: Number Panel

The fixed `[410:500, 700:1080]` region is extracted. It is thresholded repeatedly from 95 through 150 in steps of five. Contours are filtered by area, containment, bottom distance, and height. The feature passes only when exactly nine filtered rectangles are detected at any threshold.

## Dataset Structure

The repository contains:

- 10 Rs. 500 note images.
- 9 Rs. 2000 note images.
- Seven Rs. 500 feature folders, six template images each.
- Seven Rs. 2000 feature folders, six template images each.
- Seven standalone Rs. 500 feature crops.
- Seven standalone Rs. 2000 feature crops.
- Six fake Rs. 500 images.
- Six fake Rs. 2000 images.
- `Image_not_found.jpg` used as a GUI fallback.

All sampled JPG files in the dataset decode successfully with OpenCV. Their dimensions vary substantially, so fixed coordinate assumptions are not robust.

The reported paper used 19 real notes and 12 fake notes, with 79% and 83% reported separate accuracies. These are small, non-independent, historical demonstrations, not calibrated scientific performance evidence.

## Existing Limitations

- The implementation claims or visually presents authentication and fake/genuine outcomes beyond what image comparison can establish.
- Hard-coded coordinates and dimensions only fit the original Rs. 500 image geometry.
- Search masks and feature-area limits are based on the fixed `1167 x 519` coordinate system.
- Cropping and threshold choices are empirical and were not derived from a validated dataset split.
- Only `.jpg` input is accepted by the Tkinter GUI.
- Rs. 2000 is offered by the GUI but has no implementation.
- Matplotlib, Tkinter, relative file paths, and module globals prevent clean API reuse.
- Images are processed through full Matplotlib windows and printed console output.
- No PDF, video, webcam, history, reporting, security, or database layer exists.
- The original report warns that selected thresholds need proper testing and presents a small reported accuracy study.

## Bugs and Technical Debt

1. `test_img = cv2.imread(path)` is not checked for `None`.
2. Descriptor sets are not checked before BFMatcher or keypoint indexing.
3. `cv2.findHomography` and its output mask are not failure-safe.
4. `testFeature_1_2_7` appends the same feature average twice: once before the empty check and once again inside `if len(score_set) != 0`.
5. The original code calculates `sum(score_set) / len(score_set)` before checking whether `score_set` is empty.
6. Template paths are relative to the process working directory.
7. Fixed file paths refer to `Image_not_found.jpg` and the `Dataset` folder.
8. The GUI only checks the filename suffix `".jpg"` and does not validate image content or MIME type.
9. The number-panel logic treats exactly nine contour-like regions as a pass, which is not serial-number authenticity proof.
10. SSIM values and pass thresholds are presented as authentication evidence rather than experimental screening evidence.
11. Processing can fail when `cv2.imread`, template loading, or region dimensions are invalid.
12. The 10-feature final rule is not calibrated and is not the same as a probability or official authentication result.

## Missing Implementations

- FastAPI application and REST schemas.
- SQLAlchemy models and scan history.
- Configurable paths and environment configuration.
- Image/PDF/video/media validation.
- PDF extraction and frame sampling.
- Browser webcam capture and analysis.
- ReportLab report generation.
- Frontend pages and database-backed dashboard statistics.
- Centralized logging and exceptions.
- Automated pytest coverage.
- Production and Windows startup documentation.

## Proposed Migration Strategy

### Phase 2: Independent Computer-Vision Core

- Preserve the original fixed-crop methodology for Rs. 500 only where it has value.
- Move the pipeline into importable CV modules with no Tkinter or Matplotlib dependencies.
- Preserve original coordinate constants temporarily behind configuration.
- Add perspective correction and image alignment without relying on a fixed output resize.
- Add descriptor, homography, crop, and empty-score guards.
- Correct the average-SSIM bug and support inconclusive outcomes.
- Define explicit, configurable thresholds and document that they are uncalibrated historical values.

### Phase 3-4: Backend and Image Workflow

- Create FastAPI, SQLAlchemy, Pydantic schemas, modular services, and scan records.
- Add secure file validation and random internal filenames.
- Implement Rs. 500 image upload and analysis first.
- Store only media references and structured results, not large binaries in SQLite.

### Phase 5-8: Frontend and Multi-Media

- Build the dashboard and upload, analysis, history, about, and camera interfaces.
- Add PyMuPDF page extraction, bounded video sampling, and webcam capture.
- Generate ReportLab reports from stored factual results.

### Phase 9-10: Quality and Delivery

- Test invalid files, oversized uploads, missing descriptors, missing templates, empty SSIM sets, database operations, report generation, and media parsing.
- Pin dependencies and provide environment, startup, deployment, and developer documentation.
- Document the application as an experimental visual-screening tool, not official banknote authentication.

## Threshold Review Policy

The legacy thresholds must be configuration values, not scientific constants:

- Feature 1-7: legacy SSIM minimum values: `0.4, 0.4, 0.5, 0.4, 0.5, 0.45, 0.5`; legacy maximum override: `0.79`.
- Bleed lines: legacy range `4.7` to `5.6`.
- Number panel: exactly nine character-like contours at a tested threshold.

These values came from the original implementation/report, not from a documented calibrated validation process. The assessment should require a separate dataset and clearly label the result as inconclusive when evidence is insufficient.
