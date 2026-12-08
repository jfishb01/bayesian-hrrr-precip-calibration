# v0.1 validation report

[← All results](../README.md)

Generated 2026-12-07 18:40, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 6512 quantities: max R-hat 1.0028, min ESS_bulk 1847, min ESS_tail 2000.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1196 | 0.04236 | 1.834 | 1.72 | -1200 | -1196 | -1194 | 1847 | 3039 | 150.8 | 1 |
| alpha_hurdle | -2.411 | 0.001228 | 0.0817 | 0.08081 | -2.546 | -2.413 | -2.272 | 4527 | 3297 | 369.6 | 1 |
| beta_hurdle[1] | 1.619 | 0.002617 | 0.1787 | 0.1837 | 1.327 | 1.614 | 1.916 | 4733 | 2900 | 386.4 | 1.002 |
| beta_hurdle[2] | 0.6983 | 0.001141 | 0.07644 | 0.07644 | 0.5737 | 0.6991 | 0.8265 | 4546 | 3212 | 371.1 | 1 |
| alpha_amount | -0.7838 | 0.001777 | 0.114 | 0.1156 | -0.9754 | -0.7812 | -0.6003 | 4208 | 3139 | 343.5 | 0.9998 |
| beta_amount[1] | 0.7143 | 0.001567 | 0.1167 | 0.1166 | 0.5241 | 0.7158 | 0.9115 | 5552 | 3128 | 453.3 | 1.001 |
| beta_amount[2] | 0.2149 | 0.001072 | 0.06829 | 0.06721 | 0.1001 | 0.2152 | 0.3249 | 4167 | 3164 | 340.2 | 1.001 |
| sigma | 1.543 | 0.0008378 | 0.06607 | 0.06533 | 1.436 | 1.54 | 1.654 | 6468 | 2745 | 528 | 1.001 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

686 forecasts: 115 wet hours (>= 0.1 mm), 5 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.141 | 0.121 | 0.0958 | 0.143 | 0.322 |
| CRPS (mm) | 0.327 | 0.546 | 0.289 | -0.669 | 0.117 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0299 | 0.148 | 0.0575 | -3.95 | -0.925 |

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
