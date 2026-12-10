# v0.1 validation report

[← All results](../README.md)

Generated 2026-12-10 09:03, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 7 parameters and lp__: max R-hat 1.0034, min ESS_bulk 1865, min ESS_tail 2560.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -3097 | 0.04493 | 1.92 | 1.77 | -3100 | -3097 | -3094 | 1865 | 2560 | 94.67 | 1.001 |
| alpha_hurdle | -2.684 | 0.000895 | 0.05629 | 0.0555 | -2.778 | -2.684 | -2.591 | 4006 | 3211 | 203.4 | 1.001 |
| beta_hurdle[1] | 1.756 | 0.001486 | 0.1063 | 0.1047 | 1.583 | 1.756 | 1.93 | 5164 | 2675 | 262.2 | 1.002 |
| beta_hurdle[2] | 0.7797 | 0.0007298 | 0.04842 | 0.04892 | 0.6996 | 0.7785 | 0.8598 | 4411 | 3060 | 223.9 | 1.001 |
| alpha_amount | -0.5726 | 0.001265 | 0.07981 | 0.07942 | -0.7043 | -0.5718 | -0.4414 | 3935 | 3149 | 199.8 | 1.001 |
| beta_amount[1] | 0.4107 | 0.001191 | 0.08578 | 0.08565 | 0.2712 | 0.4122 | 0.5531 | 5242 | 3067 | 266.1 | 1.003 |
| beta_amount[2] | 0.1487 | 0.0008455 | 0.05452 | 0.05518 | 0.05947 | 0.1496 | 0.2373 | 4178 | 3114 | 212.1 | 1 |
| sigma | 1.537 | 0.0005222 | 0.04124 | 0.04107 | 1.47 | 1.536 | 1.608 | 6418 | 3141 | 325.8 | 1.001 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.0919 | -0.179 | 0.176 |
| CRPS (mm) | 0.244 | 0.345 | 0.207 | -0.413 | 0.153 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0328 | -1.02 | 0.0139 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 73.1 (30.3-269) | 1.77e+03 |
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
