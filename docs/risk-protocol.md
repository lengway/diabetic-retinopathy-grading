# Test protocol for the diabetes risk model

Version 1.0, 28 December 2026. Written before the first training run. Later changes go to the "Deviations" section.

## Question

Does an adult without diagnosed diabetes probably have raised blood sugar now? The answer is a reason for a blood test. It is not a diagnosis, and it does not predict the future: the data has one visit per person.

| Item | Fixed value |
|---|---|
| Data | CDC NHANES, public domain. Train: 2017 to March 2020. Test: August 2021 to August 2023 |
| People | Age 20 or more, not pregnant, answer "no" or "borderline" to "diagnosed with diabetes", HbA1c measured, all inputs known |
| Main target | HbA1c 5.7% or more (prediabetes or diabetes) |
| Second check | The same score against HbA1c 6.5% or more |
| Inputs | Age (80 means 80 or more), sex, BMI, waist, systolic and diastolic pressure (mean of up to three readings), blood pressure medicine, current smoking |
| Never used as inputs | HbA1c, glucose, answers about diabetes, race |
| Not available | Family history: the question is not in the 2021-2023 data |
| Main model | Logistic regression, standardised inputs, C = 1 |
| Comparison | Gradient boosting (scikit-learn defaults, seed 42). It is chosen only if its AUROC in 5-fold cross-validation on the train part is better by more than 0.02 |
| Simple baseline | Logistic regression with age only |
| Threshold | From cross-validation predictions on the train part: the highest threshold with sensitivity of 0.80 or more |
| Main metric | AUROC on the test part. Target: 0.70 or more, and better than age only |
| Other metrics | Sensitivity, specificity, share of people sent to a blood test, Brier score, calibration in ten groups |
| Uncertainty | 95% bootstrap interval, 2,000 resamples, seed 42. For the comparison with age only the same resamples are used |
| Groups | Sex, age (20-39, 40-59, 60+), Asian participants |
| Test part | Used once, after the model and the threshold are fixed |

## Known limits

- All data is from the USA. The quality for people in Kazakhstan is not known.
- The main numbers do not use the survey weights, so they describe the participants and not the whole population. A weighted AUROC is reported too.
- HbA1c alone can miss diabetes or be wrong with anaemia.
- People with missing measurements are removed, this can change the result.

## Deviations

None yet.
