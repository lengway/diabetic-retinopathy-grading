# Results

## Retina model, first baseline

26 December 2026. EfficientNet-B0, one run, seed 42, test part of APTOS 2019 (367 images). Protocol: [evaluation-protocol.md](../evaluation-protocol.md), fixed before training. No deviations.

| Metric | Result | 95% interval |
|---|---|---|
| QWK | 0.852 | 0.816–0.885 |
| Accuracy | 0.771 | – |
| Macro-F1 | 0.562 | – |
| AUROC, grade 2 or higher | 0.982 | 0.971–0.992 |
| Sensitivity / specificity at threshold 0.555 | 0.953 / 0.908 | 0.916–0.986 / 0.867–0.946 |
| ECE before / after temperature scaling | 0.042 / 0.027 | – |
| Naive baseline: QWK / accuracy | 0.000 / 0.493 | – |

Files: `efficientnet_b0_s42/train.json` (training history), `test_metrics.json`, `bundle.json`, `benchmark.json` (response time), `heatmap_check.json`, `error_analysis.json`.

### Error analysis (PB-11)

Tune part, 366 images, script `scripts/error_analysis.py`. The test part was not used.

- 76 images have a wrong grade, 62 of them are wrong by one grade.
- **The shape of the photo gives a hint about the grade.** Among 136 photos with a full circle 98% have grade 0. Among 228 photos with the top and bottom cut off only 21% have grade 0. A simple model that sees only the size and the black background gets QWK 0.591.
- The CNN is better than this hint. On the cut photos alone it has QWK 0.821 and AUROC 0.929 for grade 2 or higher. But the specificity there is 0.759, on the whole tune part it is 0.908. The healthy full-circle photos make the total result look better.
- With the same round mask on all photos QWK falls from 0.900 to 0.835 and 16% of the answers change. The mask also hides a part of the retina, so this fall is not only the effect of the border.

Conclusion: the dataset has a shortcut and the model probably uses it in part. The next model is trained with one mask for all photos (PB-29), and results are also reported for cut photos separately.

### Known problems

- Grade 4 is recognised in 5 of 29 images, grade 1 in 15 of 37. The rare classes need work (PB-12).
- In 37% of the tune images the strongest Grad-CAM point is on the black background, for predicted grade 2 in 90%. The model may use the photo border instead of the retina (risk R14, PB-29).
- The demo photo `demo/proliferative_retinopathy.jpg` gets grade 1 instead of 4.
- 37 of 131 duplicate groups have different labels for the same picture, so the labels contain noise.
- There is no external test yet and no patient identifiers, so the internal result may be too optimistic.

## Diabetes risk model (PB-32)

28 December 2026. Logistic regression, trained on NHANES 2017 to March 2020 (5,944 people), tested once on NHANES 2021-2023 (4,614 people). Protocol: [risk-protocol.md](../risk-protocol.md), fixed before training. The target is HbA1c of 5.7% or more in people without diagnosed diabetes. File: `risk_metrics.json`.

| Metric | Result | 95% interval |
|---|---|---|
| AUROC | 0.731 | 0.717-0.746 |
| AUROC with age only | 0.687 | difference 0.033-0.054 |
| Sensitivity / specificity | 0.861 / 0.473 | 0.843-0.880 / 0.455-0.490 |
| People sent to a blood test | 63% | - |

- The target (0.70 and better than age only) is reached, but the gain over age is small.
- Gradient boosting was worse in cross-validation (0.703 and 0.735), so the simple model stays.
- From 60 years the model sends 98% of people to a blood test, so there it almost does not help. From 20 to 39 years it finds only 32% of the cases.
- The probabilities are too high: in the highest group the model says 70%, the real share is 58%.
- All data is from the USA.

## Retina check (PB-39)

Features of EfficientNet-B0 (ImageNet) are compared with the mean of retina photos. 1,000 of 1,000 held-out APTOS photos were accepted (lowest score 0.641), 198 of 198 other pictures were rejected (highest 0.394), threshold 0.5. File: `retina_check.json`. Other cameras and photos of the front of the eye were not tested. The check does not look at the quality of the photo.

## Reading of lab sheets (PB-38)

30 new invented sheets, each drawn as a photo in four levels of quality, 202 numbers in each level. File: `reading_drawn.json`.

| Photos | Refused as blurred | Numbers right | Left empty | Wrong |
|---|---|---|---|---|
| Easy | 0 of 30 | 199 | 3 | 0 |
| Normal | 1 of 30 | 189 | 13 | 0 |
| Soft focus | 13 of 30 | 113 | 89 | 0 |
| Hard | 28 of 30 | 0 | 202 | 0 |

- **These are drawn photos, not real ones.** I made both the sheets and the rules, so real sheets can be harder. The test with 30 printed sheets and a phone is PB-40.
- The set before this one had one wrong number: cholesterol 8.68 was read as 8.0. After that a number must be a whole word, and the result was measured again on new sheets. A zero in the table does not mean that errors are impossible.
- Blood pressure monitors: 40 drawn displays. A loose rule gave 11 right, 9 wrong and 20 empty, a strict rule gave 7 right and 33 empty. So this function is not in the system. File: `monitor_reading.json`.
