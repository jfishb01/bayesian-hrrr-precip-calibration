# v1.5 validation report

[← All results](../README.md) · [v1 overview](../v1/README.md)

**Modifies v1.4 to use gamma amounts in place of lognormal, with mean m and sd c * sqrt(m) as in v0.8.** Scores almost the same as v1.4 (CRPS 0.199 vs 0.197 mm) but the amounts are far too narrow. The typical max is 12-13 mm at every lead vs 25.8 mm observed and the largest draw is 30 mm. Hours above 7.6 mm are under-predicted by about half even in the training years, so the gamma's tail is the wrong shape for hourly amounts and not just a difference between years. The prior predictive is much better behaved than v1.4's (largest draw ~3,700 mm vs ~3e10 mm)

Generated 2026-12-13 22:49. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 at leads 1, 2, 3, 6, 12, 18 h; scored on 2024-06-01 to 2024-08-31.

## Summary

| version | CRPS skill | Brier skill | heavy-rain ratio (training) | largest draw (mm, observed 25.8) | draws above 51.7 mm | lag-1 ratio | fit (min) | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| raw HRRR | -0.188 | -0.026 |  | 29 |  |  |  | one value per hour, no draws |
| [v1.5](../v1.5/validation.md) | 0.187 | 0.211 | 0.51 | 30 | 0.0% |  | 6 | 6 leads; no lag-1, leads not consecutive |
| [v1.4](../v1.4/validation.md) | 0.193 | 0.213 | 1.03 | 564 | 16.9% |  | 5 | 6 leads; no lag-1, leads not consecutive |

Scores are on the leads every v1 version was fitted at (1, 2, 3, 6, 12, 18 h), so rows compare like with like. Skill is against climatology, where 0 is no better than climatology and higher is better.

- **CRPS skill** scores the whole forecast amount.
- **Brier skill** scores the chance of rain.
- **Heavy-rain ratio** is the draws' count of hours above 7.6 mm over the observed count, on the training years, so 1 is right. 2024 has too few heavy hours to tell.
- **Largest draw** is the biggest single hour in any draw over 2024. It shows how far the draws can go, not how often.
- **Draws above 51.7 mm** is the share of draws (each one simulated 2024 season at one lead) whose wettest hour tops 51.7 mm, twice the observed wettest hour. It shows how often the draws go unrealistically far and doesn't grow with the number of draws.
- **Lag-1 ratio** is the draws' correlation between consecutive hours over the observed one, so 1 is right. It needs every lead from 1 to 18 h.

## Fit health

Worst R-hat 1.0032, smallest bulk ESS 1583 and tail ESS 1586 across 54 parameters. 0 divergences, 0 draws at the max tree depth, 15 leapfrog steps per draw. Fit 6 min, predict 0.2 min.

## Skill by lead time

![skill by lead](images/skill_by_lead_validation.png)

Skill against climatology at each lead, with the previous version and raw HRRR. The right panel, when shown, is the share of observed hours inside the draws' 5-95% range (0.9 is right; lower means the range is too narrow).

## Extremes

Over the shared leads the largest draw is 30 mm against an observed wettest hour of 25.8 mm (32 mm with a second seed, same fit). 0.0% of draws have a wettest hour above 51.7 mm, twice the observed one (0.0% with the second seed).

![wettest hour](images/wettest_hour_validation.png)

Each draw is one simulated 2024 season at a lead. The line is its typical wettest hour and the band covers 90% of draws, against the observed wettest hour (dashed).

![heavy rain ratio](images/heavy_rain_ratio_validation.png)

Hours above 7.6 mm in the draws over the observed count, so 1 is right. Each band is where the ratio could land by chance alone if the model were exactly right. The training line is the one to trust, since 2024 has only about 10 heavy hours per lead.

## Calibration

![reliability](images/reliability_validation.png)

Chance of rain and of heavy rain against how often it happened.

![exceedance calibration](images/exceedance_calibration_validation.png)

Calibration of the whole amount forecast, pooled over leads.

## Parameters by lead

![parameters by lead](images/parameters_by_lead_validation.png)

The parameters that set the chance of rain and the tail of the amount.

## Appendix

<details><summary>Scores by lead time</summary>

Lower is better; CRPS in mm. Model max is the median (5-95% range) of each draw's wettest hour.

| lead (h) | wet h | heavy h | Brier clim | Brier HRRR | Brier model | CRPS clim | CRPS HRRR | CRPS model | heavy CRPS clim | heavy CRPS HRRR | heavy CRPS model | obs max | model max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 277 | 10 | 0.111 | 0.0707 | 0.0684 | 0.243 | 0.206 | 0.162 | 0.0333 | 0.0458 | 0.0313 | 25.8 | 12.9 (9.48-18.9) |
| 2 | 277 | 10 | 0.111 | 0.105 | 0.085 | 0.243 | 0.248 | 0.193 | 0.0333 | 0.0491 | 0.0328 | 25.8 | 11.8 (8.74-17.1) |
| 3 | 277 | 10 | 0.111 | 0.112 | 0.0903 | 0.243 | 0.29 | 0.205 | 0.0333 | 0.05 | 0.0327 | 25.8 | 11.8 (8.85-17) |
| 6 | 277 | 10 | 0.111 | 0.12 | 0.0888 | 0.243 | 0.301 | 0.2 | 0.0333 | 0.061 | 0.0324 | 25.8 | 12.2 (9.16-17.6) |
| 12 | 279 | 10 | 0.111 | 0.131 | 0.0925 | 0.244 | 0.345 | 0.209 | 0.0333 | 0.0672 | 0.0328 | 25.8 | 11.6 (8.77-16.8) |
| 18 | 284 | 10 | 0.113 | 0.145 | 0.102 | 0.248 | 0.353 | 0.223 | 0.0333 | 0.0598 | 0.033 | 25.8 | 11.5 (8.61-16.6) |

</details>
