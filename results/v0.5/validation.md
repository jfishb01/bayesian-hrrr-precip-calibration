# v0.5 validation report

[← All results](../README.md)

Generated 2026-12-10 08:58, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 7 parameters and lp__: max R-hat 1.0020, min ESS_bulk 2032, min ESS_tail 2712.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -2863 | 0.04203 | 1.833 | 1.797 | -2866 | -2863 | -2860 | 2032 | 2712 | 97.08 | 1.002 |
| alpha_hurdle | -2.683 | 0.0008661 | 0.05574 | 0.05708 | -2.775 | -2.683 | -2.591 | 4155 | 3277 | 198.5 | 1.001 |
| beta_hurdle[1] | 1.759 | 0.001543 | 0.1075 | 0.1061 | 1.581 | 1.758 | 1.937 | 4811 | 3098 | 229.9 | 1 |
| beta_hurdle[2] | 0.778 | 0.0007496 | 0.04834 | 0.04837 | 0.6956 | 0.7778 | 0.857 | 4263 | 2893 | 203.7 | 1.001 |
| alpha_amount | -0.252 | 0.0009858 | 0.05827 | 0.05652 | -0.3498 | -0.2522 | -0.1551 | 3490 | 2943 | 166.8 | 1.002 |
| beta_amount[1] | 0.3384 | 0.001101 | 0.06421 | 0.06406 | 0.2321 | 0.3389 | 0.4422 | 3435 | 2959 | 164.2 | 1 |
| beta_amount[2] | 0.1393 | 0.0006986 | 0.04259 | 0.04244 | 0.06899 | 0.1391 | 0.2113 | 3733 | 3062 | 178.4 | 1.001 |
| sigma | 1.102 | 0.0003995 | 0.02859 | 0.02838 | 1.057 | 1.101 | 1.151 | 5170 | 3274 | 247 | 1.001 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.092 | -0.179 | 0.174 |
| CRPS (mm) | 0.244 | 0.345 | 0.206 | -0.413 | 0.159 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0315 | -1.02 | 0.0531 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 29 (15.2-72.3) | 287 |
| Climatology |  | 19.9 |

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
