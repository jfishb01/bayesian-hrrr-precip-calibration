# v0.8 validation report

[← All results](../README.md)

Generated 2026-12-08 23:22, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 5 parameters and lp__: max R-hat 1.0019, min ESS_bulk 1692, min ESS_tail 1879.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1116 | 0.04056 | 1.595 | 1.42 | -1119 | -1116 | -1114 | 1692 | 2317 | 15.69 | 1.002 |
| alpha | -1.628 | 0.002725 | 0.1251 | 0.1211 | -1.823 | -1.632 | -1.413 | 2141 | 2206 | 19.87 | 1.002 |
| beta[1] | 0.7468 | 0.001505 | 0.07491 | 0.0741 | 0.6209 | 0.748 | 0.8708 | 2470 | 2499 | 22.92 | 1.001 |
| beta[2] | 0.606 | 0.001212 | 0.06295 | 0.06344 | 0.5038 | 0.6074 | 0.707 | 2718 | 2816 | 25.22 | 1.001 |
| spread | 1.926 | 0.002866 | 0.1348 | 0.1333 | 1.716 | 1.922 | 2.158 | 2222 | 2155 | 20.62 | 1.001 |
| shift | 0.3015 | 0.002672 | 0.1102 | 0.1003 | 0.1498 | 0.2852 | 0.5058 | 1794 | 1879 | 16.65 | 1.002 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

686 forecasts: 115 wet hours (>= 0.1 mm), 5 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.141 | 0.121 | 0.0975 | 0.143 | 0.309 |
| CRPS (mm) | 0.327 | 0.546 | 0.268 | -0.669 | 0.181 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0299 | 0.148 | 0.032 | -3.95 | -0.0706 |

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
