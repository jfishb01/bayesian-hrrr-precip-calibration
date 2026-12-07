# v0.2 prior report

[← All results](../README.md)

Generated 2026-12-07 14:48, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 6510 quantities: max R-hat 1.0032, min ESS_bulk 1727, min ESS_tail 1986.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -4.022 | 0.04123 | 1.654 | 1.457 | -7.173 | -3.693 | -2.019 | 1727 | 2294 | 174.7 | 0.9995 |
| alpha_hurdle | -3.018 | 0.01449 | 0.993 | 1.006 | -4.639 | -3.022 | -1.399 | 4730 | 2853 | 478.5 | 1.001 |
| beta_hurdle[1] | 3.001 | 0.04034 | 2.882 | 2.926 | -1.762 | 3.007 | 7.713 | 5123 | 2938 | 518.2 | 1 |
| alpha_amount | -0.9846 | 0.01465 | 1.033 | 1.034 | -2.692 | -0.965 | 0.7003 | 4990 | 2981 | 504.8 | 1 |
| beta_amount[1] | 1.002 | 0.00374 | 0.2473 | 0.2468 | 0.5956 | 1.001 | 1.407 | 4422 | 2547 | 447.3 | 1 |
| sigma | 0.6664 | 0.01066 | 0.7072 | 0.4654 | 0.03151 | 0.4371 | 2.099 | 3142 | 1986 | 317.9 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2168 forecasts: 277 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.132 | 0.0944 | -0.188 | 0.153 |
| CRPS (mm) | 0.246 | 0.347 | 0.22 | -0.414 | 0.105 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0336 | 0.0679 | 0.0377 | -1.02 | -0.121 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
