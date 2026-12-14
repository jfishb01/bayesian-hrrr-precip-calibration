# v0.0 validation report

[← All results](../README.md)

Generated 2026-12-10 09:00, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 4 parameters and lp__: max R-hat 1.0014, min ESS_bulk 2271, min ESS_tail 2591.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1.106e+04 | 0.03019 | 1.44 | 1.234 | -1.107e+04 | -1.106e+04 | -1.106e+04 | 2271 | 3050 | 170.8 | 1.001 |
| alpha | -4.239 | 0.0002725 | 0.01677 | 0.01697 | -4.266 | -4.239 | -4.211 | 3795 | 2902 | 285.5 | 1.001 |
| beta[1] | 1.661 | 0.0009283 | 0.05275 | 0.05208 | 1.575 | 1.661 | 1.748 | 3249 | 2910 | 244.4 | 1.001 |
| beta[2] | 0.2947 | 0.000284 | 0.01725 | 0.01745 | 0.2661 | 0.295 | 0.3226 | 3738 | 2591 | 281.2 | 0.9999 |
| sigma | 1.318 | 0.0001925 | 0.01159 | 0.01165 | 1.299 | 1.318 | 1.337 | 3662 | 2908 | 275.5 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.0923 | -0.179 | 0.172 |
| CRPS (mm) | 0.244 | 0.345 | 0.234 | -0.413 | 0.0414 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0322 | -1.02 | 0.0318 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 27.2 (9.92-107) | 866 |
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
