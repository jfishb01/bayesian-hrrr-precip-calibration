# v0.0 prior report

Generated 2026-12-06 00:46, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 4341 quantities: max R-hat 1.0045, min ESS_bulk 1766, min ESS_tail 2208.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -3.03 | 0.03399 | 1.399 | 1.232 | -5.747 | -2.748 | -1.375 | 1766 | 2215 | 247.5 | 1 |
| alpha | -3.995 | 0.01575 | 1.006 | 0.9922 | -5.69 | -3.985 | -2.359 | 4110 | 2525 | 576.2 | 1 |
| beta[1] | 0.9899 | 0.007792 | 0.4957 | 0.5059 | 0.1788 | 0.9817 | 1.817 | 4041 | 2661 | 566.5 | 1.002 |
| beta[2] | 0.2388 | 0.00804 | 0.5023 | 0.5066 | -0.5787 | 0.2341 | 1.074 | 3927 | 2629 | 550.5 | 1.001 |
| sigma | 1 | 0.01338 | 0.9475 | 0.7069 | 0.06192 | 0.7276 | 2.914 | 3916 | 2208 | 549 | 0.9996 |

## Score comparison (baseline = raw HRRR)

brier scores the chance of rain alone; crps_mm the full amount forecast, also split by observed wet and dry hours (n_wet wet hours of n).

| scale | lead_time_h | brier_baseline | brier_model | crps_mm_baseline | crps_mm_model | crps_wet_mm_baseline | crps_wet_mm_model | crps_dry_mm_baseline | crps_dry_mm_model | n | n_wet |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| focal | 12 | 0.1324 | 0.09401 | 0.3474 | 0.5448 | 1.991 | 2.409 | 0.1067 | 0.2717 | 2168 | 277 |
| domain_by_lead | 12 | 0.1324 | 0.09401 | 0.3474 | 0.5448 | 1.991 | 2.409 | 0.1067 | 0.2717 | 2168 | 277 |
| domain | <NA> | 0.1324 | 0.09401 | 0.3474 | 0.5448 | 1.991 | 2.409 | 0.1067 | 0.2717 | 2168 | 277 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)
