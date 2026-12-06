# v0.3 prior report

[← All results](../README.md)

Generated 2026-12-06 16:35, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 8681 quantities: max R-hat 1.0056, min ESS_bulk 1581, min ESS_tail 2000.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -4.023 | 0.05047 | 2.047 | 1.899 | -7.731 | -3.688 | -1.287 | 1581 | 2389 | 107.7 | 1.001 |
| alpha_hurdle | -2.986 | 0.01166 | 0.9903 | 0.9835 | -4.579 | -2.978 | -1.358 | 7403 | 2742 | 504.5 | 1.002 |
| beta_hurdle[1] | 3.07 | 0.03609 | 2.959 | 2.869 | -1.788 | 3.08 | 7.911 | 6851 | 3073 | 466.8 | 1.002 |
| beta_hurdle[2] | 0.997 | 0.01212 | 1.015 | 0.9877 | -0.6515 | 0.9699 | 2.674 | 7147 | 2677 | 487 | 1.003 |
| alpha_amount | -1.013 | 0.01213 | 1.02 | 1.01 | -2.704 | -1.027 | 0.6794 | 7323 | 2610 | 499 | 1.001 |
| beta_amount[1] | 0.9985 | 0.003081 | 0.2521 | 0.2431 | 0.5824 | 0.9965 | 1.418 | 6811 | 2802 | 464.1 | 1.002 |
| beta_amount[2] | 0.2479 | 0.00112 | 0.09944 | 0.09558 | 0.08621 | 0.2469 | 0.4127 | 8052 | 3181 | 548.6 | 1 |
| alpha_spread | -0.003484 | 0.00598 | 0.5028 | 0.5038 | -0.8448 | 0.0009783 | 0.8047 | 7209 | 3265 | 491.2 | 1.001 |
| beta_spread | -0.003532 | 0.00303 | 0.2507 | 0.248 | -0.4094 | -0.005853 | 0.4073 | 7076 | 3216 | 482.2 | 1.001 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 5 mm/h.

2168 forecasts: 277 wet hours (>= 0.1 mm), 24 heavy-rain hours (> 5 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.132 | 0.09 | -0.188 | 0.193 |
| CRPS (mm) | 0.246 | 0.347 | 2.1e+11 | -0.414 | -8.57e+11 |
| Heavy-rain CRPS, > 5 mm (mm) | 0.053 | 0.108 | 2.1e+11 | -1.04 | -3.97e+12 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
