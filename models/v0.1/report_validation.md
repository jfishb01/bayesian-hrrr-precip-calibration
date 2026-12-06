# v0.1 validation report

Generated 2026-12-06 01:28, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 6512 quantities: max R-hat 1.0028, min ESS_bulk 1847, min ESS_tail 2000.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1196 | 0.04236 | 1.834 | 1.72 | -1200 | -1196 | -1194 | 1847 | 3039 | 153.7 | 1 |
| alpha_hurdle | -2.411 | 0.001228 | 0.0817 | 0.08081 | -2.546 | -2.413 | -2.272 | 4527 | 3297 | 376.6 | 1 |
| beta_hurdle[1] | 1.619 | 0.002617 | 0.1787 | 0.1837 | 1.327 | 1.614 | 1.916 | 4733 | 2900 | 393.8 | 1.002 |
| beta_hurdle[2] | 0.6983 | 0.001141 | 0.07644 | 0.07644 | 0.5737 | 0.6991 | 0.8265 | 4546 | 3212 | 378.2 | 1 |
| alpha_amount | -0.7838 | 0.001777 | 0.114 | 0.1156 | -0.9754 | -0.7812 | -0.6003 | 4208 | 3139 | 350.1 | 0.9998 |
| beta_amount[1] | 0.7143 | 0.001567 | 0.1167 | 0.1166 | 0.5241 | 0.7158 | 0.9115 | 5552 | 3128 | 461.9 | 1.001 |
| beta_amount[2] | 0.2149 | 0.001072 | 0.06829 | 0.06721 | 0.1001 | 0.2152 | 0.3249 | 4167 | 3164 | 346.7 | 1.001 |
| sigma | 1.543 | 0.0008378 | 0.06607 | 0.06533 | 1.436 | 1.54 | 1.654 | 6468 | 2745 | 538.1 | 1.001 |

## Score comparison (baseline = raw HRRR)

brier scores the chance of rain alone; crps_mm the full amount forecast, also split by observed wet and dry hours (n_wet wet hours of n).

| scale | lead_time_h | brier_baseline | brier_model | crps_mm_baseline | crps_mm_model | crps_wet_mm_baseline | crps_wet_mm_model | crps_dry_mm_baseline | crps_dry_mm_model | n | n_wet |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| focal | 12 | 0.121 | 0.09577 | 0.5464 | 0.2892 | 2.565 | 1.565 | 0.1399 | 0.03216 | 686 | 115 |
| domain_by_lead | 12 | 0.121 | 0.09577 | 0.5464 | 0.2892 | 2.565 | 1.565 | 0.1399 | 0.03216 | 686 | 115 |
| domain | <NA> | 0.121 | 0.09577 | 0.5464 | 0.2892 | 2.565 | 1.565 | 0.1399 | 0.03216 | 686 | 115 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_validation.png)

## Reliability

![Reliability](images/reliability_validation.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_validation.png)
