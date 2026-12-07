# v0.0 validation report

[← All results](../README.md)

Generated 2026-12-07 14:39, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 4341 quantities: max R-hat 1.0043, min ESS_bulk 2260, min ESS_tail 2676.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -3812 | 0.03017 | 1.393 | 1.208 | -3814 | -3811 | -3810 | 2260 | 2770 | 293.4 | 1.001 |
| alpha | -4.171 | 0.0005104 | 0.03145 | 0.03114 | -4.224 | -4.17 | -4.12 | 3909 | 2994 | 507.4 | 1.001 |
| beta[1] | 1.647 | 0.001456 | 0.08539 | 0.08531 | 1.507 | 1.647 | 1.785 | 3466 | 2808 | 449.9 | 1.001 |
| beta[2] | 0.3227 | 0.000523 | 0.03151 | 0.03168 | 0.2719 | 0.3226 | 0.3742 | 3652 | 3187 | 474 | 1 |
| sigma | 1.402 | 0.0003513 | 0.02118 | 0.02107 | 1.368 | 1.402 | 1.438 | 3666 | 2694 | 475.8 | 1.004 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

686 forecasts: 115 wet hours (>= 0.1 mm), 5 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.141 | 0.121 | 0.0995 | 0.143 | 0.295 |
| CRPS (mm) | 0.327 | 0.546 | 0.309 | -0.669 | 0.0565 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0299 | 0.148 | 0.0382 | -3.95 | -0.279 |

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
