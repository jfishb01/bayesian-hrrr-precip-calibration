# v0.8 validation report

[← All results](../README.md)

Generated 2026-12-10 09:19, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 5 parameters and lp__: max R-hat 1.0018, min ESS_bulk 1761, min ESS_tail 2325.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -2898 | 0.04037 | 1.654 | 1.44 | -2901 | -2898 | -2896 | 1761 | 2356 | 6.886 | 1.001 |
| alpha | -1.91 | 0.00161 | 0.08199 | 0.08118 | -2.04 | -1.91 | -1.777 | 2592 | 2521 | 10.14 | 1.001 |
| beta[1] | 0.8684 | 0.0008517 | 0.04441 | 0.04415 | 0.7974 | 0.8674 | 0.9416 | 2731 | 2460 | 10.68 | 1.002 |
| beta[2] | 0.6881 | 0.0007493 | 0.03978 | 0.03914 | 0.6225 | 0.6877 | 0.7544 | 2857 | 2325 | 11.17 | 1.001 |
| spread | 1.93 | 0.001652 | 0.08437 | 0.08287 | 1.798 | 1.925 | 2.077 | 2630 | 2352 | 10.29 | 1.001 |
| shift | 0.2729 | 0.001347 | 0.06393 | 0.06233 | 0.1792 | 0.2674 | 0.3862 | 2261 | 2467 | 8.842 | 1.002 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.0935 | -0.179 | 0.161 |
| CRPS (mm) | 0.244 | 0.345 | 0.214 | -0.413 | 0.123 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0325 | -1.02 | 0.0233 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 22.2 (15-35) | 58 |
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
