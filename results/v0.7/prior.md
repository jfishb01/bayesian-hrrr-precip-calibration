# v0.7 prior report

[← All results](../README.md)

Generated 2026-12-10 10:29, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31.

## Fit diagnostics

Across all 7 parameters and lp__: max R-hat 1.0015, min ESS_bulk 1756, min ESS_tail 2575.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -4.956 | 0.04542 | 1.9 | 1.708 | -8.504 | -4.626 | -2.511 | 1756 | 2575 | 127.8 | 1.002 |
| alpha_hurdle | -2.999 | 0.01303 | 1.007 | 0.9958 | -4.685 | -3.002 | -1.345 | 6064 | 2883 | 441.2 | 1 |
| beta_hurdle[1] | 3.068 | 0.03678 | 3.013 | 3.036 | -1.87 | 3.058 | 7.981 | 6727 | 2964 | 489.4 | 1.001 |
| beta_hurdle[2] | 1.009 | 0.01282 | 0.9865 | 0.971 | -0.5878 | 1.007 | 2.637 | 6003 | 2982 | 436.8 | 0.9997 |
| alpha_amount | -0.007059 | 0.01203 | 1.012 | 1.016 | -1.614 | -0.02071 | 1.661 | 7160 | 2822 | 521 | 1.001 |
| beta_amount[1] | 0.4952 | 0.006253 | 0.5067 | 0.5007 | -0.3339 | 0.4987 | 1.313 | 6760 | 2868 | 491.9 | 1 |
| beta_amount[2] | 0.25 | 0.003011 | 0.2479 | 0.2477 | -0.1564 | 0.2483 | 0.6569 | 6871 | 3147 | 499.9 | 1.001 |
| sigma | 0.6748 | 0.009037 | 0.662 | 0.4674 | 0.04111 | 0.4752 | 1.986 | 5216 | 2735 | 379.5 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

6526 forecasts: 705 wet hours (>= 0.1 mm), 27 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.0964 | 0.11 | 0.0784 | -0.143 | 0.186 |
| CRPS (mm) | 0.194 | 0.296 | 2.79 | -0.524 | -13.3 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0141 | 0.0361 | 2.62 | -1.56 | -185 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 19.9 |  |
| Raw HRRR | 26.7 | 26.7 |
| Model | 26.2 (1.3-2.07e+03) | 1.32e+11 |
| Climatology |  | 19.9 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
