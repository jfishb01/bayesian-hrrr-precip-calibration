# v1.6 validation report

[← All results](../README.md) · [v1 overview](../v1/README.md)

**Modifies v1.5 to set the sd of the gamma amount to c * m^p, with p fitted at each lead instead of fixed at 0.5.** Best scores in the group (CRPS 0.195 mm, Brier 0.0876, heavy-rain CRPS 0.0318). p is 1.0-1.1 at every lead, so the spread grows in proportion to the mean as in the lognormal, but with the gamma's lighter tail. The largest draw is 211 mm vs 564 mm for v1.4 and 30 mm for v1.5. The typical max is realistic at 1 h (35 mm vs 25.8 mm observed) but low at 6-18 h (14-18 mm). Fitting p roughly doubled the leapfrog steps per draw (31 vs 15) and the fit takes 8 minutes vs 4 for v1.4

Generated 2026-12-13 23:03. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 at leads 1, 2, 3, 6, 12, 18 h; scored on 2024-06-01 to 2024-08-31.

## Summary

| version | CRPS skill | Brier skill | heavy-rain ratio (training) | largest draw (mm, observed 25.8) | draws above 51.7 mm | lag-1 ratio | fit (min) | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| raw HRRR | -0.188 | -0.026 |  | 29 |  |  |  | one value per hour, no draws |
| [v1.6](../v1.6/validation.md) | 0.200 | 0.213 | 0.73 | 211 | 3.9% |  | 10 | 6 leads; no lag-1, leads not consecutive |
| [v1.5](../v1.5/validation.md) | 0.187 | 0.211 | 0.51 | 30 | 0.0% |  | 6 | 6 leads; no lag-1, leads not consecutive |

Scores are on the leads every v1 version was fitted at (1, 2, 3, 6, 12, 18 h), so rows compare like with like. Skill is against climatology, where 0 is no better than climatology and higher is better.

- **CRPS skill** scores the whole forecast amount.
- **Brier skill** scores the chance of rain.
- **Heavy-rain ratio** is the draws' count of hours above 7.6 mm over the observed count, on the training years, so 1 is right. 2024 has too few heavy hours to tell.
- **Largest draw** is the biggest single hour in any draw over 2024. It shows how far the draws can go, not how often.
- **Draws above 51.7 mm** is the share of draws (each one simulated 2024 season at one lead) whose wettest hour tops 51.7 mm, twice the observed wettest hour. It shows how often the draws go unrealistically far and doesn't grow with the number of draws.
- **Lag-1 ratio** is the draws' correlation between consecutive hours over the observed one, so 1 is right. It needs every lead from 1 to 18 h.

## Fit health

Worst R-hat 1.0042, smallest bulk ESS 1284 and tail ESS 1553 across 60 parameters. 0 divergences, 0 draws at the max tree depth, 30.6 leapfrog steps per draw. Fit 10 min, predict 0.2 min.

## Skill by lead time

![skill by lead](images/skill_by_lead_validation.png)

Skill against climatology at each lead, with the previous version and raw HRRR. The right panel, when shown, is the share of observed hours inside the draws' 5-95% range (0.9 is right; lower means the range is too narrow).

## Extremes

Over the shared leads the largest draw is 211 mm against an observed wettest hour of 25.8 mm (217 mm with a second seed, same fit). 3.9% of draws have a wettest hour above 51.7 mm, twice the observed one (3.9% with the second seed).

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
| 1 | 277 | 10 | 0.111 | 0.0707 | 0.0681 | 0.243 | 0.206 | 0.161 | 0.0333 | 0.0458 | 0.0329 | 25.8 | 35.1 (17.7-80.4) |
| 2 | 277 | 10 | 0.111 | 0.105 | 0.085 | 0.243 | 0.248 | 0.19 | 0.0333 | 0.0491 | 0.0322 | 25.8 | 19.4 (11.9-38.9) |
| 3 | 277 | 10 | 0.111 | 0.112 | 0.0901 | 0.243 | 0.29 | 0.2 | 0.0333 | 0.05 | 0.0316 | 25.8 | 18.2 (11.6-33.2) |
| 6 | 277 | 10 | 0.111 | 0.12 | 0.0884 | 0.243 | 0.301 | 0.195 | 0.0333 | 0.061 | 0.0305 | 25.8 | 18.3 (11.7-33.2) |
| 12 | 279 | 10 | 0.111 | 0.131 | 0.0923 | 0.244 | 0.345 | 0.206 | 0.0333 | 0.0672 | 0.0315 | 25.8 | 16.1 (10.5-29.1) |
| 18 | 284 | 10 | 0.113 | 0.145 | 0.102 | 0.248 | 0.353 | 0.221 | 0.0333 | 0.0598 | 0.0324 | 25.8 | 13.7 (9.62-22.3) |

</details>
