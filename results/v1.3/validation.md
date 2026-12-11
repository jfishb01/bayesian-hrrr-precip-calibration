# v1.3 validation report

[← All results](../README.md)

Generated 2026-12-11 12:44, watershed ranch_brook. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31; scores and plots on 2024-06-01 to 2024-08-31.

## Fit diagnostics

Across all 36 parameters and lp__: max R-hat 1.0020, min ESS_bulk 1811, min ESS_tail 2095.

| quantity | Mean | MCSE | StdDev | MAD | 5% | 50% | 95% | ESS_bulk | ESS_tail | ESS_bulk/s | R_hat |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lp__ | -1.689e+04 | 0.1036 | 4.389 | 4.337 | -1.69e+04 | -1.689e+04 | -1.689e+04 | 1811 | 2686 | 0.8428 | 1.001 |
| alpha[1] | -2.22 | 0.001264 | 0.07866 | 0.07849 | -2.347 | -2.221 | -2.087 | 3892 | 3008 | 1.811 | 1.001 |
| alpha[2] | -2.025 | 0.001421 | 0.07934 | 0.07919 | -2.155 | -2.026 | -1.893 | 3139 | 2692 | 1.461 | 1 |
| alpha[3] | -2.103 | 0.001301 | 0.08094 | 0.08085 | -2.233 | -2.104 | -1.967 | 3892 | 3254 | 1.811 | 1.002 |
| alpha[4] | -1.946 | 0.001294 | 0.07933 | 0.07899 | -2.077 | -1.947 | -1.817 | 3772 | 2980 | 1.755 | 1 |
| alpha[5] | -1.924 | 0.001437 | 0.08312 | 0.08184 | -2.058 | -1.927 | -1.781 | 3451 | 2721 | 1.606 | 0.9998 |
| alpha[6] | -1.919 | 0.00132 | 0.08141 | 0.07955 | -2.051 | -1.921 | -1.786 | 3837 | 3115 | 1.785 | 1 |
| amount_coef[1] | 1.686 | 0.0008543 | 0.05309 | 0.05423 | 1.599 | 1.686 | 1.771 | 3881 | 3353 | 1.806 | 1 |
| amount_coef[2] | 1.233 | 0.0008579 | 0.05525 | 0.0555 | 1.14 | 1.233 | 1.321 | 4203 | 3118 | 1.956 | 1.002 |
| amount_coef[3] | 1.327 | 0.0009017 | 0.05439 | 0.05449 | 1.236 | 1.328 | 1.414 | 3684 | 2856 | 1.714 | 1.002 |
| amount_coef[4] | 0.9957 | 0.0009617 | 0.05817 | 0.05819 | 0.8996 | 0.9947 | 1.091 | 3673 | 2702 | 1.709 | 0.9998 |
| amount_coef[5] | 0.9048 | 0.0008097 | 0.05306 | 0.05192 | 0.8185 | 0.9033 | 0.9932 | 4335 | 3173 | 2.017 | 1.001 |
| amount_coef[6] | 0.8436 | 0.0006961 | 0.04657 | 0.04532 | 0.7668 | 0.844 | 0.9184 | 4497 | 2903 | 2.092 | 1 |
| weight[1] | 0.5951 | 0.0003989 | 0.02821 | 0.02739 | 0.5477 | 0.5958 | 0.6413 | 5129 | 2745 | 2.387 | 1 |
| weight[2] | 0.4833 | 0.0005992 | 0.04405 | 0.04239 | 0.4076 | 0.4852 | 0.5535 | 5545 | 2893 | 2.58 | 1.002 |
| weight[3] | 0.327 | 0.0006595 | 0.04233 | 0.04353 | 0.2568 | 0.3265 | 0.3945 | 4209 | 2989 | 1.958 | 0.9998 |
| weight[4] | 0.2811 | 0.001231 | 0.07541 | 0.07541 | 0.1541 | 0.2839 | 0.4015 | 3965 | 2095 | 1.845 | 1.001 |
| weight[5] | 0.09889 | 0.0008829 | 0.05995 | 0.06373 | 0.0135 | 0.09311 | 0.2111 | 3875 | 2231 | 1.803 | 1.002 |
| weight[6] | 0.0407 | 0.0004718 | 0.0343 | 0.03041 | 0.002657 | 0.03188 | 0.1069 | 3775 | 2151 | 1.757 | 0.9999 |
| beta[1,1] | 0.5864 | 0.0005541 | 0.03794 | 0.03853 | 0.5254 | 0.5861 | 0.6477 | 4742 | 2555 | 2.206 | 1.002 |
| beta[2,1] | 0.6999 | 0.000596 | 0.03922 | 0.04048 | 0.636 | 0.6995 | 0.7656 | 4384 | 3301 | 2.04 | 1.001 |
| beta[3,1] | 0.7129 | 0.000572 | 0.03884 | 0.03906 | 0.6484 | 0.7135 | 0.7767 | 4730 | 3235 | 2.201 | 1 |
| beta[4,1] | 0.7149 | 0.0005717 | 0.03851 | 0.03813 | 0.6544 | 0.7141 | 0.7804 | 4633 | 3105 | 2.156 | 1 |
| beta[5,1] | 0.69 | 0.0005469 | 0.03888 | 0.03985 | 0.6251 | 0.6898 | 0.7538 | 5091 | 3421 | 2.369 | 0.9997 |
| beta[6,1] | 0.6772 | 0.0005507 | 0.0386 | 0.03907 | 0.6145 | 0.6774 | 0.7408 | 4951 | 3459 | 2.304 | 0.9997 |
| spread[1] | 1.797 | 0.001147 | 0.07345 | 0.07552 | 1.681 | 1.794 | 1.922 | 4169 | 3312 | 1.94 | 1 |
| spread[2] | 1.93 | 0.001231 | 0.08237 | 0.0805 | 1.797 | 1.929 | 2.068 | 4530 | 3121 | 2.108 | 1.001 |
| spread[3] | 1.865 | 0.001214 | 0.07856 | 0.0796 | 1.739 | 1.864 | 1.996 | 4226 | 3457 | 1.967 | 1 |
| spread[4] | 1.954 | 0.001273 | 0.08221 | 0.0835 | 1.82 | 1.952 | 2.094 | 4215 | 3037 | 1.961 | 1 |
| spread[5] | 1.929 | 0.001321 | 0.08316 | 0.0834 | 1.8 | 1.926 | 2.068 | 4051 | 3077 | 1.885 | 1.001 |
| spread[6] | 1.963 | 0.001379 | 0.08735 | 0.08456 | 1.825 | 1.962 | 2.11 | 4067 | 3152 | 1.892 | 1 |
| shift[1] | 0.1813 | 0.0007402 | 0.04622 | 0.04567 | 0.1111 | 0.1782 | 0.2623 | 3941 | 3182 | 1.834 | 1 |
| shift[2] | 0.239 | 0.001048 | 0.05782 | 0.05531 | 0.1552 | 0.233 | 0.3441 | 3270 | 2752 | 1.522 | 0.9999 |
| shift[3] | 0.2254 | 0.0009379 | 0.05592 | 0.05426 | 0.1435 | 0.2204 | 0.3243 | 3720 | 2734 | 1.731 | 1 |
| shift[4] | 0.2626 | 0.001026 | 0.06025 | 0.05743 | 0.1733 | 0.2563 | 0.3689 | 3662 | 2509 | 1.704 | 1.002 |
| shift[5] | 0.275 | 0.001219 | 0.06568 | 0.06208 | 0.1788 | 0.2698 | 0.3908 | 3112 | 2715 | 1.448 | 0.9999 |
| shift[6] | 0.2613 | 0.001136 | 0.0631 | 0.06191 | 0.1689 | 0.2556 | 0.3761 | 3274 | 2421 | 1.523 | 1.001 |

## Scores

Lower scores are better. Skill is against climatology (every training hour at the cell as the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part above 7.6 mm/h.

### All cells and lead times

13146 forecasts: 1671 wet hours (>= 0.1 mm), 60 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.114 | 0.0916 | -0.026 | 0.177 |
| CRPS (mm) | 0.244 | 0.29 | 0.221 | -0.188 | 0.0951 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0555 | 0.0463 | -0.668 | -0.392 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 28.9 | 28.9 |
| Model | 62.5 (46.4-88) | 131 |
| Climatology |  | 19.9 |

### Focal cell and lead time

2191 forecasts: 279 wet hours (>= 0.1 mm), 10 heavy-rain hours (> 7.6 mm).

| score | climatology | raw HRRR | model | HRRR skill | model skill |
| --- | --- | --- | --- | --- | --- |
| Brier | 0.111 | 0.131 | 0.0937 | -0.179 | 0.159 |
| CRPS (mm) | 0.244 | 0.345 | 0.215 | -0.413 | 0.121 |
| Heavy-rain CRPS, > 7.6 mm (mm) | 0.0333 | 0.0672 | 0.0326 | -1.02 | 0.0193 |

Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's largest hour, comparable to the observed max; largest is the biggest value in any draw (for climatology, the wettest training hour).

|  | typical max (mm) | largest (mm) |
| --- | --- | --- |
| Observed | 25.8 |  |
| Raw HRRR | 18.1 | 18.1 |
| Model | 22.3 (15.1-35.1) | 58.3 |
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
| 18 | -2880.9 | -2880.7 | -1.92 | 0.85 | 0.04 | 1.96 | 0.26 | yes |

### By lead time

Scores at each lead time (lower is better; CRPS in mm). Model max is the median (5-95% range) of each draw's largest hour, to compare with the observed max.

| lead (h) | wet h | heavy h | Brier clim | Brier HRRR | Brier model | CRPS clim | CRPS HRRR | CRPS model | heavy CRPS clim | heavy CRPS HRRR | heavy CRPS model | obs max | model max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 277 | 10 | 0.111 | 0.0707 | 0.0815 | 0.243 | 0.206 | 0.251 | 0.0333 | 0.0458 | 0.092 | 25.8 | 62.1 (44.8-87.8) |
| 2 | 277 | 10 | 0.111 | 0.105 | 0.0896 | 0.243 | 0.248 | 0.213 | 0.0333 | 0.0491 | 0.0426 | 25.8 | 34 (21-55.8) |
| 3 | 277 | 10 | 0.111 | 0.112 | 0.0923 | 0.243 | 0.29 | 0.22 | 0.0333 | 0.05 | 0.0421 | 25.8 | 30.8 (20.6-47.8) |
| 6 | 277 | 10 | 0.111 | 0.12 | 0.0912 | 0.243 | 0.301 | 0.206 | 0.0333 | 0.061 | 0.0364 | 25.8 | 29.3 (19-46.2) |
| 12 | 279 | 10 | 0.111 | 0.131 | 0.0937 | 0.244 | 0.345 | 0.215 | 0.0333 | 0.0672 | 0.0326 | 25.8 | 22.3 (15.1-35.1) |
| 18 | 284 | 10 | 0.113 | 0.145 | 0.101 | 0.248 | 0.353 | 0.222 | 0.0333 | 0.0598 | 0.032 | 25.8 | 21.8 (14-37) |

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
