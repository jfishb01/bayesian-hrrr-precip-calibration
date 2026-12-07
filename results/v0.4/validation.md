# v0.4 validation report

[← All results](../README.md)

Generated 2026-12-07 15:41, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 8681 quantities: max R-hat 1.0030, min ESS_bulk 1985, min ESS_tail 2000.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1088 | 0.04541 | 1.988 | 1.854 | -1092 | -1088 | -1086 | 1985 | 2863 | 114.4 | 1.002 |
| alpha_hurdle | -2.411 | 0.0012 | 0.08392 | 0.08452 | -2.551 | -2.41 | -2.273 | 4934 | 3375 | 284.4 | 1 |
| beta_hurdle[1] | 1.612 | 0.002678 | 0.1791 | 0.1811 | 1.322 | 1.611 | 1.908 | 4515 | 3256 | 260.3 | 1.001 |
| beta_hurdle[2] | 0.6987 | 0.001085 | 0.07568 | 0.07786 | 0.5757 | 0.6973 | 0.8237 | 4883 | 3399 | 281.5 | 0.9999 |
| alpha_amount | -0.4206 | 0.001211 | 0.07962 | 0.08089 | -0.5555 | -0.4189 | -0.29 | 4322 | 2981 | 249.2 | 1.001 |
| beta_amount[1] | 0.562 | 0.001303 | 0.08732 | 0.08671 | 0.4172 | 0.5612 | 0.7032 | 4505 | 3268 | 259.7 | 1 |
| beta_amount[2] | 0.2287 | 0.000811 | 0.05288 | 0.05292 | 0.1442 | 0.2285 | 0.3162 | 4272 | 2707 | 246.3 | 1.002 |
| alpha_spread | 0.03927 | 0.0007333 | 0.04873 | 0.04899 | -0.03912 | 0.0379 | 0.121 | 4471 | 3337 | 257.7 | 1.003 |
| beta_spread | 0.01696 | 0.000883 | 0.05601 | 0.05494 | -0.07245 | 0.0146 | 0.1118 | 4087 | 2992 | 235.6 | 1.001 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

686 forecasts: 115 wet hours (>= 0.1 mm), 5 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.141 | 0.121 | 0.096 | 0.143 | 0.32 |
| CRPS (mm) | 0.327 | 0.546 | 0.268 | -0.669 | 0.181 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0299 | 0.148 | 0.039 | -3.95 | -0.305 |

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
