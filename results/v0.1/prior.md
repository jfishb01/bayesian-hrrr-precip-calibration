# v0.1 prior report

[← All results](../README.md)

Generated 2026-12-07 14:47, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 6512 quantities: max R-hat 1.0039, min ESS_bulk 1888, min ESS_tail 1686.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -4.961 | 0.04454 | 1.92 | 1.763 | -8.498 | -4.603 | -2.523 | 1888 | 2633 | 182.8 | 1.001 |
| alpha_hurdle | -3.006 | 0.01298 | 1.003 | 1.028 | -4.65 | -3.005 | -1.352 | 5938 | 2324 | 575.1 | 1.001 |
| beta_hurdle[1] | 2.987 | 0.03915 | 2.931 | 2.964 | -1.768 | 2.942 | 7.771 | 5701 | 2989 | 552.1 | 1.001 |
| beta_hurdle[2] | 1.001 | 0.01277 | 0.9768 | 0.9552 | -0.5984 | 0.9931 | 2.594 | 5925 | 3069 | 573.8 | 1.001 |
| alpha_amount | -1.019 | 0.01252 | 1.036 | 1.035 | -2.75 | -1.017 | 0.6594 | 7146 | 2961 | 692.1 | 1 |
| beta_amount[1] | 0.9971 | 0.003441 | 0.2507 | 0.2496 | 0.5851 | 0.9964 | 1.411 | 5375 | 2870 | 520.6 | 1.003 |
| beta_amount[2] | 0.2503 | 0.001242 | 0.09838 | 0.09848 | 0.09184 | 0.2488 | 0.4139 | 6398 | 2806 | 619.6 | 1.002 |
| sigma | 0.6605 | 0.00895 | 0.6545 | 0.4702 | 0.03215 | 0.4637 | 1.986 | 3719 | 1686 | 360.2 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2168 forecasts: 277 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.132 | 0.09 | -0.188 | 0.193 |
| CRPS (mm) | 0.246 | 0.347 | 0.224 | -0.414 | 0.0888 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0336 | 0.0679 | 0.0483 | -1.02 | -0.437 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
