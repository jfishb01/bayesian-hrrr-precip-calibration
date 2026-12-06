# v0.0 validation report

Generated 2026-12-06 00:41, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 4341 quantities: max R-hat 1.0043, min ESS_bulk 2260, min ESS_tail 2676.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -3812 | 0.03017 | 1.393 | 1.208 | -3814 | -3811 | -3810 | 2260 | 2770 | 291.8 | 1.001 |
| alpha | -4.171 | 0.0005104 | 0.03145 | 0.03114 | -4.224 | -4.17 | -4.12 | 3909 | 2994 | 504.7 | 1.001 |
| beta[1] | 1.647 | 0.001456 | 0.08539 | 0.08531 | 1.507 | 1.647 | 1.785 | 3466 | 2808 | 447.5 | 1.001 |
| beta[2] | 0.3227 | 0.000523 | 0.03151 | 0.03168 | 0.2719 | 0.3226 | 0.3742 | 3652 | 3187 | 471.5 | 1 |
| sigma | 1.402 | 0.0003513 | 0.02118 | 0.02107 | 1.368 | 1.402 | 1.438 | 3666 | 2694 | 473.3 | 1.004 |

## Score comparison (baseline = raw HRRR)

brier scores the chance of rain alone; crps_mm the full amount forecast, also split by observed wet and dry hours (n_wet wet hours of n).

| scale | lead_time_h | brier_baseline | brier_model | crps_mm_baseline | crps_mm_model | crps_wet_mm_baseline | crps_wet_mm_model | crps_dry_mm_baseline | crps_dry_mm_model | n | n_wet |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| focal | 12 | 0.121 | 0.09954 | 0.5464 | 0.3089 | 2.565 | 1.725 | 0.1399 | 0.0237 | 686 | 115 |
| domain_by_lead | 12 | 0.121 | 0.09954 | 0.5464 | 0.3089 | 2.565 | 1.725 | 0.1399 | 0.0237 | 686 | 115 |
| domain | <NA> | 0.121 | 0.09954 | 0.5464 | 0.3089 | 2.565 | 1.725 | 0.1399 | 0.0237 | 686 | 115 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_validation.png)

## Reliability

![Reliability](images/reliability_validation.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_validation.png)
