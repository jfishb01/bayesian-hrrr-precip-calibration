# v0.2 validation report

Generated 2026-12-06 01:30, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 6510 quantities: max R-hat 1.0039, min ESS_bulk 2009, min ESS_tail 2849.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1242 | 0.03506 | 1.579 | 1.438 | -1245 | -1242 | -1240 | 2009 | 3063 | 156.8 | 1 |
| alpha_hurdle | -2.285 | 0.001209 | 0.07623 | 0.07512 | -2.411 | -2.283 | -2.16 | 3995 | 2879 | 311.6 | 1.001 |
| beta_hurdle[1] | 2.109 | 0.002814 | 0.1756 | 0.1764 | 1.822 | 2.108 | 2.401 | 3924 | 3161 | 306.2 | 1.001 |
| alpha_amount | -0.6475 | 0.001768 | 0.1058 | 0.1055 | -0.8172 | -0.6481 | -0.4686 | 3598 | 3244 | 280.7 | 0.9999 |
| beta_amount[1] | 0.7865 | 0.001876 | 0.1135 | 0.111 | 0.6015 | 0.7852 | 0.9731 | 3677 | 3211 | 286.9 | 1.001 |
| sigma | 1.553 | 0.001042 | 0.06767 | 0.06577 | 1.446 | 1.55 | 1.673 | 4252 | 3014 | 331.7 | 1 |

## Score comparison (baseline = raw HRRR)

brier scores the chance of rain alone; crps_mm the full amount forecast, also split by observed wet and dry hours (n_wet wet hours of n).

| scale | lead_time_h | brier_baseline | brier_model | crps_mm_baseline | crps_mm_model | crps_wet_mm_baseline | crps_wet_mm_model | crps_dry_mm_baseline | crps_dry_mm_model | n | n_wet |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| focal | 12 | 0.121 | 0.1077 | 0.5464 | 0.3037 | 2.565 | 1.636 | 0.1399 | 0.03529 | 686 | 115 |
| domain_by_lead | 12 | 0.121 | 0.1077 | 0.5464 | 0.3037 | 2.565 | 1.636 | 0.1399 | 0.03529 | 686 | 115 |
| domain | <NA> | 0.121 | 0.1077 | 0.5464 | 0.3037 | 2.565 | 1.636 | 0.1399 | 0.03529 | 686 | 115 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_validation.png)

## Reliability

![Reliability](images/reliability_validation.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_validation.png)
