# v0.2 prior report

[← All results](../README.md)

Generated 2026-12-06 11:43, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 6510 quantities: max R-hat 1.0032, min ESS_bulk 1727, min ESS_tail 1986.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -4.022 | 0.04123 | 1.654 | 1.457 | -7.173 | -3.693 | -2.019 | 1727 | 2294 | 178.8 | 0.9995 |
| alpha_hurdle | -3.018 | 0.01449 | 0.993 | 1.006 | -4.639 | -3.022 | -1.399 | 4730 | 2853 | 489.7 | 1.001 |
| beta_hurdle[1] | 3.001 | 0.04034 | 2.882 | 2.926 | -1.762 | 3.007 | 7.713 | 5123 | 2938 | 530.4 | 1 |
| alpha_amount | -0.9846 | 0.01465 | 1.033 | 1.034 | -2.692 | -0.965 | 0.7003 | 4990 | 2981 | 516.7 | 1 |
| beta_amount[1] | 1.002 | 0.00374 | 0.2473 | 0.2468 | 0.5956 | 1.001 | 1.407 | 4422 | 2547 | 457.8 | 1 |
| sigma | 0.6664 | 0.01066 | 0.7072 | 0.4654 | 0.03151 | 0.4371 | 2.099 | 3142 | 1986 | 325.4 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 5 mm/h.

2168 forecasts: 277 wet hours (>= 0.1 mm), 24 heavy-rain hours (> 5 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.132 | 0.0944 | -0.188 | 0.153 |
| CRPS (mm) | 0.246 | 0.347 | 0.22 | -0.414 | 0.105 |
| Heavy-rain CRPS, > 5 mm (mm) | 0.053 | 0.108 | 0.0556 | -1.04 | -0.0491 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
