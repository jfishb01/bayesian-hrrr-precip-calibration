# v0.4 prior report

[← All results](../README.md)

Generated 2026-12-10 10:23, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31.

## Fit diagnostics

Across all 8 parameters and lp__: max R-hat 1.0045, min ESS_bulk 1725, min ESS_tail 2397.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -4.09 | 0.04881 | 2.061 | 1.903 | -7.968 | -3.734 | -1.382 | 1725 | 2526 | 89.55 | 1.003 |
| alpha_hurdle | -3.002 | 0.01242 | 1.032 | 1.013 | -4.711 | -3.013 | -1.295 | 6954 | 3062 | 360.9 | 1.001 |
| beta_hurdle[1] | 2.978 | 0.04141 | 3.061 | 3.048 | -2.071 | 3.017 | 8.008 | 5625 | 3011 | 291.9 | 1.001 |
| beta_hurdle[2] | 0.9908 | 0.01369 | 1.038 | 1.029 | -0.7175 | 0.9804 | 2.702 | 5893 | 2790 | 305.9 | 1.001 |
| alpha_amount | -0.9869 | 0.01151 | 0.9809 | 0.9796 | -2.609 | -0.9804 | 0.6216 | 7347 | 3130 | 381.3 | 1.002 |
| beta_amount[1] | 0.9998 | 0.002732 | 0.2473 | 0.2457 | 0.5922 | 1.003 | 1.411 | 8260 | 3063 | 428.7 | 1 |
| beta_amount[2] | 0.2485 | 0.001228 | 0.101 | 0.09564 | 0.0796 | 0.2496 | 0.4134 | 6869 | 2940 | 356.5 | 1.004 |
| alpha_spread | -0.008944 | 0.005661 | 0.4958 | 0.4932 | -0.8209 | -0.01417 | 0.7943 | 7898 | 2946 | 409.9 | 1.001 |
| beta_spread | 0.003431 | 0.002816 | 0.2566 | 0.2522 | -0.4138 | 0.0008539 | 0.4404 | 8294 | 2397 | 430.5 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

6526 forecasts: 705 wet hours (>= 0.1 mm), 27 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.0964 | 0.11 | 0.0777 | -0.143 | 0.194 |
| CRPS (mm) | 0.194 | 0.296 | 5.74e+09 | -0.524 | -2.95e+10 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0141 | 0.0361 | 5.74e+09 | -1.56 | -4.08e+11 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 19.9 |  |
| Raw HRRR | 26.7 | 26.7 |
| Model | 75.5 (3.76-2.88e+04) | 5.99e+20 |
| Climatology |  | 19.9 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
