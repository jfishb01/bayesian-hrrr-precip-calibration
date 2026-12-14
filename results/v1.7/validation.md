# v1.7 validation report

[← All results](../README.md) · [v1 overview](../v1/README.md)

**v1.6 fitted at every lead time from 1 to 18 h instead of six of them.** The model beats raw HRRR and climatology at every lead, with CRPS rising from 0.161 mm at 1 h to 0.221 mm at 18 h. Scores at the shared leads match v1.6, as expected without pooling. The fit takes 23 minutes for 180 parameters with no divergences. Each hour is drawn independently, so draws jump around from one hour to the next. The lag-1 correlation of the draws is 0.22 vs 0.57 observed, and the chance that a wet hour is followed by another is 0.29 vs 0.61 (see the example paths)

Generated 2026-12-13 23:49. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 at leads 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18 h; scored on 2024-06-01 to 2024-08-31.

## Summary

| version | CRPS skill | Brier skill | heavy-rain ratio (training) | largest draw (mm, observed 25.8) | draws above 51.7 mm | lag-1 ratio | fit (min) | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| raw HRRR | -0.188 | -0.026 |  | 29 |  |  |  | one value per hour, no draws |
| [v1.7](../v1.7/validation.md) | 0.200 | 0.213 | 0.73 | 186 | 3.8% | 0.39 | 38 | 18 leads |
| [v1.6](../v1.6/validation.md) | 0.200 | 0.213 | 0.73 | 211 | 3.9% |  | 10 | 6 leads; no lag-1, leads not consecutive |

Scores are on the leads every v1 version was fitted at (1, 2, 3, 6, 12, 18 h), so rows compare like with like. Skill is against climatology, where 0 is no better than climatology and higher is better.

- **CRPS skill** scores the whole forecast amount.
- **Brier skill** scores the chance of rain.
- **Heavy-rain ratio** is the draws' count of hours above 7.6 mm over the observed count, on the training years, so 1 is right. 2024 has too few heavy hours to tell.
- **Largest draw** is the biggest single hour in any draw over 2024. It shows how far the draws can go, not how often.
- **Draws above 51.7 mm** is the share of draws (each one simulated 2024 season at one lead) whose wettest hour tops 51.7 mm, twice the observed wettest hour. It shows how often the draws go unrealistically far and doesn't grow with the number of draws.
- **Lag-1 ratio** is the draws' correlation between consecutive hours over the observed one, so 1 is right. It needs every lead from 1 to 18 h.

## Fit health

Worst R-hat 1.0035, smallest bulk ESS 1544 and tail ESS 1395 across 180 parameters. 0 divergences, 0 draws at the max tree depth, 31 leapfrog steps per draw. Fit 38 min, predict 0.8 min.

## Skill by lead time

![skill by lead](images/skill_by_lead_validation.png)

Skill against climatology at each lead, with the previous version and raw HRRR. The right panel, when shown, is the share of observed hours inside the draws' 5-95% range (0.9 is right; lower means the range is too narrow).

## Extremes

Over the shared leads the largest draw is 186 mm against an observed wettest hour of 25.8 mm (207 mm with a second seed, same fit). 3.8% of draws have a wettest hour above 51.7 mm, twice the observed one (3.8% with the second seed).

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

## Appendix

<details><summary>Scores by lead time</summary>

Lower is better; CRPS in mm. Model max is the median (5-95% range) of each draw's wettest hour.

| lead (h) | wet h | heavy h | Brier clim | Brier HRRR | Brier model | CRPS clim | CRPS HRRR | CRPS model | heavy CRPS clim | heavy CRPS HRRR | heavy CRPS model | obs max | model max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 277 | 10 | 0.111 | 0.0707 | 0.0681 | 0.243 | 0.206 | 0.161 | 0.0333 | 0.0458 | 0.0327 | 25.8 | 34.8 (17.5-77.9) |
| 2 | 277 | 10 | 0.111 | 0.105 | 0.0851 | 0.243 | 0.248 | 0.19 | 0.0333 | 0.0491 | 0.0322 | 25.8 | 19.6 (11.8-38.7) |
| 3 | 277 | 10 | 0.111 | 0.112 | 0.0902 | 0.243 | 0.29 | 0.201 | 0.0333 | 0.05 | 0.0317 | 25.8 | 18.1 (11.4-32.4) |
| 4 | 277 | 10 | 0.111 | 0.109 | 0.0911 | 0.243 | 0.298 | 0.194 | 0.0333 | 0.071 | 0.0312 | 25.8 | 19.8 (12.3-38.9) |
| 5 | 277 | 10 | 0.111 | 0.12 | 0.0893 | 0.243 | 0.297 | 0.196 | 0.0333 | 0.0608 | 0.0313 | 25.8 | 18.8 (11.9-35.3) |
| 6 | 277 | 10 | 0.111 | 0.12 | 0.0884 | 0.243 | 0.301 | 0.195 | 0.0333 | 0.061 | 0.0305 | 25.8 | 17.9 (11.6-34.1) |
| 7 | 277 | 10 | 0.111 | 0.121 | 0.0897 | 0.243 | 0.33 | 0.2 | 0.0333 | 0.0726 | 0.0308 | 25.8 | 19 (11.8-36.6) |
| 8 | 277 | 10 | 0.111 | 0.121 | 0.0922 | 0.243 | 0.332 | 0.203 | 0.0333 | 0.066 | 0.0319 | 25.8 | 18.8 (11.8-35.5) |
| 9 | 278 | 10 | 0.111 | 0.129 | 0.095 | 0.244 | 0.327 | 0.205 | 0.0333 | 0.0616 | 0.0315 | 25.8 | 14.6 (10.2-23.8) |
| 10 | 278 | 10 | 0.111 | 0.129 | 0.093 | 0.244 | 0.346 | 0.201 | 0.0333 | 0.0763 | 0.0312 | 25.8 | 18.4 (11.6-34.3) |
| 11 | 278 | 10 | 0.111 | 0.133 | 0.0933 | 0.244 | 0.336 | 0.205 | 0.0333 | 0.0656 | 0.0312 | 25.8 | 17 (11-30.6) |
| 12 | 279 | 10 | 0.111 | 0.131 | 0.0924 | 0.244 | 0.345 | 0.206 | 0.0333 | 0.0672 | 0.0316 | 25.8 | 16.1 (10.6-28.5) |
| 13 | 280 | 10 | 0.112 | 0.127 | 0.0919 | 0.245 | 0.334 | 0.208 | 0.0333 | 0.0648 | 0.0318 | 25.8 | 16.9 (10.9-31.6) |
| 14 | 281 | 10 | 0.112 | 0.127 | 0.0931 | 0.245 | 0.326 | 0.21 | 0.0333 | 0.0557 | 0.0314 | 25.8 | 17 (10.6-33) |
| 15 | 282 | 10 | 0.113 | 0.133 | 0.0957 | 0.245 | 0.351 | 0.212 | 0.0333 | 0.0758 | 0.0316 | 25.8 | 17 (10.8-33.5) |
| 16 | 283 | 10 | 0.113 | 0.14 | 0.101 | 0.246 | 0.384 | 0.22 | 0.0333 | 0.0732 | 0.032 | 25.8 | 16.9 (11-30.5) |
| 17 | 284 | 10 | 0.113 | 0.137 | 0.0984 | 0.248 | 0.38 | 0.219 | 0.0333 | 0.079 | 0.032 | 25.8 | 15.4 (10.4-26.6) |
| 18 | 284 | 10 | 0.113 | 0.145 | 0.102 | 0.248 | 0.353 | 0.221 | 0.0333 | 0.0598 | 0.0324 | 25.8 | 13.7 (9.65-21.9) |

</details>
