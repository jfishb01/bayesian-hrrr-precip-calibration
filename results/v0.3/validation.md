# v0.3 validation report

[← All results](../README.md)

Generated 2026-12-07 14:42, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2023-07-01 to 2023-07-31.

## Fit diagnostics

Across all 8681 quantities: max R-hat 1.0028, min ESS_bulk 1874, min ESS_tail 2000.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1194 | 0.04727 | 2.014 | 1.886 | -1197 | -1193 | -1191 | 1874 | 2756 | 102.7 | 1.002 |
| alpha_hurdle | -2.408 | 0.001276 | 0.08477 | 0.08568 | -2.549 | -2.408 | -2.271 | 4420 | 3202 | 242.4 | 1.001 |
| beta_hurdle[1] | 1.613 | 0.002631 | 0.1804 | 0.1815 | 1.326 | 1.608 | 1.918 | 4717 | 3045 | 258.6 | 1.003 |
| beta_hurdle[2] | 0.6987 | 0.001124 | 0.0755 | 0.07654 | 0.5772 | 0.6968 | 0.8239 | 4518 | 3000 | 247.7 | 0.9998 |
| alpha_amount | -0.7753 | 0.001927 | 0.1172 | 0.1178 | -0.9716 | -0.7765 | -0.5879 | 3724 | 3025 | 204.2 | 1.001 |
| beta_amount[1] | 0.6878 | 0.001678 | 0.1057 | 0.1042 | 0.5152 | 0.6861 | 0.861 | 3988 | 3163 | 218.7 | 1 |
| beta_amount[2] | 0.2156 | 0.0009917 | 0.06804 | 0.06723 | 0.1039 | 0.2155 | 0.3323 | 4773 | 3247 | 261.7 | 1.002 |
| alpha_spread | 0.4752 | 0.000759 | 0.05008 | 0.04973 | 0.3926 | 0.4749 | 0.556 | 4365 | 3049 | 239.3 | 1 |
| beta_spread | -0.1024 | 0.0009339 | 0.05955 | 0.06001 | -0.1974 | -0.1037 | -0.0035 | 4076 | 3148 | 223.5 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

686 forecasts: 115 wet hours (>= 0.1 mm), 5 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.141 | 0.121 | 0.0956 | 0.143 | 0.323 |
| CRPS (mm) | 0.327 | 0.546 | 0.274 | -0.669 | 0.163 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0299 | 0.148 | 0.0431 | -3.95 | -0.445 |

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
