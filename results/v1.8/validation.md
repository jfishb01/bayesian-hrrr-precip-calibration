# v1.8 validation report

[← All results](../README.md) · [v1 overview](../v1/README.md)

**v1.7 with predictive draws linked across lead times by a Gaussian copula. Each run's draws follow an AR(1) latent series over lead hours, with the correlation set so the draws' lag-1 correlation matches the observed one in training.** The fitted correlation is 0.70. The lag-1 correlation of the draws on 2024 is 0.59 vs 0.57 observed (0.22 for v1.7), and the chance a wet hour is followed by another is 0.54 vs 0.61 (0.29 for v1.7). Lags of 2-3 h also match, but at 6 h the draws are less correlated than observed in training (0.13 vs 0.18), so storms last a little longer than the AR(1) form allows. Hourly scores are the same as v1.7 since each hour's forecast is unchanged. CRPS of 3 h and 6 h totals improves slightly (0.534 vs 0.538 mm and 0.960 vs 0.981 mm)

Generated 2026-12-14 05:35. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 at leads 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18 h; scored on 2024-06-01 to 2024-08-31.

## Summary

| version | CRPS skill | Brier skill | heavy-rain ratio (training) | largest draw (mm, observed 25.8) | draws above 51.7 mm | lag-1 ratio | fit (min) | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| raw HRRR | -0.188 | -0.026 |  | 29 |  |  |  | one value per hour, no draws |
| [v1.8](../v1.8/validation.md) | 0.200 | 0.213 | 0.73 | 184 | 3.7% | 1.03 | 46 | 18 leads |
| [v1.7](../v1.7/validation.md) | 0.200 | 0.213 | 0.73 | 186 | 3.8% | 0.39 | 38 | 18 leads |

Scores are on the leads every v1 version was fitted at (1, 2, 3, 6, 12, 18 h), so rows compare like with like. Skill is against climatology, where 0 is no better than climatology and higher is better.

- **CRPS skill** scores the whole forecast amount.
- **Brier skill** scores the chance of rain.
- **Heavy-rain ratio** is the draws' count of hours above 7.6 mm over the observed count, on the training years, so 1 is right. 2024 has too few heavy hours to tell.
- **Largest draw** is the biggest single hour in any draw over 2024. It shows how far the draws can go, not how often.
- **Draws above 51.7 mm** is the share of draws (each one simulated 2024 season at one lead) whose wettest hour tops 51.7 mm, twice the observed wettest hour. It shows how often the draws go unrealistically far and doesn't grow with the number of draws.
- **Lag-1 ratio** is the draws' correlation between consecutive hours over the observed one, so 1 is right. It needs every lead from 1 to 18 h.

## Fit health

Worst R-hat 1.0035, smallest bulk ESS 1544 and tail ESS 1395 across 180 parameters. 0 divergences, 0 draws at the max tree depth, 31 leapfrog steps per draw. Fit 46 min, predict 1.4 min.

## Skill by lead time

![skill by lead](images/skill_by_lead_validation.png)

Skill against climatology at each lead, with the previous version and raw HRRR. The right panel, when shown, is the share of observed hours inside the draws' 5-95% range (0.9 is right; lower means the range is too narrow).

## Extremes

Over the shared leads the largest draw is 184 mm against an observed wettest hour of 25.8 mm (168 mm with a second seed, same fit). 3.7% of draws have a wettest hour above 51.7 mm, twice the observed one (3.8% with the second seed).

![wettest hour](images/wettest_hour_validation.png)

Each draw is one simulated 2024 season at a lead. The line is its typical wettest hour and the band covers 90% of draws, against the observed wettest hour (dashed).

![heavy rain ratio](images/heavy_rain_ratio_validation.png)

Hours above 7.6 mm in the draws over the observed count, so 1 is right. Each band is where the ratio could land by chance alone if the model were exactly right. The training line is the one to trust, since 2024 has only about 10 heavy hours per lead.

## Persistence across hours

![persistence](images/persistence_validation.png)

Correlation of log1p amounts between hours of the same run, observed and in the draws.

## Calibration

![reliability](images/reliability_validation.png)

Chance of rain and of heavy rain against how often it happened.

![exceedance calibration](images/exceedance_calibration_validation.png)

Calibration of the whole amount forecast, pooled over leads.

## Example paths

![example paths](images/example_paths_validation.png)

A few draws across the run with the most observed rain.

## Parameters by lead

![parameters by lead](images/parameters_by_lead_validation.png)

The parameters that set the chance of rain and the tail of the amount.

## Model notes: Copula across lead times

Correlation between consecutive hours of the latent series: rho = 0.7, chosen so the training draws' lag-1 correlation of log1p amounts matches the observations'. The other lags are a check on the AR(1) form (training window, 200 draws).

| lag (h) | observed | independent draws | copula draws |
| --- | --- | --- | --- |
| 1 | 0.56 | 0.185 | 0.56 |
| 2 | 0.347 | 0.145 | 0.364 |
| 3 | 0.276 | 0.127 | 0.264 |
| 6 | 0.18 | 0.092 | 0.13 |

## Appendix

<details><summary>Scores by lead time</summary>

Lower is better; CRPS in mm. Model max is the median (5-95% range) of each draw's wettest hour.

| lead (h) | wet h | heavy h | Brier clim | Brier HRRR | Brier model | CRPS clim | CRPS HRRR | CRPS model | heavy CRPS clim | heavy CRPS HRRR | heavy CRPS model | obs max | model max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 277 | 10 | 0.111 | 0.0707 | 0.0681 | 0.243 | 0.206 | 0.16 | 0.0333 | 0.0458 | 0.0324 | 25.8 | 34.7 (17.4-76.5) |
| 2 | 277 | 10 | 0.111 | 0.105 | 0.0851 | 0.243 | 0.248 | 0.19 | 0.0333 | 0.0491 | 0.0321 | 25.8 | 19.4 (11.6-39.3) |
| 3 | 277 | 10 | 0.111 | 0.112 | 0.09 | 0.243 | 0.29 | 0.2 | 0.0333 | 0.05 | 0.0317 | 25.8 | 18.2 (11.4-33.5) |
| 4 | 277 | 10 | 0.111 | 0.109 | 0.0911 | 0.243 | 0.298 | 0.194 | 0.0333 | 0.071 | 0.0312 | 25.8 | 19.9 (12.3-38.9) |
| 5 | 277 | 10 | 0.111 | 0.12 | 0.0894 | 0.243 | 0.297 | 0.196 | 0.0333 | 0.0608 | 0.0312 | 25.8 | 18.7 (12.1-34.8) |
| 6 | 277 | 10 | 0.111 | 0.12 | 0.0886 | 0.243 | 0.301 | 0.195 | 0.0333 | 0.061 | 0.0305 | 25.8 | 18.1 (11.7-33.5) |
| 7 | 277 | 10 | 0.111 | 0.121 | 0.0897 | 0.243 | 0.33 | 0.2 | 0.0333 | 0.0726 | 0.0308 | 25.8 | 18.9 (11.8-36.7) |
| 8 | 277 | 10 | 0.111 | 0.121 | 0.0921 | 0.243 | 0.332 | 0.203 | 0.0333 | 0.066 | 0.0319 | 25.8 | 18.7 (11.8-35.1) |
| 9 | 278 | 10 | 0.111 | 0.129 | 0.0951 | 0.244 | 0.327 | 0.205 | 0.0333 | 0.0616 | 0.0316 | 25.8 | 14.7 (10.1-24.6) |
| 10 | 278 | 10 | 0.111 | 0.129 | 0.093 | 0.244 | 0.346 | 0.201 | 0.0333 | 0.0763 | 0.0312 | 25.8 | 18.7 (11.7-34.4) |
| 11 | 278 | 10 | 0.111 | 0.133 | 0.0932 | 0.244 | 0.336 | 0.205 | 0.0333 | 0.0656 | 0.0312 | 25.8 | 17.1 (10.9-31.4) |
| 12 | 279 | 10 | 0.111 | 0.131 | 0.0923 | 0.244 | 0.345 | 0.206 | 0.0333 | 0.0672 | 0.0317 | 25.8 | 16.3 (10.5-29.2) |
| 13 | 280 | 10 | 0.112 | 0.127 | 0.0918 | 0.245 | 0.334 | 0.207 | 0.0333 | 0.0648 | 0.0319 | 25.8 | 17.2 (11-31.4) |
| 14 | 281 | 10 | 0.112 | 0.127 | 0.093 | 0.245 | 0.326 | 0.21 | 0.0333 | 0.0557 | 0.0313 | 25.8 | 17.1 (10.6-32.7) |
| 15 | 282 | 10 | 0.113 | 0.133 | 0.0957 | 0.245 | 0.351 | 0.212 | 0.0333 | 0.0758 | 0.0316 | 25.8 | 17.2 (10.8-32.6) |
| 16 | 283 | 10 | 0.113 | 0.14 | 0.101 | 0.246 | 0.384 | 0.22 | 0.0333 | 0.0732 | 0.0319 | 25.8 | 16.8 (11-30.2) |
| 17 | 284 | 10 | 0.113 | 0.137 | 0.0982 | 0.248 | 0.38 | 0.218 | 0.0333 | 0.079 | 0.0319 | 25.8 | 15.3 (10.3-26.8) |
| 18 | 284 | 10 | 0.113 | 0.145 | 0.101 | 0.248 | 0.353 | 0.221 | 0.0333 | 0.0598 | 0.0324 | 25.8 | 13.6 (9.53-21.5) |

</details>
