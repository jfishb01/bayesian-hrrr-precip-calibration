# v0.7 validation report

[← All results](../README.md)

Generated 2026-12-08 23:18, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 7 parameters and lp__: max R-hat 1.0022, min ESS_bulk 1874, min ESS_tail 2670.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -776.4 | 0.0437 | 1.919 | 1.777 | -780.1 | -776.1 | -773.9 | 1874 | 2670 | 232.5 | 1.001 |
| alpha_hurdle | -2.821 | 0.001585 | 0.09972 | 0.09912 | -2.989 | -2.82 | -2.658 | 3989 | 2920 | 495 | 1 |
| beta_hurdle[1] | 1.689 | 0.002795 | 0.1747 | 0.1711 | 1.411 | 1.685 | 1.988 | 3927 | 3345 | 487.3 | 1 |
| beta_hurdle[2] | 0.6336 | 0.001368 | 0.08558 | 0.08482 | 0.4925 | 0.6347 | 0.7729 | 3928 | 2851 | 487.5 | 1.002 |
| alpha_amount | 0.1597 | 0.001174 | 0.07101 | 0.07044 | 0.04046 | 0.1615 | 0.2737 | 3671 | 3214 | 455.6 | 1.002 |
| beta_amount[1] | 0.2342 | 0.001174 | 0.06902 | 0.06769 | 0.119 | 0.2347 | 0.3469 | 3437 | 3184 | 426.4 | 1.001 |
| beta_amount[2] | 0.2917 | 0.000865 | 0.05191 | 0.05191 | 0.209 | 0.2915 | 0.3787 | 3625 | 3009 | 449.8 | 1.001 |
| sigma | 0.7505 | 0.000581 | 0.03829 | 0.03906 | 0.6905 | 0.7482 | 0.8182 | 4580 | 3112 | 568.3 | 1.001 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

686 forecasts: 115 wet hours (>= 0.1 mm), 5 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.141 | 0.121 | 0.101 | 0.143 | 0.284 |
| CRPS (mm) | 0.327 | 0.546 | 0.255 | -0.669 | 0.22 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0299 | 0.148 | 0.0311 | -3.95 | -0.0429 |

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
