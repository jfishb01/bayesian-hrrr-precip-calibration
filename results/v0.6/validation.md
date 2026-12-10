# v0.6 validation report

[← All results](../README.md)

Generated 2026-12-10 09:12, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 7 parameters and lp__: max R-hat 1.0042, min ESS_bulk 2096, min ESS_tail 2548.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -2045 | 0.04217 | 1.891 | 1.763 | -2048 | -2045 | -2042 | 2096 | 2548 | 101.5 | 1.001 |
| alpha_hurdle | -3.083 | 0.001076 | 0.06506 | 0.06371 | -3.191 | -3.083 | -2.976 | 3727 | 2794 | 180.5 | 1.001 |
| beta_hurdle[1] | 1.682 | 0.001536 | 0.1009 | 0.09986 | 1.514 | 1.683 | 1.849 | 4319 | 3197 | 209.2 | 1.001 |
| beta_hurdle[2] | 0.7353 | 0.0008448 | 0.0537 | 0.05345 | 0.6481 | 0.7354 | 0.8237 | 4053 | 3272 | 196.3 | 1 |
| alpha_amount | 0.3226 | 0.000954 | 0.0519 | 0.05154 | 0.2398 | 0.3219 | 0.4122 | 2981 | 2718 | 144.4 | 1 |
| beta_amount[1] | 0.1423 | 0.0008106 | 0.05098 | 0.04903 | 0.05946 | 0.1421 | 0.2272 | 3971 | 2942 | 192.4 | 1.001 |
| beta_amount[2] | 0.173 | 0.0005981 | 0.03706 | 0.03791 | 0.1134 | 0.1726 | 0.2342 | 3874 | 3273 | 187.7 | 1 |
| sigma | 0.7933 | 0.0003584 | 0.02525 | 0.0248 | 0.752 | 0.7928 | 0.8352 | 4999 | 2926 | 242.1 | 1.004 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.095 | -0.179 | 0.148 |
| CRPS (mm) | 0.244 | 0.345 | 0.207 | -0.413 | 0.152 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0319 | -1.02 | 0.0422 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 17.5 (11.1-34.1) | 100 |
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
