# v0.6 validation report

[← All results](../README.md)

Generated 2026-12-08 20:54, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 6512 quantities: max R-hat 1.0031, min ESS_bulk 2017, min ESS_tail 2000.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -781.3 | 0.04279 | 1.897 | 1.76 | -784.8 | -781 | -778.8 | 2017 | 2731 | 164.3 | 0.9999 |
| alpha_hurdle | -2.819 | 0.00145 | 0.0995 | 0.09814 | -2.984 | -2.818 | -2.659 | 4772 | 3389 | 388.7 | 1 |
| beta_hurdle[1] | 1.69 | 0.002544 | 0.1738 | 0.1729 | 1.412 | 1.688 | 1.975 | 4708 | 2968 | 383.5 | 1.002 |
| beta_hurdle[2] | 0.6313 | 0.001221 | 0.08492 | 0.08423 | 0.4953 | 0.6307 | 0.7722 | 4862 | 3203 | 396 | 1 |
| alpha_amount | 0.138 | 0.001101 | 0.07036 | 0.06991 | 0.02058 | 0.1387 | 0.2523 | 4098 | 3085 | 333.8 | 1.001 |
| beta_amount[1] | 0.2888 | 0.001024 | 0.06633 | 0.06674 | 0.1819 | 0.2877 | 0.3979 | 4204 | 3354 | 342.4 | 0.9995 |
| beta_amount[2] | 0.2762 | 0.0006965 | 0.04698 | 0.04623 | 0.1986 | 0.2758 | 0.3537 | 4575 | 2982 | 372.6 | 1.001 |
| sigma | 0.7501 | 0.0005218 | 0.0375 | 0.03757 | 0.6918 | 0.7488 | 0.8141 | 5237 | 3034 | 426.5 | 1.002 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

686 forecasts: 115 wet hours (>= 0.1 mm), 5 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.141 | 0.121 | 0.101 | 0.143 | 0.284 |
| CRPS (mm) | 0.327 | 0.546 | 0.258 | -0.669 | 0.213 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0299 | 0.148 | 0.0318 | -3.95 | -0.0656 |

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
