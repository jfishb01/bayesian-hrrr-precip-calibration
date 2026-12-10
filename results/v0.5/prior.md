# v0.5 prior report

[← All results](../README.md)

Generated 2026-12-10 10:25, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31.

## Fit diagnostics

Across all 7 parameters and lp__: max R-hat 1.0016, min ESS_bulk 1934, min ESS_tail 2416.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -4.894 | 0.0417 | 1.809 | 1.692 | -8.247 | -4.614 | -2.519 | 1934 | 2416 | 145.2 | 1.001 |
| alpha_hurdle | -2.991 | 0.01173 | 1 | 1.022 | -4.664 | -2.986 | -1.348 | 7376 | 3153 | 553.7 | 1.001 |
| beta_hurdle[1] | 2.954 | 0.03592 | 2.95 | 2.898 | -1.827 | 2.961 | 7.872 | 6856 | 2777 | 514.7 | 1.001 |
| beta_hurdle[2] | 0.9743 | 0.01268 | 1.006 | 1.021 | -0.7058 | 0.9835 | 2.607 | 6346 | 2815 | 476.4 | 1.002 |
| alpha_amount | -0.983 | 0.01131 | 0.9917 | 1.013 | -2.652 | -0.9815 | 0.6418 | 7765 | 3185 | 582.9 | 1 |
| beta_amount[1] | 0.9984 | 0.002996 | 0.2489 | 0.2421 | 0.5809 | 1.003 | 1.404 | 7003 | 2945 | 525.7 | 1 |
| beta_amount[2] | 0.2496 | 0.001244 | 0.09598 | 0.09788 | 0.09173 | 0.2497 | 0.4058 | 6093 | 3387 | 457.4 | 1.002 |
| sigma | 0.6798 | 0.008809 | 0.6668 | 0.4888 | 0.03729 | 0.4844 | 2.062 | 5157 | 2434 | 387.2 | 1.001 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

6526 forecasts: 705 wet hours (>= 0.1 mm), 27 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.0964 | 0.11 | 0.0779 | -0.143 | 0.192 |
| CRPS (mm) | 0.194 | 0.296 | 0.231 | -0.524 | -0.186 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0141 | 0.0361 | 0.0676 | -1.56 | -3.81 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 19.9 |  |
| Raw HRRR | 26.7 | 26.7 |
| Model | 29.5 (1.79-1.56e+03) | 4.32e+09 |
| Climatology |  | 19.9 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
