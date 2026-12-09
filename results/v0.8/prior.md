# v0.8 prior report

[← All results](../README.md)

Generated 2026-12-08 23:21, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 5 parameters and lp__: max R-hat 1.0011, min ESS_bulk 2196, min ESS_tail 2895.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -4.3 | 0.03397 | 1.583 | 1.433 | -7.303 | -3.987 | -2.369 | 2196 | 2895 | 372.3 | 1.001 |
| alpha | -0.9733 | 0.01439 | 0.9843 | 0.9838 | -2.609 | -0.9749 | 0.6553 | 4692 | 3190 | 795.2 | 0.9999 |
| beta[1] | 1.002 | 0.00699 | 0.5187 | 0.5153 | 0.1428 | 1.013 | 1.841 | 5534 | 3405 | 937.9 | 1.001 |
| beta[2] | 0.5037 | 0.007117 | 0.4988 | 0.493 | -0.3194 | 0.5092 | 1.324 | 4921 | 3299 | 834.1 | 1.001 |
| spread | 1.587 | 0.03036 | 1.813 | 0.8817 | 0.2079 | 1.031 | 4.926 | 5066 | 3186 | 858.6 | 0.9995 |
| shift | 0.5872 | 0.01262 | 0.7606 | 0.3112 | 0.07122 | 0.3573 | 1.874 | 5187 | 3000 | 879.1 | 0.9997 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2168 forecasts: 277 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.132 | 0.132 | -0.188 | -0.183 |
| CRPS (mm) | 0.246 | 0.347 | 0.389 | -0.414 | -0.583 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0336 | 0.0679 | 0.169 | -1.02 | -4.04 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
