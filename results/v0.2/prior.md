# v0.2 prior report

[← All results](../README.md)

Generated 2026-12-10 10:18, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31.

## Fit diagnostics

Across all 5 parameters and lp__: max R-hat 1.0029, min ESS_bulk 1878, min ESS_tail 2158.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -4.015 | 0.03933 | 1.678 | 1.453 | -7.155 | -3.665 | -2.026 | 1878 | 2158 | 147.7 | 1 |
| alpha_hurdle | -3.008 | 0.01406 | 1.011 | 1.018 | -4.665 | -3.018 | -1.338 | 5209 | 2723 | 409.9 | 1 |
| beta_hurdle[1] | 2.956 | 0.04232 | 3.009 | 3.023 | -2.001 | 2.927 | 7.883 | 5092 | 2801 | 400.6 | 1.003 |
| alpha_amount | -0.9888 | 0.01555 | 1.029 | 1.026 | -2.656 | -0.983 | 0.6912 | 4415 | 2450 | 347.4 | 1.002 |
| beta_amount[1] | 0.9965 | 0.003519 | 0.2497 | 0.2546 | 0.5943 | 0.9919 | 1.406 | 5076 | 3034 | 399.4 | 1.002 |
| sigma | 0.6559 | 0.009257 | 0.6602 | 0.4631 | 0.0346 | 0.4562 | 1.959 | 3625 | 2170 | 285.2 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

6526 forecasts: 705 wet hours (>= 0.1 mm), 27 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.0964 | 0.11 | 0.0804 | -0.143 | 0.165 |
| CRPS (mm) | 0.194 | 0.296 | 0.188 | -0.524 | 0.0326 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0141 | 0.0361 | 0.023 | -1.56 | -0.636 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 19.9 |  |
| Raw HRRR | 26.7 | 26.7 |
| Model | 15.3 (1.02-811) | 3.09e+08 |
| Climatology |  | 19.9 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
