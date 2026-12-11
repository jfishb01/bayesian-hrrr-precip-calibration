# v1.0 validation report

[← All results](../README.md)

Generated 2026-12-10 23:14, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 30 parameters and lp__: max R-hat 1.0045, min ESS_bulk 1628, min ESS_tail 2298.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1.707e+04 | 0.09989 | 4.014 | 3.966 | -1.708e+04 | -1.707e+04 | -1.707e+04 | 1628 | 2298 | 0.6661 | 1.002 |
| alpha[1] | -1.999 | 0.001317 | 0.07709 | 0.07631 | -2.122 | -1.999 | -1.871 | 3452 | 2849 | 1.412 | 1 |
| alpha[2] | -1.923 | 0.001337 | 0.08121 | 0.08116 | -2.054 | -1.923 | -1.788 | 3836 | 2957 | 1.569 | 1 |
| alpha[3] | -2.031 | 0.001396 | 0.081 | 0.07949 | -2.164 | -2.033 | -1.894 | 3377 | 2937 | 1.381 | 1.002 |
| alpha[4] | -1.908 | 0.001491 | 0.0824 | 0.08098 | -2.04 | -1.91 | -1.768 | 3271 | 2791 | 1.338 | 1.002 |
| alpha[5] | -1.915 | 0.001366 | 0.08035 | 0.07964 | -2.044 | -1.916 | -1.781 | 3529 | 3089 | 1.443 | 1.001 |
| alpha[6] | -1.916 | 0.001193 | 0.07779 | 0.07821 | -2.04 | -1.916 | -1.786 | 4283 | 3181 | 1.752 | 1.001 |
| beta[1,1] | 1.22 | 0.0006668 | 0.04292 | 0.04217 | 1.15 | 1.221 | 1.291 | 4157 | 3262 | 1.7 | 1 |
| beta[2,1] | 0.9455 | 0.0006975 | 0.04622 | 0.04681 | 0.8699 | 0.9462 | 1.021 | 4425 | 3333 | 1.81 | 1.002 |
| beta[3,1] | 1.115 | 0.0006932 | 0.04375 | 0.04501 | 1.042 | 1.114 | 1.186 | 4029 | 3130 | 1.648 | 1.001 |
| beta[4,1] | 0.8723 | 0.00065 | 0.04283 | 0.04252 | 0.8008 | 0.8731 | 0.9414 | 4370 | 3410 | 1.787 | 0.9996 |
| beta[5,1] | 0.8677 | 0.0006781 | 0.04462 | 0.04482 | 0.7946 | 0.868 | 0.9404 | 4376 | 3511 | 1.79 | 1.001 |
| beta[6,1] | 0.832 | 0.0006397 | 0.04348 | 0.04268 | 0.76 | 0.8322 | 0.9018 | 4675 | 3002 | 1.912 | 1.001 |
| beta[1,2] | 0.6579 | 0.0005569 | 0.03642 | 0.03621 | 0.5982 | 0.658 | 0.7175 | 4297 | 2880 | 1.757 | 0.9998 |
| beta[2,2] | 0.7444 | 0.0005753 | 0.03875 | 0.03792 | 0.679 | 0.7446 | 0.8084 | 4537 | 3099 | 1.856 | 1.004 |
| beta[3,2] | 0.7469 | 0.0005922 | 0.03886 | 0.0406 | 0.6842 | 0.746 | 0.811 | 4307 | 2888 | 1.762 | 1.001 |
| beta[4,2] | 0.718 | 0.0005725 | 0.0391 | 0.04013 | 0.6552 | 0.7176 | 0.7832 | 4724 | 3348 | 1.932 | 1 |
| beta[5,2] | 0.6877 | 0.0005404 | 0.03717 | 0.03778 | 0.6275 | 0.6877 | 0.7494 | 4749 | 3057 | 1.942 | 1.001 |
| beta[6,2] | 0.6746 | 0.000551 | 0.03895 | 0.03916 | 0.6105 | 0.6743 | 0.7389 | 5004 | 2855 | 2.047 | 1.001 |
| spread[1] | 1.851 | 0.001234 | 0.07727 | 0.07744 | 1.729 | 1.848 | 1.982 | 4048 | 3292 | 1.656 | 1 |
| spread[2] | 1.911 | 0.001246 | 0.08167 | 0.08488 | 1.782 | 1.909 | 2.046 | 4397 | 3501 | 1.798 | 1.002 |
| spread[3] | 1.847 | 0.001191 | 0.07728 | 0.07625 | 1.724 | 1.844 | 1.978 | 4260 | 3021 | 1.742 | 1.002 |
| spread[4] | 1.951 | 0.001296 | 0.08393 | 0.08474 | 1.819 | 1.949 | 2.094 | 4258 | 2711 | 1.742 | 1.002 |
| spread[5] | 1.928 | 0.001272 | 0.08482 | 0.08464 | 1.795 | 1.926 | 2.073 | 4469 | 3174 | 1.828 | 0.9999 |
| spread[6] | 1.963 | 0.001256 | 0.08346 | 0.08508 | 1.833 | 1.959 | 2.105 | 4434 | 3284 | 1.813 | 1 |
| shift[1] | 0.2081 | 0.0009209 | 0.05209 | 0.0497 | 0.1299 | 0.2037 | 0.2981 | 3290 | 2722 | 1.346 | 1 |
| shift[2] | 0.2647 | 0.001094 | 0.06224 | 0.0597 | 0.1734 | 0.2595 | 0.3772 | 3426 | 3162 | 1.401 | 1.001 |
| shift[3] | 0.2427 | 0.001058 | 0.05872 | 0.05568 | 0.155 | 0.2376 | 0.3466 | 3221 | 2788 | 1.317 | 1.002 |
| shift[4] | 0.2674 | 0.001166 | 0.06356 | 0.06059 | 0.1733 | 0.2615 | 0.3811 | 3202 | 2515 | 1.31 | 1.001 |
| shift[5] | 0.2739 | 0.00116 | 0.06481 | 0.06148 | 0.1796 | 0.2679 | 0.3905 | 3268 | 2710 | 1.337 | 1.001 |
| shift[6] | 0.2603 | 0.0009982 | 0.06043 | 0.06018 | 0.1705 | 0.2555 | 0.3663 | 3807 | 3188 | 1.557 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

### All cells and lead times

13146 forecasts: 1671 wet hours (>= 0.1 mm), 60 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.114 | 0.0916 | -0.026 | 0.177 |
| CRPS (mm) | 0.244 | 0.29 | 0.211 | -0.188 | 0.136 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0555 | 0.0392 | -0.668 | -0.178 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 28.9 | 28.9 |
| Model | 44.4 (33.5-61.7) | 96 |
| Climatology |  | 19.9 |

### Focal cell and lead time

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.0936 | -0.179 | 0.16 |
| CRPS (mm) | 0.244 | 0.345 | 0.215 | -0.413 | 0.122 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0326 | -1.02 | 0.0212 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 22.1 (15-34.6) | 61.9 |
| Climatology |  | 19.9 |

## Mode search

Each lead was optimized from 12 starts (2 targeted, 10 random). Every distinct mode found is listed with its log density at the peak and a Laplace importance-sampling estimate of its log posterior mass. The shift is capped at 2.0 mm. Chains start at Laplace draws around the mode with the most mass. Because every chain starts in the same mode, R-hat cannot flag multimodality, so this table is the check.

| lead (h) | log density | log mass | alpha | spread | shift (mm) | chosen |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | -2743.8 | -2743.8 | -2.0 | 1.84 | 0.21 | yes |
| 1 | -2771.1 | -2771.1 | -0.5 | 1.21 | 1.9 |  |
| 2 | -2859.3 | -2859.3 | -1.93 | 1.9 | 0.26 | yes |
| 3 | -2787.7 | -2787.7 | -2.03 | 1.84 | 0.24 | yes |
| 6 | -2893.1 | -2893.1 | -1.91 | 1.94 | 0.27 | yes |
| 12 | -2895.5 | -2895.5 | -1.92 | 1.92 | 0.27 | yes |
| 18 | -2877.0 | -2877.0 | -1.92 | 1.95 | 0.26 | yes |

### By lead time

Scores at each lead time (lower is better; CRPS in mm). Model max is the median (5-95% range) of each draw's largest hour, to compare with the observed max.

| lead (h) | wet h | heavy h | Brier clim | Brier HRRR | Brier model | CRPS clim | CRPS HRRR | CRPS model | heavy CRPS clim | heavy CRPS HRRR | heavy CRPS model | obs max | model max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 277 | 10 | 0.111 | 0.0707 | 0.0833 | 0.243 | 0.206 | 0.207 | 0.0333 | 0.0458 | 0.0541 | 25.8 | 40.1 (27.5-58.1) |
| 2 | 277 | 10 | 0.111 | 0.105 | 0.089 | 0.243 | 0.248 | 0.206 | 0.0333 | 0.0491 | 0.0404 | 25.8 | 31.6 (18.5-53) |
| 3 | 277 | 10 | 0.111 | 0.112 | 0.0919 | 0.243 | 0.29 | 0.215 | 0.0333 | 0.05 | 0.0409 | 25.8 | 30.2 (19.6-47.4) |
| 6 | 277 | 10 | 0.111 | 0.12 | 0.0905 | 0.243 | 0.301 | 0.203 | 0.0333 | 0.061 | 0.0354 | 25.8 | 28 (18.2-45.3) |
| 12 | 279 | 10 | 0.111 | 0.131 | 0.0936 | 0.244 | 0.345 | 0.215 | 0.0333 | 0.0672 | 0.0326 | 25.8 | 22.1 (15-34.6) |
| 18 | 284 | 10 | 0.113 | 0.145 | 0.101 | 0.248 | 0.353 | 0.222 | 0.0333 | 0.0598 | 0.0319 | 25.8 | 21.7 (13.8-37.5) |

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

## Parameters by lead

![Parameters by lead](images/parameters_by_lead_validation.png)
