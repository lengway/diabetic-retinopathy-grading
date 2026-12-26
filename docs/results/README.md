# First baseline results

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

## Error analysis (PB-11)

Tune part, 366 images, script `scripts/error_analysis.py`. The test part was not used.

- 76 images have a wrong grade, 62 of them are wrong by one grade.
- **The shape of the photo gives a hint about the grade.** Among 136 photos with a full circle 98% have grade 0. Among 228 photos with the top and bottom cut off only 21% have grade 0. A simple model that sees only the size and the black background gets QWK 0.591.
- The CNN is better than this hint. On the cut photos alone it has QWK 0.821 and AUROC 0.929 for grade 2 or higher. But the specificity there is 0.759, on the whole tune part it is 0.908. The healthy full-circle photos make the total result look better.
- With the same round mask on all photos QWK falls from 0.900 to 0.835 and 16% of the answers change. The mask also hides a part of the retina, so this fall is not only the effect of the border.

Conclusion: the dataset has a shortcut and the model probably uses it in part. The next model is trained with one mask for all photos (PB-29), and results are also reported for cut photos separately.

## Known problems

- Grade 4 is recognised in 5 of 29 images, grade 1 in 15 of 37. The rare classes need work (PB-12).
- In 37% of the tune images the strongest Grad-CAM point is on the black background, for predicted grade 2 in 90%. The model may use the photo border instead of the retina (risk R14, PB-29).
- The demo photo `demo/proliferative_retinopathy.jpg` gets grade 1 instead of 4.
- 37 of 131 duplicate groups have different labels for the same picture, so the labels contain noise.
- There is no external test yet and no patient identifiers, so the internal result may be too optimistic.
