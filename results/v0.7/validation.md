# v0.7 validation report

[← All results](../README.md)

Generated 2026-12-10 09:14, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 7 parameters and lp__: max R-hat 1.0022, min ESS_bulk 1870, min ESS_tail 2338.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -2038 | 0.04398 | 1.882 | 1.726 | -2042 | -2038 | -2036 | 1870 | 2338 | 81.35 | 1.001 |
| alpha_hurdle | -3.081 | 0.001092 | 0.06482 | 0.06535 | -3.186 | -3.082 | -2.975 | 3547 | 2767 | 154.3 | 1 |
| beta_hurdle[1] | 1.683 | 0.001657 | 0.1016 | 0.09972 | 1.518 | 1.681 | 1.855 | 3828 | 2590 | 166.5 | 1 |
| beta_hurdle[2] | 0.7333 | 0.0009154 | 0.05495 | 0.05506 | 0.6428 | 0.7333 | 0.8235 | 3641 | 3112 | 158.3 | 1.001 |
| alpha_amount | 0.3442 | 0.0009057 | 0.05108 | 0.04995 | 0.2594 | 0.3437 | 0.4288 | 3196 | 2964 | 139 | 1.001 |
| beta_amount[1] | 0.1115 | 0.0008221 | 0.05137 | 0.05087 | 0.02759 | 0.1117 | 0.1966 | 3935 | 2760 | 171.1 | 1 |
| beta_amount[2] | 0.1696 | 0.0006673 | 0.03897 | 0.03824 | 0.1051 | 0.1699 | 0.2344 | 3441 | 2700 | 149.7 | 0.9995 |
| sigma | 0.7934 | 0.0003685 | 0.02476 | 0.02504 | 0.7544 | 0.7928 | 0.8351 | 4547 | 2833 | 197.8 | 1.002 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.0949 | -0.179 | 0.149 |
| CRPS (mm) | 0.244 | 0.345 | 0.207 | -0.413 | 0.151 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.032 | -1.02 | 0.0375 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 17.1 (10.7-32.7) | 98.8 |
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
