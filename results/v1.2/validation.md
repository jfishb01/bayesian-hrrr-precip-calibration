# v1.2 validation report

[← All results](../README.md)

Generated 2026-12-11 11:34, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 36 parameters and lp__: max R-hat 1.0042, min ESS_bulk 1840, min ESS_tail 2568.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1.677e+04 | 0.09806 | 4.176 | 4.056 | -1.678e+04 | -1.677e+04 | -1.677e+04 | 1840 | 2737 | 1.149 | 1 |
| alpha[1] | -2.281 | 0.001277 | 0.07935 | 0.07841 | -2.409 | -2.281 | -2.153 | 3892 | 3270 | 2.43 | 1 |
| alpha[2] | -2.047 | 0.001343 | 0.07773 | 0.07806 | -2.173 | -2.047 | -1.921 | 3389 | 2853 | 2.116 | 1.002 |
| alpha[3] | -2.115 | 0.001235 | 0.07854 | 0.07809 | -2.245 | -2.116 | -1.987 | 4078 | 2988 | 2.546 | 1.001 |
| alpha[4] | -1.998 | 0.001272 | 0.07769 | 0.07756 | -2.119 | -2.002 | -1.866 | 3789 | 3003 | 2.366 | 0.9999 |
| alpha[5] | -1.96 | 0.001374 | 0.08399 | 0.08543 | -2.098 | -1.961 | -1.819 | 3748 | 3026 | 2.34 | 1 |
| alpha[6] | -1.958 | 0.001268 | 0.08127 | 0.08132 | -2.089 | -1.96 | -1.825 | 4134 | 3081 | 2.581 | 1.001 |
| beta[1,1] | 0.9696 | 0.0006736 | 0.0476 | 0.04742 | 0.8907 | 0.9697 | 1.047 | 5005 | 2926 | 3.125 | 1.004 |
| beta[2,1] | 0.7446 | 0.0007036 | 0.04732 | 0.04763 | 0.6679 | 0.7431 | 0.8251 | 4549 | 3094 | 2.84 | 1.001 |
| beta[3,1] | 0.9939 | 0.0007474 | 0.04695 | 0.04752 | 0.918 | 0.9945 | 1.072 | 3979 | 3232 | 2.484 | 1 |
| beta[4,1] | 0.8155 | 0.0006053 | 0.04468 | 0.04544 | 0.7406 | 0.8164 | 0.8874 | 5497 | 3447 | 3.432 | 0.9999 |
| beta[5,1] | 0.8485 | 0.0006669 | 0.04378 | 0.04355 | 0.7774 | 0.8487 | 0.9195 | 4362 | 3385 | 2.723 | 1 |
| beta[6,1] | 0.8385 | 0.0006481 | 0.04455 | 0.04271 | 0.7629 | 0.8387 | 0.9108 | 4777 | 3132 | 2.982 | 1.001 |
| beta[1,2] | 0.5547 | 0.0005315 | 0.0356 | 0.03587 | 0.4966 | 0.5538 | 0.6141 | 4725 | 3135 | 2.95 | 1.001 |
| beta[2,2] | 0.6962 | 0.0005612 | 0.03839 | 0.03771 | 0.6327 | 0.6963 | 0.7597 | 4727 | 3251 | 2.951 | 1.002 |
| beta[3,2] | 0.6963 | 0.0005497 | 0.03905 | 0.03969 | 0.6325 | 0.6959 | 0.7611 | 5089 | 2997 | 3.177 | 1 |
| beta[4,2] | 0.6881 | 0.0005677 | 0.03854 | 0.03953 | 0.6248 | 0.6875 | 0.751 | 4657 | 3022 | 2.908 | 1.001 |
| beta[5,2] | 0.6817 | 0.0005655 | 0.03765 | 0.03721 | 0.6196 | 0.6819 | 0.7427 | 4465 | 3194 | 2.788 | 1.001 |
| beta[6,2] | 0.6771 | 0.0005316 | 0.03932 | 0.03973 | 0.6135 | 0.677 | 0.7422 | 5534 | 3197 | 3.455 | 1.001 |
| beta[1,3] | 1.065 | 0.0007424 | 0.05262 | 0.0532 | 0.9778 | 1.066 | 1.15 | 5072 | 2716 | 3.166 | 1.002 |
| beta[2,3] | 0.7286 | 0.00086 | 0.06006 | 0.05993 | 0.6303 | 0.7278 | 0.8269 | 4874 | 3090 | 3.043 | 0.9999 |
| beta[3,3] | 0.5827 | 0.0009414 | 0.06606 | 0.06508 | 0.4735 | 0.583 | 0.6915 | 4941 | 3217 | 3.085 | 1 |
| beta[4,3] | 0.5778 | 0.0008679 | 0.06658 | 0.06647 | 0.4667 | 0.5789 | 0.6861 | 5940 | 3262 | 3.708 | 1.001 |
| beta[5,3] | 0.3683 | 0.00107 | 0.08134 | 0.08239 | 0.2332 | 0.3696 | 0.4971 | 5928 | 2927 | 3.701 | 1.001 |
| beta[6,3] | 0.3515 | 0.001354 | 0.09873 | 0.09988 | 0.1864 | 0.3514 | 0.5114 | 5430 | 2851 | 3.39 | 1.001 |
| spread[1] | 1.753 | 0.0009833 | 0.06898 | 0.0677 | 1.643 | 1.752 | 1.87 | 4955 | 3305 | 3.094 | 1.002 |
| spread[2] | 1.934 | 0.001254 | 0.08314 | 0.08438 | 1.797 | 1.934 | 2.068 | 4399 | 3003 | 2.746 | 1.001 |
| spread[3] | 1.891 | 0.001166 | 0.07891 | 0.07764 | 1.765 | 1.889 | 2.021 | 4646 | 3155 | 2.901 | 1.001 |
| spread[4] | 1.954 | 0.001218 | 0.08331 | 0.08399 | 1.824 | 1.951 | 2.096 | 4707 | 2568 | 2.939 | 1.002 |
| spread[5] | 1.927 | 0.001203 | 0.08284 | 0.08212 | 1.793 | 1.926 | 2.065 | 4764 | 3386 | 2.974 | 1.001 |
| spread[6] | 1.962 | 0.001342 | 0.08403 | 0.0844 | 1.831 | 1.959 | 2.103 | 3956 | 3215 | 2.47 | 1 |
| shift[1] | 0.1643 | 0.000751 | 0.04349 | 0.04196 | 0.1001 | 0.1601 | 0.2424 | 3466 | 2860 | 2.164 | 1.001 |
| shift[2] | 0.2229 | 0.0009928 | 0.0538 | 0.05172 | 0.1429 | 0.2175 | 0.3199 | 3085 | 2889 | 1.926 | 1.002 |
| shift[3] | 0.2025 | 0.0008763 | 0.04991 | 0.04972 | 0.1291 | 0.1987 | 0.2909 | 3340 | 2860 | 2.085 | 1.002 |
| shift[4] | 0.2445 | 0.0009736 | 0.05725 | 0.05465 | 0.1617 | 0.2392 | 0.3464 | 3552 | 2876 | 2.218 | 0.9999 |
| shift[5] | 0.2669 | 0.001085 | 0.06219 | 0.0619 | 0.1751 | 0.2625 | 0.3757 | 3368 | 2987 | 2.103 | 1 |
| shift[6] | 0.2582 | 0.001059 | 0.06107 | 0.05959 | 0.1702 | 0.2519 | 0.3697 | 3416 | 2982 | 2.133 | 1.002 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

### All cells and lead times

13146 forecasts: 1671 wet hours (>= 0.1 mm), 60 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.114 | 0.0909 | -0.026 | 0.183 |
| CRPS (mm) | 0.244 | 0.29 | 0.237 | -0.188 | 0.0319 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0555 | 0.0641 | -0.668 | -0.926 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 28.9 | 28.9 |
| Model | 133 (101-174) | 238 |
| Climatology |  | 19.9 |

### Focal cell and lead time

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.0938 | -0.179 | 0.158 |
| CRPS (mm) | 0.244 | 0.345 | 0.214 | -0.413 | 0.126 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0318 | -1.02 | 0.0449 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 20.9 (14.2-32.9) | 54.7 |
| Climatology |  | 19.9 |

## Mode search

Each lead was optimized from 12 starts (2 targeted, 10 random). Every distinct mode found is listed with its log density at the peak and a Laplace importance-sampling estimate of its log posterior mass. The shift is capped at 2.0 mm. Chains start at Laplace draws around the mode with the most mass. Because every chain starts in the same mode, R-hat cannot flag multimodality, so this table is the check.

| lead (h) | log density | log mass | alpha | spread | shift (mm) | chosen |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | -2580.1 | -2580.0 | -2.28 | 1.75 | 0.16 | yes |
| 1 | -2617.8 | -2618.0 | -0.54 | 1.12 | 1.9 |  |
| 2 | -2799.8 | -2799.8 | -2.05 | 1.93 | 0.22 | yes |
| 3 | -2753.9 | -2753.9 | -2.11 | 1.88 | 0.2 | yes |
| 6 | -2863.7 | -2863.7 | -2.0 | 1.94 | 0.24 | yes |
| 12 | -2887.2 | -2887.2 | -1.96 | 1.92 | 0.27 | yes |
| 18 | -2871.9 | -2871.9 | -1.96 | 1.95 | 0.26 | yes |

### By lead time

Scores at each lead time (lower is better; CRPS in mm). Model max is the median (5-95% range) of each draw's largest hour, to compare with the observed max.

| lead (h) | wet h | heavy h | Brier clim | Brier HRRR | Brier model | CRPS clim | CRPS HRRR | CRPS model | heavy CRPS clim | heavy CRPS HRRR | heavy CRPS model | obs max | model max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 277 | 10 | 0.111 | 0.0707 | 0.0799 | 0.243 | 0.206 | 0.328 | 0.0333 | 0.0458 | 0.177 | 25.8 | 133 (101-174) |
| 2 | 277 | 10 | 0.111 | 0.105 | 0.0887 | 0.243 | 0.248 | 0.221 | 0.0333 | 0.0491 | 0.0532 | 25.8 | 40.5 (26.1-62.6) |
| 3 | 277 | 10 | 0.111 | 0.112 | 0.0915 | 0.243 | 0.29 | 0.218 | 0.0333 | 0.05 | 0.0455 | 25.8 | 39 (24.3-62) |
| 6 | 277 | 10 | 0.111 | 0.12 | 0.0909 | 0.243 | 0.301 | 0.214 | 0.0333 | 0.061 | 0.0438 | 25.8 | 36.5 (23.7-57.9) |
| 12 | 279 | 10 | 0.111 | 0.131 | 0.0938 | 0.244 | 0.345 | 0.214 | 0.0333 | 0.0672 | 0.0318 | 25.8 | 20.9 (14.2-32.9) |
| 18 | 284 | 10 | 0.113 | 0.145 | 0.101 | 0.248 | 0.353 | 0.225 | 0.0333 | 0.0598 | 0.0329 | 25.8 | 22.5 (14.4-37.8) |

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
