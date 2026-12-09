# v0.7 prior report

[← All results](../README.md)

Generated 2026-12-08 22:52, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 6512 quantities: max R-hat 1.0033, min ESS_bulk 1587, min ESS_tail 1364.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -5.049 | 0.0482 | 1.89 | 1.81 | -8.573 | -4.747 | -2.518 | 1587 | 2329 | 156.4 | 1 |
| alpha_hurdle | -2.997 | 0.01247 | 1.017 | 1.011 | -4.676 | -3.002 | -1.317 | 6833 | 2737 | 673.5 | 1.001 |
| beta_hurdle[1] | 3.051 | 0.03773 | 2.99 | 2.888 | -1.898 | 3.077 | 7.978 | 6368 | 3251 | 627.7 | 1 |
| beta_hurdle[2] | 1.023 | 0.01355 | 1.024 | 1.015 | -0.6726 | 1.023 | 2.692 | 5824 | 2950 | 574 | 1.001 |
| alpha_amount | 0.001086 | 0.01217 | 1.008 | 1.036 | -1.659 | 0.001348 | 1.667 | 6981 | 3002 | 688 | 1.001 |
| beta_amount[1] | 0.4981 | 0.006596 | 0.5083 | 0.5234 | -0.3429 | 0.5019 | 1.321 | 6014 | 3207 | 592.8 | 1.002 |
| beta_amount[2] | 0.2463 | 0.003272 | 0.2537 | 0.2545 | -0.1758 | 0.2499 | 0.6616 | 6110 | 2782 | 602.2 | 1.001 |
| sigma | 0.6567 | 0.008317 | 0.627 | 0.4688 | 0.03401 | 0.4622 | 1.946 | 3498 | 1364 | 344.8 | 0.9996 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2168 forecasts: 277 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.132 | 0.09 | -0.188 | 0.192 |
| CRPS (mm) | 0.246 | 0.347 | 0.237 | -0.414 | 0.0366 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0336 | 0.0679 | 0.0587 | -1.02 | -0.746 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
