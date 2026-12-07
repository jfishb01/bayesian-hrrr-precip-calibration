# v0.2 validation report

[← All results](../README.md)

Generated 2026-12-07 14:41, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 6510 quantities: max R-hat 1.0039, min ESS_bulk 2009, min ESS_tail 2849.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1242 | 0.03506 | 1.579 | 1.438 | -1245 | -1242 | -1240 | 2009 | 3063 | 177.2 | 1 |
| alpha_hurdle | -2.285 | 0.001209 | 0.07623 | 0.07512 | -2.411 | -2.283 | -2.16 | 3995 | 2879 | 352.3 | 1.001 |
| beta_hurdle[1] | 2.109 | 0.002814 | 0.1756 | 0.1764 | 1.822 | 2.108 | 2.401 | 3924 | 3161 | 346.1 | 1.001 |
| alpha_amount | -0.6475 | 0.001768 | 0.1058 | 0.1055 | -0.8172 | -0.6481 | -0.4686 | 3598 | 3244 | 317.3 | 0.9999 |
| beta_amount[1] | 0.7865 | 0.001876 | 0.1135 | 0.111 | 0.6015 | 0.7852 | 0.9731 | 3677 | 3211 | 324.3 | 1.001 |
| sigma | 1.553 | 0.001042 | 0.06767 | 0.06577 | 1.446 | 1.55 | 1.673 | 4252 | 3014 | 374.9 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

686 forecasts: 115 wet hours (>= 0.1 mm), 5 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.141 | 0.121 | 0.108 | 0.143 | 0.238 |
| CRPS (mm) | 0.327 | 0.546 | 0.304 | -0.669 | 0.0725 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0299 | 0.148 | 0.0572 | -3.95 | -0.917 |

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
