# v1.4 validation report

[← All results](../README.md) · [v1 overview](../v1/README.md)

**Per-lead hurdle in place of the censored shifted gamma, with a logistic model for whether it rains and a lognormal for how much (the v0.5 structure). Both parts use the v1.3 blended amount with their own radar weight.** Best v1 scores so far at every lead up to 12 h (CRPS 0.163 vs 0.207 mm for v1.0 at 1 h) and the first to beat raw HRRR at 1 h on Brier, CRPS and heavy-rain CRPS. Heavy-rain CRPS beats climatology at every lead. The fit takes about 4 minutes vs 21 for v1.3, since only wet hours enter the amount part. The lognormal sigma stays at 1.0-1.1 at every lead, so radar doesn't narrow it, and the largest draws reach several hundred mm (564 mm)

Generated 2026-12-13 22:39. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 at leads 1, 2, 3, 6, 12, 18 h; scored on 2024-06-01 to 2024-08-31.

## Summary

| version | CRPS skill | Brier skill | heavy-rain ratio (training) | largest draw (mm, observed 25.8) | draws above 51.7 mm | lag-1 ratio | fit (min) | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| raw HRRR | -0.188 | -0.026 |  | 29 |  |  |  | one value per hour, no draws |
| [v1.4](../v1.4/validation.md) | 0.193 | 0.213 | 1.03 | 564 | 16.9% |  | 5 | 6 leads; no lag-1, leads not consecutive |
| [v1.3](../v1.3/validation.md) | 0.095 | 0.178 |  | 129 |  |  | 21 | 6 leads; training heavy-rain counts not saved; extremes share not saved; no lag-1, leads not consecutive |

Scores are on the leads every v1 version was fitted at (1, 2, 3, 6, 12, 18 h), so rows compare like with like. Skill is against climatology, where 0 is no better than climatology and higher is better.

- **CRPS skill** scores the whole forecast amount.
- **Brier skill** scores the chance of rain.
- **Heavy-rain ratio** is the draws' count of hours above 7.6 mm over the observed count, on the training years, so 1 is right. 2024 has too few heavy hours to tell.
- **Largest draw** is the biggest single hour in any draw over 2024. It shows how far the draws can go, not how often.
- **Draws above 51.7 mm** is the share of draws (each one simulated 2024 season at one lead) whose wettest hour tops 51.7 mm, twice the observed wettest hour. It shows how often the draws go unrealistically far and doesn't grow with the number of draws.
- **Lag-1 ratio** is the draws' correlation between consecutive hours over the observed one, so 1 is right. It needs every lead from 1 to 18 h.

## Fit health

Worst R-hat 1.0063, smallest bulk ESS 1341 and tail ESS 1375 across 54 parameters. 0 divergences, 0 draws at the max tree depth, 15 leapfrog steps per draw. Fit 5 min, predict 0.1 min.

## Skill by lead time

![skill by lead](images/skill_by_lead_validation.png)

Skill against climatology at each lead, with the previous version and raw HRRR. The right panel, when shown, is the share of observed hours inside the draws' 5-95% range (0.9 is right; lower means the range is too narrow).

## Extremes

Over the shared leads the largest draw is 564 mm against an observed wettest hour of 25.8 mm (712 mm with a second seed, same fit). 16.9% of draws have a wettest hour above 51.7 mm, twice the observed one (16.4% with the second seed).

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
| 1 | 277 | 10 | 0.111 | 0.0707 | 0.0678 | 0.243 | 0.206 | 0.163 | 0.0333 | 0.0458 | 0.0326 | 25.8 | 41.2 (19.4-128) |
| 2 | 277 | 10 | 0.111 | 0.105 | 0.0848 | 0.243 | 0.248 | 0.192 | 0.0333 | 0.0491 | 0.0328 | 25.8 | 29.1 (15.4-76.3) |
| 3 | 277 | 10 | 0.111 | 0.112 | 0.0901 | 0.243 | 0.29 | 0.204 | 0.0333 | 0.05 | 0.0323 | 25.8 | 29.4 (15.5-74.2) |
| 6 | 277 | 10 | 0.111 | 0.12 | 0.0886 | 0.243 | 0.301 | 0.196 | 0.0333 | 0.061 | 0.0302 | 25.8 | 30.6 (16-77.8) |
| 12 | 279 | 10 | 0.111 | 0.131 | 0.0922 | 0.244 | 0.345 | 0.207 | 0.0333 | 0.0672 | 0.0316 | 25.8 | 27.7 (15-69.2) |
| 18 | 284 | 10 | 0.113 | 0.145 | 0.102 | 0.248 | 0.353 | 0.222 | 0.0333 | 0.0598 | 0.032 | 25.8 | 25.5 (14-63.3) |

</details>
