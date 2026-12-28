# Software requirements specification

Version 1.1, 26 December 2026. Version 1.0 was submitted in PA2. Owner: Roman Kutbeyev.

Change in 1.1: patient cards, one screen for both eyes and a diabetes risk estimate (FR-11 to FR-16, NFR-09). It was suggested to me on 26 December 2026. It is planned, not built, and not agreed with the supervisor yet.

Done: one user uploads one colour fundus image. The system checks it and returns a research assessment: grade 0-4 (ICDR scale), a flag for grade 2 or higher, confidence and a heatmap. Planned: a patient without diagnosed diabetes gets a risk estimate as a reason for a blood test, a patient with diabetes gets a check of both eyes, and one screen shows everything. The risk model estimates raised blood sugar now, it does not predict the future. User needs are assumptions, interviews are not done yet. Diabetic macular oedema and other diseases are out of scope.

## Functional requirements

| ID | Priority | Requirement | Acceptance criterion | Tests | Status |
| --- | --- | --- | --- | --- | --- |
| FR-01 | Must | The user uploads one JPG or PNG image, up to 20 MiB. | Valid RGB, greyscale and transparent images give status 200. A file of 20 MiB + 1 byte is rejected. | T01, T03 | Done |
| FR-02 | Must | The system checks the file before the model runs. | Empty or broken file, or a side below 224 pixels: 422. Other format: 415. More than 20 MiB or 40 million pixels: 413. The model is not called. | T02, T03 | Done |
| FR-03 | Must | The system gives an ICDR grade from 0 to 4. | Five finite probabilities from 0 to 1, sum 1 within 0.00001. The grade is the class with the highest probability. | T01, T04 | Done |
| FR-04 | Must | The system gives a binary flag for DR grade 2 or higher. | Score = p2 + p3 + p4. The flag is on when score >= threshold. The response contains the score and the threshold. | T01, T05 | Done |
| FR-05 | Must | The system explains its confidence. | The page shows the highest probability, the calibration status and the text that it is a model estimate. | T01, M01 | Done |
| FR-06 | Should | The system shows a Grad-CAM heatmap. | The map is drawn on the uploaded image in the right place. If the map fails, the grade stays the same and a warning is returned. | T07 | Done |
| FR-07 | Must | The user is told that the result comes from an AI model and is for research only. | The notice is on the upload page, next to the result and in the API response. | T08, M01 | Done |
| FR-08 | Must | The page has clear states: upload, processing, result and error. | The button is disabled during processing. The old result disappears when a new file is chosen. | M01 | Done |
| FR-09 | Must | Every result can be traced. | The response contains request_id, model_version and preprocessing_version. | T01, T06 | Done |
| FR-10 | Could | The system checks if the image quality is good enough. | Only after independent quality labels and a threshold exist. | None yet | Not planned in the course |
| FR-11 | Must | The user creates a patient card. | The card has a code, sex, birth year and a mark if diabetes is already diagnosed. A name is not accepted. A repeated code gives 409. | T11 | Planned, sprint 5 |
| FR-12 | Must | Images of the right and the left eye are saved in the card with their results. | Each result is linked to one patient, one eye and one model version. An invalid image is not saved. | T12 | Planned, sprint 5 |
| FR-13 | Must | One screen shows the whole patient. | A diagram of a person has lines from both eyes to the images and grades, and the diabetes risk. A click or the Enter key opens the details. | M02 | Planned, sprint 5 |
| FR-14 | Must | The system estimates the risk of raised blood sugar from a form. | Inputs: age, sex, height, weight, waist, blood pressure, blood pressure medicine, smoking. The answer has a probability and the main factors. It is not calculated if diabetes is already diagnosed. | T13 | Planned, sprint 6 |
| FR-15 | Must | The user deletes a patient card. | After deletion no record and no image of this patient is left in the database. | T14 | Planned, sprint 5 |
| FR-16 | Could | The system shows the visit history and makes a PDF report. | Only after all Must items are done. | None yet | If time remains |

## Non-functional requirements

| ID | Priority | Quality | Acceptance criterion | Tests | Status |
| --- | --- | --- | --- | --- | --- |
| NFR-01 | Must | Reproducibility | Split list, seed, package versions and weight checksum are kept. A repeated evaluation of the same weights changes QWK by 0.001 or less. | T09 | Done |
| NFR-02 | Must | Data minimisation | The check of one image stores nothing. Patient cards are stored only in a local database outside Git, with a code and no name. Images and file names are never written to logs. | T10 | Partly: logs tested, patient cards in sprint 5 |
| NFR-03 | Must | Error handling | No model: 503. Internal error: 500 without paths or stack trace. Every error has a request_id. | T06 | Done |
| NFR-04 | Should | Response time | p95 is 10 seconds or less on CPU for 100 requests after 10 warm-up requests. | P01 | Done |
| NFR-05 | Must | No leakage between data parts | Duplicate images never appear in two parts. Missing patient identifiers are reported as a limitation. | E01 | Done |
| NFR-06 | Must | Checked model quality | QWK, confusion matrix, AUROC, sensitivity, specificity, ECE and 95% intervals are reported. The target for internal QWK is 0.85. | E03, E04, E05 | Done for APTOS, external sets in sprint 8 |
| NFR-07 | Should | Accessibility | All actions work from the keyboard, the file input has a label, errors are text, no horizontal scrolling at 375 px. | U01 | Partly: 375 px, label and tab order checked, full check in sprint 9 |
| NFR-08 | Must | Safe file handling | Uploads are never executed. The file name is never used as a path. Limits are checked before decoding. | T02, T03 | Done |
| NFR-09 | Must | Checked quality of the risk model | Trained on NHANES 2017-2020, tested once on NHANES 2021-2023. AUROC with a 95% interval, calibration, sensitivity and specificity are reported. Target: AUROC 0.70 or more and better than age alone. | E06 | Planned, sprint 6 |

## Tests

| ID | What is checked | Requirements | Type |
| --- | --- | --- | --- |
| T01 | Valid PNG, JPG, greyscale and transparent image | FR-01, FR-03, FR-04, FR-05, FR-09 | Automatic |
| T02 | Empty file, text file, GIF, cut PNG, broken JPG | FR-02, NFR-08 | Automatic |
| T03 | 20 MiB and 20 MiB + 1 byte, more than 40 million pixels, sides of 223 and 224 pixels, file name with ../ | FR-01, FR-02, NFR-08 | Automatic |
| T04 | Softmax with very large numbers | FR-03 | Automatic |
| T05 | Score below, equal to and above the threshold | FR-04 | Automatic |
| T06 | No model, changed weights, internal error | FR-09, NFR-03 | Automatic |
| T07 | Heatmap position and size, heatmap failure | FR-06 | Automatic |
| T08 | AI and research notice on the page and in the API | FR-07 | Automatic |
| T09 | Second evaluation of the same weights | NFR-01 | Script evaluate.py |
| T10 | Logs without a file name | NFR-02 | Automatic |
| M01 | Page states with a real image in the browser | FR-05, FR-07, FR-08 | Browser check |
| E01 | Duplicates stay in one part of the split | NFR-05 | Automatic + script data.py |
| E03–E05 | Baselines, metrics, calibration, intervals | NFR-06 | Script evaluate.py |
| P01 | 100 requests after 10 warm-up requests | NFR-04 | Script benchmark.py |
| T11 | Card with a valid code, repeated code, name instead of a code | FR-11 | Automatic, planned |
| T12 | Right and left eye saved separately, invalid image not saved | FR-12 | Automatic, planned |
| T13 | Risk for a normal form, values out of range, diagnosed diabetes | FR-14 | Automatic, planned |
| T14 | Nothing is left after deletion | FR-15, NFR-02 | Automatic, planned |
| M02 | Patient screen with mouse, keyboard and at 375 px | FR-13 | Browser check, planned |
| E06 | Risk model on NHANES 2021-2023 | NFR-09 | Script, planned |
| U01 | 375 px width, keyboard, labels | NFR-07 | Browser check, partly done |

## API contract

`POST /api/v1/predict`, multipart field `image`.

- 200: request_id, grade, probabilities[5], confidence, calibration_status, referable_score, referable_threshold, referable_flag, model_version, preprocessing_version, heatmap (PNG in base64 or null), warnings[], notice.
- 413, 415, 422, 500, 503: error.code, error.message, request_id.

`GET /health`: status and model_loaded. `GET /`: the web page.
