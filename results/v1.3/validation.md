# v1.3 validation report

[← All results](../README.md)

Generated 2026-12-11 13:13, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 36 parameters and lp__: max R-hat 1.0035, min ESS_bulk 1628, min ESS_tail 1845.

Sampler: 24.8 leapfrog steps per draw on average, 0 divergences, 0 draws at the max tree depth. Slowest chain 1172 s. Wall clock fit 1257 s, predict 7 s, total 1461 s.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1.689e+04 | 0.1099 | 4.408 | 4.374 | -1.69e+04 | -1.689e+04 | -1.689e+04 | 1628 | 2617 | 0.7312 | 1.001 |
| alpha[1] | -2.217 | 0.00129 | 0.07771 | 0.07709 | -2.342 | -2.218 | -2.085 | 3660 | 3251 | 1.644 | 1.001 |
| alpha[2] | -2.024 | 0.001193 | 0.07872 | 0.07963 | -2.153 | -2.023 | -1.891 | 4374 | 3219 | 1.964 | 1 |
| alpha[3] | -2.104 | 0.00133 | 0.08031 | 0.07966 | -2.238 | -2.104 | -1.974 | 3655 | 2786 | 1.642 | 0.9997 |
| alpha[4] | -1.946 | 0.001278 | 0.08024 | 0.08076 | -2.073 | -1.946 | -1.814 | 4013 | 3273 | 1.802 | 1 |
| alpha[5] | -1.925 | 0.001397 | 0.08243 | 0.08179 | -2.058 | -1.926 | -1.79 | 3528 | 2577 | 1.584 | 1 |
| alpha[6] | -1.917 | 0.001276 | 0.07942 | 0.08012 | -2.044 | -1.917 | -1.784 | 3900 | 2589 | 1.752 | 1.001 |
| amount_coef[1] | 1.684 | 0.0008778 | 0.05176 | 0.05164 | 1.598 | 1.684 | 1.77 | 3538 | 2622 | 1.589 | 1.003 |
| amount_coef[2] | 1.233 | 0.0008087 | 0.05459 | 0.05469 | 1.144 | 1.234 | 1.323 | 4565 | 3473 | 2.05 | 1.001 |
| amount_coef[3] | 1.327 | 0.0008439 | 0.05477 | 0.05543 | 1.238 | 1.326 | 1.419 | 4241 | 3356 | 1.905 | 0.9997 |
| amount_coef[4] | 0.9962 | 0.0009285 | 0.05822 | 0.05635 | 0.8989 | 0.9966 | 1.094 | 3946 | 2950 | 1.772 | 0.9998 |
| amount_coef[5] | 0.9052 | 0.0008726 | 0.05253 | 0.05092 | 0.8212 | 0.9047 | 0.9922 | 3758 | 3360 | 1.688 | 1.001 |
| amount_coef[6] | 0.8448 | 0.0007008 | 0.04628 | 0.04617 | 0.7675 | 0.8459 | 0.9201 | 4408 | 3170 | 1.98 | 1 |
| weight[1] | 0.5954 | 0.000361 | 0.02884 | 0.02845 | 0.5477 | 0.5951 | 0.6427 | 6430 | 2930 | 2.888 | 1 |
| weight[2] | 0.4838 | 0.0006178 | 0.04433 | 0.04383 | 0.4097 | 0.4847 | 0.5556 | 5281 | 2669 | 2.372 | 1 |
| weight[3] | 0.3272 | 0.0006014 | 0.04142 | 0.04192 | 0.2585 | 0.3274 | 0.3948 | 4826 | 3409 | 2.168 | 0.9999 |
| weight[4] | 0.2832 | 0.001126 | 0.07448 | 0.07555 | 0.1578 | 0.2852 | 0.4026 | 4488 | 2179 | 2.016 | 1.002 |
| weight[5] | 0.09977 | 0.0009409 | 0.06054 | 0.06341 | 0.01307 | 0.09259 | 0.2092 | 3515 | 2167 | 1.579 | 1.001 |
| weight[6] | 0.04127 | 0.0004382 | 0.0336 | 0.02966 | 0.003428 | 0.03282 | 0.1084 | 4242 | 1845 | 1.905 | 1.001 |
| beta[1,1] | 0.5855 | 0.0005537 | 0.03668 | 0.0363 | 0.5246 | 0.5853 | 0.6459 | 4392 | 3141 | 1.972 | 0.9999 |
| beta[2,1] | 0.6991 | 0.0005379 | 0.03802 | 0.03695 | 0.6367 | 0.6991 | 0.7622 | 5009 | 2685 | 2.25 | 1.002 |
| beta[3,1] | 0.7125 | 0.0005273 | 0.03851 | 0.0387 | 0.6475 | 0.7118 | 0.7753 | 5339 | 3099 | 2.398 | 1.001 |
| beta[4,1] | 0.7144 | 0.0005434 | 0.03791 | 0.03798 | 0.6525 | 0.7146 | 0.7766 | 4907 | 3283 | 2.204 | 1.001 |
| beta[5,1] | 0.6898 | 0.0005484 | 0.03812 | 0.03774 | 0.6263 | 0.6896 | 0.7515 | 4878 | 3226 | 2.191 | 1.001 |
| beta[6,1] | 0.676 | 0.0005674 | 0.03886 | 0.03904 | 0.6141 | 0.6759 | 0.7401 | 4737 | 3122 | 2.127 | 1.002 |
| spread[1] | 1.797 | 0.001114 | 0.07472 | 0.0742 | 1.677 | 1.796 | 1.92 | 4540 | 3180 | 2.039 | 1.001 |
| spread[2] | 1.93 | 0.001215 | 0.08169 | 0.08158 | 1.799 | 1.927 | 2.067 | 4598 | 3145 | 2.065 | 1 |
| spread[3] | 1.865 | 0.001272 | 0.07833 | 0.07912 | 1.74 | 1.864 | 1.996 | 3850 | 3162 | 1.729 | 1.002 |
| spread[4] | 1.952 | 0.001253 | 0.0831 | 0.08425 | 1.821 | 1.95 | 2.09 | 4434 | 2827 | 1.992 | 0.9999 |
| spread[5] | 1.929 | 0.001384 | 0.08378 | 0.08358 | 1.795 | 1.927 | 2.071 | 3823 | 3215 | 1.717 | 1.001 |
| spread[6] | 1.962 | 0.001272 | 0.08338 | 0.08302 | 1.83 | 1.96 | 2.103 | 4337 | 3351 | 1.948 | 1.001 |
| shift[1] | 0.1816 | 0.0007867 | 0.04553 | 0.04533 | 0.1138 | 0.1785 | 0.2587 | 3476 | 2545 | 1.561 | 1.004 |
| shift[2] | 0.2391 | 0.0009042 | 0.05594 | 0.05467 | 0.1552 | 0.2345 | 0.3393 | 3862 | 3162 | 1.734 | 0.9997 |
| shift[3] | 0.2249 | 0.0009709 | 0.05447 | 0.05334 | 0.1429 | 0.2202 | 0.3197 | 3214 | 2648 | 1.444 | 0.9998 |
| shift[4] | 0.264 | 0.00106 | 0.06147 | 0.05973 | 0.1735 | 0.2577 | 0.3705 | 3564 | 2695 | 1.601 | 1.001 |
| shift[5] | 0.2745 | 0.001187 | 0.06446 | 0.06271 | 0.1779 | 0.2697 | 0.3895 | 3209 | 2582 | 1.441 | 1.001 |
| shift[6] | 0.2626 | 0.001042 | 0.06145 | 0.06003 | 0.1709 | 0.2571 | 0.3707 | 3599 | 2752 | 1.616 | 1 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

### All cells and lead times

13146 forecasts: 1671 wet hours (>= 0.1 mm), 60 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.114 | 0.0916 | -0.026 | 0.177 |
| CRPS (mm) | 0.244 | 0.29 | 0.221 | -0.188 | 0.0959 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0555 | 0.0462 | -0.668 | -0.387 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 28.9 | 28.9 |
| Model | 62.4 (45.6-85.5) | 129 |
| Climatology |  | 19.9 |

### Focal cell and lead time

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.0936 | -0.179 | 0.16 |
| CRPS (mm) | 0.244 | 0.345 | 0.215 | -0.413 | 0.121 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0326 | -1.02 | 0.0216 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 22.2 (15-34.8) | 60.4 |
| Climatology |  | 19.9 |

## Mode search

Each lead was optimized from 13 starts (3 targeted, 10 random). Every distinct mode found is listed with its log density at the peak and a Laplace importance-sampling estimate of its log posterior mass. The shift is capped at 2.0 mm. Chains start at Laplace draws around the mode with the most mass. Because every chain starts in the same mode, R-hat cannot flag multimodality, so this table is the check.

| lead (h) | log density | log mass | alpha | amount coef | radar weight | spread | shift (mm) | chosen |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | -2628.6 | -2628.5 | -2.22 | 1.69 | 0.59 | 1.79 | 0.18 | yes |
| 2 | -2816.5 | -2816.5 | -2.03 | 1.24 | 0.49 | 1.92 | 0.24 | yes |
| 3 | -2763.4 | -2763.3 | -2.1 | 1.33 | 0.33 | 1.85 | 0.23 | yes |
| 6 | -2888.1 | -2888.1 | -1.95 | 1.0 | 0.3 | 1.95 | 0.26 | yes |
| 12 | -2897.3 | -2897.2 | -1.93 | 0.91 | 0.12 | 1.92 | 0.27 | yes |
| 18 | -2880.9 | -2880.9 | -1.92 | 0.85 | 0.04 | 1.96 | 0.26 | yes |

### By lead time

Scores at each lead time (lower is better; CRPS in mm). Model max is the median (5-95% range) of each draw's largest hour, to compare with the observed max.

| lead (h) | wet h | heavy h | Brier clim | Brier HRRR | Brier model | CRPS clim | CRPS HRRR | CRPS model | heavy CRPS clim | heavy CRPS HRRR | heavy CRPS model | obs max | model max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 277 | 10 | 0.111 | 0.0707 | 0.0816 | 0.243 | 0.206 | 0.25 | 0.0333 | 0.0458 | 0.0913 | 25.8 | 61.8 (44.2-85.4) |
| 2 | 277 | 10 | 0.111 | 0.105 | 0.0897 | 0.243 | 0.248 | 0.213 | 0.0333 | 0.0491 | 0.0429 | 25.8 | 34.3 (21.5-56.2) |
| 3 | 277 | 10 | 0.111 | 0.112 | 0.092 | 0.243 | 0.29 | 0.219 | 0.0333 | 0.05 | 0.042 | 25.8 | 30.4 (20.3-47.5) |
| 6 | 277 | 10 | 0.111 | 0.12 | 0.0912 | 0.243 | 0.301 | 0.206 | 0.0333 | 0.061 | 0.0362 | 25.8 | 29.1 (18.7-46.4) |
| 12 | 279 | 10 | 0.111 | 0.131 | 0.0936 | 0.244 | 0.345 | 0.215 | 0.0333 | 0.0672 | 0.0326 | 25.8 | 22.2 (15-34.8) |
| 18 | 284 | 10 | 0.113 | 0.145 | 0.101 | 0.248 | 0.353 | 0.222 | 0.0333 | 0.0598 | 0.032 | 25.8 | 21.9 (14-37.9) |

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
