# v0.2 validation report

[← All results](../README.md)

Generated 2026-12-10 09:05, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 5 parameters and lp__: max R-hat 1.0054, min ESS_bulk 2107, min ESS_tail 2741.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -3241 | 0.0343 | 1.542 | 1.389 | -3244 | -3240 | -3239 | 2107 | 2741 | 129.9 | 1.002 |
| alpha_hurdle | -2.485 | 0.0007566 | 0.0478 | 0.04772 | -2.565 | -2.484 | -2.408 | 4008 | 2879 | 247.1 | 1.001 |
| beta_hurdle[1] | 2.289 | 0.001719 | 0.1082 | 0.1088 | 2.114 | 2.289 | 2.473 | 3968 | 3078 | 244.6 | 1.005 |
| alpha_amount | -0.4737 | 0.001156 | 0.06838 | 0.0685 | -0.5867 | -0.4731 | -0.3606 | 3542 | 3130 | 218.4 | 1.001 |
| beta_amount[1] | 0.4634 | 0.001343 | 0.08277 | 0.08245 | 0.3269 | 0.4632 | 0.6 | 3800 | 3353 | 234.3 | 1.004 |
| sigma | 1.54 | 0.000629 | 0.04137 | 0.04034 | 1.473 | 1.539 | 1.61 | 4419 | 2947 | 272.4 | 1.001 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.0962 | -0.179 | 0.137 |
| CRPS (mm) | 0.244 | 0.345 | 0.215 | -0.413 | 0.121 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0326 | -1.02 | 0.0204 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 67.4 (28.7-239) | 1.67e+03 |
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
