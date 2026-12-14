# v0.0 prior report

[← All results](../README.md)

Generated 2026-12-10 10:14, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31.

## Fit diagnostics

Across all 4 parameters and lp__: max R-hat 1.0019, min ESS_bulk 1908, min ESS_tail 2101.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -3.045 | 0.03393 | 1.467 | 1.266 | -5.884 | -2.707 | -1.36 | 1908 | 2658 | 151.7 | 1.001 |
| alpha | -3.98 | 0.01591 | 0.9948 | 1.012 | -5.589 | -3.979 | -2.344 | 3954 | 3110 | 314.3 | 1.002 |
| beta[1] | 1.005 | 0.007708 | 0.4972 | 0.4774 | 0.2079 | 0.9983 | 1.828 | 4188 | 2990 | 332.9 | 1.001 |
| beta[2] | 0.2503 | 0.008271 | 0.5031 | 0.4872 | -0.5585 | 0.2397 | 1.085 | 3746 | 2986 | 297.8 | 1.002 |
| sigma | 1.01 | 0.01526 | 1.001 | 0.7063 | 0.05538 | 0.718 | 3.013 | 3481 | 2101 | 276.8 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

6526 forecasts: 705 wet hours (>= 0.1 mm), 27 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.0964 | 0.11 | 0.0824 | -0.143 | 0.145 |
| CRPS (mm) | 0.194 | 0.296 | 12.5 | -0.524 | -63.3 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0141 | 0.0361 | 12.3 | -1.56 | -876 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 19.9 |  |
| Raw HRRR | 26.7 | 26.7 |
| Model | 4.6 (0.0983-5.12e+03) | 1.12e+12 |
| Climatology |  | 19.9 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
