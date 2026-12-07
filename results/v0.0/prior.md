# v0.0 prior report

[← All results](../README.md)

Generated 2026-12-07 14:45, watershed ranch_brook. Fitted on 2024-06-01 to 2024-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 4341 quantities: max R-hat 1.0045, min ESS_bulk 1766, min ESS_tail 2208.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -3.03 | 0.03399 | 1.399 | 1.232 | -5.747 | -2.748 | -1.375 | 1766 | 2215 | 257.6 | 1 |
| alpha | -3.995 | 0.01575 | 1.006 | 0.9922 | -5.69 | -3.985 | -2.359 | 4110 | 2525 | 599.8 | 1 |
| beta[1] | 0.9899 | 0.007792 | 0.4957 | 0.5059 | 0.1788 | 0.9817 | 1.817 | 4041 | 2661 | 589.6 | 1.002 |
| beta[2] | 0.2388 | 0.00804 | 0.5023 | 0.5066 | -0.5787 | 0.2341 | 1.074 | 3927 | 2629 | 573 | 1.001 |
| sigma | 1 | 0.01338 | 0.9475 | 0.7069 | 0.06192 | 0.7276 | 2.914 | 3916 | 2208 | 571.5 | 0.9996 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

2168 forecasts: 277 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.132 | 0.094 | -0.188 | 0.156 |
| CRPS (mm) | 0.246 | 0.347 | 0.545 | -0.414 | -1.22 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0336 | 0.0679 | 0.342 | -1.02 | -9.19 |

## Focal cell predictions

![Focal cell predictions](images/focal_cell_predictions_prior.png)

## Reliability

![Reliability](images/reliability_prior.png)

## Exceedance calibration

![Exceedance calibration](images/exceedance_calibration_prior.png)

## Heavy rain counts

![Heavy rain counts](images/heavy_rain_counts_prior.png)
