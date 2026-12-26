# Evaluation protocol for the first baseline

Version 1.0, 26 December 2026. Fixed before the first training run. It narrows `verification-plan.md` to what is run in PA2. Any later change must be added to the "Deviations" section, not edited silently.

| Item | Fixed value |
|---|---|
| Data | APTOS 2019, `train.csv` + `train_images` (labelled part only). The Kaggle test images have no public labels and are not used |
| External data | IDRiD and Messidor-2 are not opened in this stage |
| Preprocessing | `crop-pad-resize-1`: crop the black border, pad to a square, resize to 384 x 384, ImageNet normalisation. The service uses the same function |
| Duplicates | Same SHA-256, or 256-bit perceptual hash distance <= 4, form one group |
| Split | 10 stratified group folds, seed 42: 7 train, 1 tune, 1 calibration, 1 test. A group is never cut. The list is in `configs/aptos_split.csv` |
| Naive baseline | Class frequencies of the train part for every image |
| Model | EfficientNet-B0, ImageNet weights, 5 outputs, cross-entropy without class weights |
| Training | AdamW, lr 1e-4, weight decay 1e-4, batch 16, up to 30 epochs, early stopping on tune QWK, patience 5, seed 42 |
| Augmentation (train only) | Horizontal and vertical flips, rotation up to 180 degrees, brightness and contrast +-20% |
| Comparison model | ResNet50 with the same split and settings |
| Calibration | One temperature, minimum NLL on the calibration part |
| Threshold for DR >= 2 | Score = p2+p3+p4. On the calibration part: specificity >= 0.90, then best sensitivity |
| Primary metric | QWK on the test part, target >= 0.85 |
| Secondary metrics | Macro-F1, confusion matrix, AUROC, AUPRC, sensitivity, specificity, NLL, Brier, ECE (15 bins) |
| Uncertainty | 95% percentile bootstrap, 2,000 resamples of duplicate groups |
| Test part | Used once per model after training, temperature and threshold are finished |

## Known limits

- APTOS has no patient identifiers, so the split is not guaranteed to be patient-level. The result may be too optimistic.
- One seed per model in this stage. The verification plan asks for seeds 42, 43 and 44 later.
- Labels come from one public source and contain noise.

## Deviations

None for the first baseline.

## Additions

- 26 December 2026, after the first baseline and before any new training: the main metrics are also reported separately for photos with the top and bottom cut off. Reason: the photo shape is linked with the grade (see `results/README.md`). The split, the main metric and the target are not changed.
