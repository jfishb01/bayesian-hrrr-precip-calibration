# v0.8 prior report

[← All results](../README.md)

Generated 2026-12-10 10:31, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31.

## Fit diagnostics

Across all 5 parameters and lp__: max R-hat 1.0008, min ESS_bulk 2248, min ESS_tail 2946.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -4.351 | 0.033 | 1.565 | 1.421 | -7.273 | -4.013 | -2.462 | 2248 | 2946 | 124.6 | 1 |
| alpha | -0.9806 | 0.01503 | 1.009 | 0.9982 | -2.624 | -0.9944 | 0.6878 | 4636 | 3073 | 257 | 1.001 |
| beta[1] | 0.9899 | 0.006443 | 0.4915 | 0.4931 | 0.1807 | 0.9867 | 1.797 | 5873 | 3060 | 325.5 | 1 |
| beta[2] | 0.5031 | 0.006896 | 0.491 | 0.4976 | -0.314 | 0.5096 | 1.298 | 5060 | 3578 | 280.4 | 1.001 |
| spread | 1.733 | 0.03743 | 2.266 | 0.9339 | 0.1829 | 0.999 | 5.509 | 5376 | 3178 | 298 | 1 |
| shift | 0.5854 | 0.01141 | 0.6981 | 0.3283 | 0.0684 | 0.3659 | 1.827 | 5039 | 3306 | 279.3 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

6526 forecasts: 705 wet hours (>= 0.1 mm), 27 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.0964 | 0.11 | 0.125 | -0.143 | -0.295 |
| CRPS (mm) | 0.194 | 0.296 | 0.29 | -0.524 | -0.494 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0141 | 0.0361 | 0.0743 | -1.56 | -4.29 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 19.9 |  |
| Raw HRRR | 26.7 | 26.7 |
| Model | 51.3 (3.33-1.3e+03) | 9.48e+04 |
| Climatology |  | 19.9 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
