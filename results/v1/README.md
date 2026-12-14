# v1: Single cell, 1-18 h lead times

[← All results](../README.md) · Built from each version's saved scores by `python model_harness.py --index-only`.

v1.8 is the recommended model. The censored shifted gamma versions (v1.0-v1.3) could not use HRRR's short-lead skill, since one distribution set both the chance of rain and the amount. The per-lead hurdles (v1.4-v1.8) separate the two, beat v1.0 at every lead up to 12 h and beat raw HRRR at 1 h, and fit several times faster. Among the hurdles, v1.6's gamma with a fitted spread scores best and has the most realistic range of hourly amounts. v1.7 fits it at every lead from 1 to 18 h and v1.8 links its draws across lead times so each draw rises and falls like an observed storm. The extremes are still off at both ends. At 1 h about 1 in 20 draws has a wettest hour of 77 mm or more against 25.8 mm observed, and beyond 2 h the draws have about 30% too few heavy hours in training (heavy-rain ratio about 0.7)

## Leaderboard

Scores are on the leads every v1 version was fitted at (1, 2, 3, 6, 12, 18 h), so rows compare like with like. Skill is against climatology, where 0 is no better than climatology and higher is better.

- **CRPS skill** scores the whole forecast amount.
- **Brier skill** scores the chance of rain.
- **Heavy-rain ratio** is the draws' count of hours above 7.6 mm over the observed count, on the training years, so 1 is right. 2024 has too few heavy hours to tell.
- **Largest draw** is the biggest single hour in any draw over 2024. It shows how far the draws can go, not how often.
- **Draws above 51.7 mm** is the share of draws (each one simulated 2024 season at one lead) whose wettest hour tops 51.7 mm, twice the observed wettest hour. It shows how often the draws go unrealistically far and doesn't grow with the number of draws.
- **Lag-1 ratio** is the draws' correlation between consecutive hours over the observed one, so 1 is right. It needs every lead from 1 to 18 h.

| version | CRPS skill | Brier skill | heavy-rain ratio (training) | largest draw (mm, observed 25.8) | draws above 51.7 mm | lag-1 ratio | fit (min) | notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| raw HRRR | -0.188 | -0.026 |  | 29 |  |  |  | one value per hour, no draws |
| [v1.8](../v1.8/validation.md) | 0.200 | 0.213 | 0.73 | 184 | 3.7% | 1.03 | 46 | 18 leads |
| [v1.7](../v1.7/validation.md) | 0.200 | 0.213 | 0.73 | 186 | 3.8% | 0.39 | 38 | 18 leads |
| [v1.6](../v1.6/validation.md) | 0.200 | 0.213 | 0.73 | 211 | 3.9% |  | 10 | 6 leads; no lag-1, leads not consecutive |
| [v1.5](../v1.5/validation.md) | 0.187 | 0.211 | 0.51 | 30 | 0.0% |  | 6 | 6 leads; no lag-1, leads not consecutive |
| [v1.4](../v1.4/validation.md) | 0.193 | 0.213 | 1.03 | 564 | 16.9% |  | 5 | 6 leads; no lag-1, leads not consecutive |
| [v1.3](../v1.3/validation.md) | 0.095 | 0.178 |  | 129 |  |  | 21 | 6 leads; training heavy-rain counts not saved; extremes share not saved; no lag-1, leads not consecutive |
| [v1.2](../v1.2/validation.md) | 0.030 | 0.183 |  | 238 |  |  |  | 6 leads; training heavy-rain counts not saved; extremes share not saved; no lag-1, leads not consecutive; fit time not saved |
| [v1.0](../v1.0/validation.md) | 0.134 | 0.178 |  | 96 |  |  |  | 6 leads; training heavy-rain counts not saved; extremes share not saved; no lag-1, leads not consecutive; fit time not saved |

## Skill by lead time

![skill by lead](images/skill_by_lead.png)

Skill against climatology at each lead (higher is better), with raw HRRR dashed. The right panel, for versions that saved it, is the share of observed hours inside the draws' 5-95% range (0.9 is right).

## Extremes

![wettest hour](images/wettest_hour.png)

Each draw is one simulated 2024 season at a lead. The line is its typical wettest hour and the band covers 90% of draws, against the observed wettest hour (dashed).

![heavy rain ratio](images/heavy_rain_ratio.png)

Hours above 7.6 mm in the draws over the observed count, so 1 is right. Each band is where the ratio could land by chance alone if the model were exactly right. The training line is the one to trust, since 2024 has only about 10 heavy hours per lead.

## Persistence across hours

![persistence](images/persistence.png)

Correlation of log1p amounts between hours of the same run, observed and in the draws. Only versions fitted at every lead have it.

## Parameters by lead

![parameters by lead](../v1.8/images/parameters_by_lead_validation.png)

v1.8's parameters that set the chance of rain and the tail of the amount.
