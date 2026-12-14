# v0.4 validation report

[← All results](../README.md)

Generated 2026-12-10 09:10, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 8 parameters and lp__: max R-hat 1.0009, min ESS_bulk 1882, min ESS_tail 2497.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -2862 | 0.04654 | 1.966 | 1.865 | -2865 | -2861 | -2859 | 1882 | 2497 | 57.94 | 1.001 |
| alpha_hurdle | -2.684 | 0.0009353 | 0.05678 | 0.05772 | -2.781 | -2.684 | -2.591 | 3682 | 3266 | 113.3 | 1 |
| beta_hurdle[1] | 1.758 | 0.001465 | 0.1041 | 0.1023 | 1.589 | 1.756 | 1.934 | 5069 | 3214 | 156 | 0.9999 |
| beta_hurdle[2] | 0.7799 | 0.0007685 | 0.0478 | 0.04874 | 0.703 | 0.7794 | 0.8597 | 3893 | 3108 | 119.8 | 1 |
| alpha_amount | -0.2558 | 0.0009805 | 0.05744 | 0.0592 | -0.3527 | -0.2552 | -0.1639 | 3447 | 2971 | 106.1 | 0.9996 |
| beta_amount[1] | 0.3522 | 0.001088 | 0.06871 | 0.07036 | 0.2419 | 0.3512 | 0.4674 | 4017 | 3085 | 123.6 | 1.001 |
| beta_amount[2] | 0.1382 | 0.0007016 | 0.04335 | 0.04299 | 0.06683 | 0.1385 | 0.2092 | 3821 | 3132 | 117.6 | 0.9996 |
| alpha_spread | 0.08098 | 0.0005488 | 0.03213 | 0.03219 | 0.02732 | 0.08133 | 0.1335 | 3477 | 3067 | 107 | 1 |
| beta_spread | 0.03651 | 0.0007212 | 0.04115 | 0.04018 | -0.02886 | 0.03595 | 0.104 | 3291 | 3033 | 101.3 | 1.001 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.092 | -0.179 | 0.175 |
| CRPS (mm) | 0.244 | 0.345 | 0.206 | -0.413 | 0.159 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0314 | -1.02 | 0.0548 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 33.1 (16.7-106) | 566 |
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
