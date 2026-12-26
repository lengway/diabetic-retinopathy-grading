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

Files: `efficientnet_b0_s42/train.json` (training history), `test_metrics.json`, `bundle.json`, `benchmark.json` (response time), `heatmap_check.json`.

## Known problems

- Grade 4 is recognised in 5 of 29 images, grade 1 in 15 of 37. The rare classes need work (PB-12).
- In 37% of the tune images the strongest Grad-CAM point is on the black background, for predicted grade 2 in 90%. The model may use the photo border instead of the retina (risk R14, PB-29).
- The demo photo `demo/proliferative_retinopathy.jpg` gets grade 1 instead of 4.
- 37 of 131 duplicate groups have different labels for the same picture, so the labels contain noise.
- There is no external test yet and no patient identifiers, so the internal result may be too optimistic.
