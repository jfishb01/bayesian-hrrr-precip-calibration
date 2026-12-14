# v0.3 validation report

[← All results](../README.md)

Generated 2026-12-10 09:07, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 8 parameters and lp__: max R-hat 1.0009, min ESS_bulk 2065, min ESS_tail 2809.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -3095 | 0.04307 | 1.956 | 1.827 | -3099 | -3095 | -3092 | 2065 | 2809 | 70.8 | 1.001 |
| alpha_hurdle | -2.685 | 0.0008239 | 0.05591 | 0.05644 | -2.779 | -2.684 | -2.596 | 4687 | 3362 | 160.7 | 1 |
| beta_hurdle[1] | 1.756 | 0.00134 | 0.103 | 0.1039 | 1.586 | 1.756 | 1.927 | 5919 | 3112 | 202.9 | 1 |
| beta_hurdle[2] | 0.7807 | 0.0007059 | 0.04752 | 0.04715 | 0.7041 | 0.7813 | 0.8577 | 4588 | 3109 | 157.3 | 0.9999 |
| alpha_amount | -0.578 | 0.00123 | 0.07694 | 0.07586 | -0.7032 | -0.5773 | -0.4528 | 3966 | 3128 | 136 | 1 |
| beta_amount[1] | 0.4368 | 0.001309 | 0.09056 | 0.08797 | 0.2898 | 0.4365 | 0.5855 | 4841 | 3364 | 166 | 0.9997 |
| beta_amount[2] | 0.1465 | 0.0008167 | 0.05357 | 0.05256 | 0.06084 | 0.1463 | 0.2355 | 4328 | 3298 | 148.4 | 1.001 |
| alpha_spread | 0.4032 | 0.0005094 | 0.03191 | 0.03162 | 0.3525 | 0.4021 | 0.4566 | 3961 | 3163 | 135.8 | 0.9997 |
| beta_spread | 0.0544 | 0.0006478 | 0.03979 | 0.04099 | -0.01006 | 0.05326 | 0.1204 | 3830 | 3190 | 131.3 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.0916 | -0.179 | 0.178 |
| CRPS (mm) | 0.244 | 0.345 | 0.209 | -0.413 | 0.146 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0347 | -1.02 | -0.0424 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 92.2 (34.2-429) | 7.96e+03 |
| Climatology |  | 19.9 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_validation.png)

## Reliability

![Reliability](images/reliability_validation.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_validation.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_validation.png)

## Parameter posteriors

![Parameter posteriors](images/parameter_posteriors_validation.png)
