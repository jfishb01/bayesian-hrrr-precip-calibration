# v0.5 validation report

[← All results](../README.md)

Generated 2026-12-08 23:17, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 7 parameters and lp__: max R-hat 1.0020, min ESS_bulk 1986, min ESS_tail 2783.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1089 | 0.04399 | 1.955 | 1.772 | -1093 | -1089 | -1087 | 1986 | 2783 | 286.9 | 1.001 |
| alpha_hurdle | -2.409 | 0.001158 | 0.0821 | 0.08233 | -2.547 | -2.408 | -2.275 | 5030 | 3135 | 726.5 | 1.001 |
| beta_hurdle[1] | 1.612 | 0.002548 | 0.1794 | 0.174 | 1.319 | 1.608 | 1.911 | 4942 | 3040 | 713.9 | 1 |
| beta_hurdle[2] | 0.6991 | 0.001174 | 0.07672 | 0.07631 | 0.5718 | 0.6984 | 0.8236 | 4339 | 2888 | 626.7 | 0.9999 |
| alpha_amount | -0.4216 | 0.001298 | 0.08154 | 0.07771 | -0.5581 | -0.4223 | -0.2866 | 3963 | 3048 | 572.4 | 1.001 |
| beta_amount[1] | 0.5593 | 0.001488 | 0.08692 | 0.0858 | 0.4154 | 0.559 | 0.7038 | 3521 | 3055 | 508.6 | 1 |
| beta_amount[2] | 0.2298 | 0.0008076 | 0.05309 | 0.05244 | 0.1409 | 0.2305 | 0.3175 | 4411 | 3293 | 637.2 | 1.002 |
| sigma | 1.047 | 0.0006357 | 0.04571 | 0.04621 | 0.9759 | 1.047 | 1.125 | 5350 | 3030 | 772.8 | 0.9999 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

686 forecasts: 115 wet hours (>= 0.1 mm), 5 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.141 | 0.121 | 0.0956 | 0.143 | 0.323 |
| CRPS (mm) | 0.327 | 0.546 | 0.266 | -0.669 | 0.186 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0299 | 0.148 | 0.038 | -3.95 | -0.273 |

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
