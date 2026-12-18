# v2.8 validation report

[← All results](../README.md)

**Modifies v2.6 to link the predictive draws across cells with a Gaussian copula, so each hour's draws have realistic storm sizes and block totals. The correlation between cells d km apart is exp(-(d / L)^a), with L and a chosen after the fit so the training draws' correlation by distance matches the observations'.** The fitted copula is exp(-(d / 49 km)^1.3). Smaller powers can't reach the observed 0.94 correlation at 3 km and a power of 2 breaks the Cholesky, so a runs from 1.0 to 1.5. The draws now match observed correlation within 0.02 from 3 to 17 km, against about 0.26 for v2.6's independent draws. Each cell's scores are unchanged (block Brier 0.0729, CRPS 0.176 mm). The block mean goes from no better than climatology to a skill of +0.236 (+0.168 to +0.294), the variogram skill from -0.276 to +0.263, and hours with 13 or more cells wet from 0.50 to 0.87 times observed. 95% of block means fall inside the draws' 90% range, a little wide. The block's typical wettest hour falls from 32 to 22 mm against 39 mm observed, since linked cells give fewer separate chances at a big value and the gamma's tail is light. Rain from one hour to the next still correlates less than observed, which the time copula in v3 should fix

Generated 2026-12-17 16:04. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 over a 5 x 5 block of cells around the focal cell at lead 12 h; scored on 2024-06-01 to 2024-08-31, with v2.6 (the version it modifies) for comparison. In every figure, black is observed, teal is v2.8 and blue is v2.6, as in the v1 reports. All scores are for 2024 unless marked training.

## Summary

- **Per-cell Brier skill is 0.283**, against 0.283 for v2.6. The change is +0.000 (90% interval -0.003 to +0.005), within chance.
- **Per-cell CRPS skill is 0.220**, against 0.220 for v2.6. The change is +0.000 (90% interval -0.005 to +0.002), within chance.
- **The block mean is better than climatology.** Its skill is +0.236 (90% interval +0.168 to +0.294), where above 0 is the target. 95% of hours fall inside the draws' 90% range against a target of 90%. 0% fall below it and 4% above it. The change from v2.6 is +0.211 (+0.169 to +0.264), larger than chance.
- **Heavy hours are 0.70 times the observed count** above 7.6 mm in 2024 (90% interval 0.48 to 1.17) and 0.73 times in training (0.54 to 1.00), where 1 is the target. 2024's heavy hours come from few storms, so its interval is wide.
- **Cells move together as observed, but hours less so.** Rain at cells 3 km apart correlates at 0.95 in the draws against 0.96 observed, and from one hour to the next at 0.33 against 0.58.

Intervals come from resampling whole days of 2024, so storms that span many cells and hours count once per day rather than once per hour.

### Scorecard

Each column is model over observed, so 1 is right, except the last two, where 0.90 is right. The first three are counts of hours, the next three how strongly rain at nearby cells and successive hours moves together.

| version | hours > 7.6 mm | hours with rain in the block | hours with 13+ cells wet | correlation at 3 km | lag-1 correlation | wet spells of 3 h or more | inside 90% range, single cell | inside 90% range, block mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v2.8 | 0.70 | 0.96 | 0.87 | 0.99 | 0.56 | 0.39 | 0.97 | 0.95 |
| v2.6 | 0.69 | 2.74 | 0.50 | 0.32 | 0.56 | 0.39 | 0.97 | 0.76 |
| target | 1 | 1 | 1 | 1 | 1 | 1 | 0.90 | 0.90 |

## Fit health

Worst R-hat 1.0046, smallest bulk ESS 878 and tail ESS 1495 across 91 parameters. 0 divergences, 0 draws at the max tree depth, 25 leapfrog steps per draw. Fit 65 min, predict 11.8 min.

## Scores

### Focal cell

The focal cell at 12 h, with v1.8 (fitted to this cell alone) for comparison. Skill is against climatology, where 0 is no better and 1 is perfect. 2,191 hours, 10 of them above 7.6 mm, wettest 25.8 mm.

| forecast | Brier | CRPS (mm) | heavy-rain CRPS, > 7.6 mm (mm) | Brier skill | CRPS skill | heavy-rain CRPS skill |
| --- | --- | --- | --- | --- | --- | --- |
| climatology | 0.1115 | 0.244 | 0.0333 | 0 | 0 | 0 |
| raw HRRR | 0.1314 | 0.345 | 0.0672 | -0.179 | -0.413 | -1.020 |
| v1.8 (this cell alone) | 0.0923 | 0.206 | 0.0317 | +0.172 | +0.159 | +0.048 |
| v2.6 | 0.0814 | 0.190 | 0.0308 | +0.270 | +0.222 | +0.076 |
| v2.8 | 0.0813 | 0.190 | 0.0308 | +0.271 | +0.222 | +0.073 |

### Whole block

All 25 cells pooled. 54,775 hours, 288 of them above 7.6 mm, wettest 39.2 mm.

| forecast | Brier | CRPS (mm) | heavy-rain CRPS, > 7.6 mm (mm) | Brier skill | CRPS skill | heavy-rain CRPS skill |
| --- | --- | --- | --- | --- | --- | --- |
| climatology | 0.1016 | 0.226 | 0.0306 | 0 | 0 | 0 |
| raw HRRR | 0.1222 | 0.335 | 0.0734 | -0.202 | -0.482 | -1.403 |
| v2.6 | 0.0729 | 0.176 | 0.0286 | +0.283 | +0.220 | +0.063 |
| v2.8 | 0.0729 | 0.176 | 0.0287 | +0.283 | +0.220 | +0.062 |

### Largest hours

Typical max is the median (and 5-95% range) of each draw's wettest hour, comparable to the observed wettest hour. Largest is the biggest value in any draw, and for climatology the wettest training hour. For the block, both are over all 25 cells. The last column of each pair is the share of draws whose wettest hour at a cell is more than twice that cell's observed wettest hour, which flags a runaway tail (30% for v2.1). It comes from the 200 saved draws, the rest from all draws.

|  | focal, typical max (mm) | focal, largest (mm) | focal, draws above 2x observed max | block, typical max (mm) | block, largest (mm) | block, draws above 2x observed max |
| --- | --- | --- | --- | --- | --- | --- |
| Observed | 25.8 |  |  | 39.2 |  |  |
| Raw HRRR | 18.1 | 18.1 |  | 41.7 | 41.7 |  |
| v1.8 (this cell alone) | 16.3 (10.5-29.2) | 73.7 |  |  |  |  |
| v2.6 | 18.5 (12.0-32.0) | 79.9 | 0.0% | 32.2 (24.5-46.9) | 88.0 | 0.8% |
| v2.8 | 18.2 (12.0-32.5) | 63.2 | 1.0% | 22.4 (15.3-37.1) | 76.8 | 1.0% |
| Climatology |  | 19.9 |  |  | 27.0 |  |

## Per cell

Skill against climatology at each cell of the 5 x 5 block, with the focal cell outlined and north up. Blue is better than climatology and red worse. The scale is fixed at -0.5 to +0.5 in every report, so maps from different versions can be compared directly. Versions differ by a few hundredths, which this scale can't show, so the right-hand maps give the change from v2.6 on their own fixed scale of -0.05 to +0.05.

![Skill by cell](images/cell_skill_validation.png)

### Heavy rain

The left panel shows the draws' count of hours above 7.6 mm over the observed count, where 1 is right, with 90% intervals from resampling whole days. The right panel shows each cell's wettest hour of 2024 against the draws' wettest hour at that cell.

![Heavy rain](images/tail_validation.png)

## Across cells

These are what a spatial copula should improve. A version without one draws each cell independently given the forecasts, so its draws only move together through the shared HRRR and radar inputs.

### How rain moves together

Correlation of log1p amounts between two cells, by the distance between them, over the hours with rain somewhere in the block.

![Correlation by distance](images/correlation_validation.png)

### Storm size

Hours with at least k of the 25 cells wet or heavy at once. Independent draws scatter rain over a few cells at a time, so they have too many hours with rain at one or two cells and too few with rain across the block.

![Storm size](images/storm_size_validation.png)

### Spread

How often the observation falls below, inside and above the draws' 90% range. Rain can't fall below 0 and most hours are dry, so a single cell's 5th percentile is nearly always 0 and almost nothing falls below it. For single cells the check is the share above. The block mean can miss on both sides. It falls below the range in dry hours when the draws nearly always put a little rain somewhere in the block, and above it in storms when the draws can't produce rain across the whole block at once.

| version | single cell, below | single cell, inside | single cell, above | block mean, below | block mean, inside | block mean, above |
| --- | --- | --- | --- | --- | --- | --- |
| v2.8 | 0.000 | 0.968 | 0.032 | 0.003 | 0.955 | 0.042 |
| v2.6 | 0.000 | 0.967 | 0.033 | 0.169 | 0.759 | 0.072 |
| target | 0.05 | 0.90 | 0.05 | 0.05 | 0.90 | 0.05 |

### Block mean and variogram score

The block mean is the rain over the whole 225 km² block each hour. The watershed itself is only 9.6 km², about one cell, so the focal-cell scores already stand for it. The block mean matters for larger catchments and grows with the block. The variogram score (Scheuerer and Hamill 2015) compares how different each pair of cells is in the draws and in the observations, weighted by one over the distance between them. Both skills are against climatology, whose members are whole observed hours and so have the right spatial pattern by construction.

| forecast | block-mean CRPS (mm) | skill | variogram score | skill |
| --- | --- | --- | --- | --- |
| climatology | 0.224 | 0 | 12.76 | 0 |
| raw HRRR |  |  | 20.02 | -0.569 |
| v2.6 | 0.219 | +0.025 | 16.28 | -0.276 |
| v2.8 | 0.171 | +0.236 | 9.40 | +0.263 |

## Across time

Successive hours at a cell, from successive HRRR runs at the 12 h lead. These are what a copula across time should improve.

![Across time](images/time_validation.png)

## Diagnostics

### By HRRR amount

Why the model misfits, rather than how well it scores. Model over observed for three parts of the forecast, split by the HRRR amount at the cell, on a log scale where 1 is right, with 90% intervals from resampling whole days. Training is the main series, since it has about twice the storms of 2024, and 2024 (open) is the check. Training is where the model was fitted, so misfit there won't go away with more data.

Hours where HRRR is dry at the cell are split by the largest HRRR amount within 5 cells (15 km) in the same hour, the neighbourhood v2.4 uses. "Rain nearby" means at least 0.1 mm there, so HRRR has a storm close by. "Dry nearby" means none, so any rain is a storm HRRR missed. The day counts under the right-hand panel are the training days with an observed heavy hour in each band. Few storms sit behind those points, so a single storm can move them a long way.

![By HRRR amount](images/hrrr_bands_validation.png)

<details><summary>Values behind the figure, training</summary>

Each column is model / observed.

| HRRR (mm) | hours | days with heavy rain | chance of rain | wet-hour mean (mm) | share of wet hours > 7.6 mm |
| --- | --- | --- | --- | --- | --- |
| 0, dry nearby | 121,867 | 15 | 0.025 / 0.027 | 1.38 / 1.55 | 0.008 / 0.036 |
| 0, rain nearby | 7,232 | 7 | 0.158 / 0.153 | 1.71 / 1.59 | 0.014 / 0.041 |
| trace to 0.1 | 16,138 | 12 | 0.193 / 0.215 | 1.70 / 1.39 | 0.015 / 0.015 |
| 0.1-1 | 10,580 | 17 | 0.388 / 0.398 | 1.76 / 1.63 | 0.018 / 0.020 |
| 1-3 | 4,304 | 20 | 0.520 / 0.550 | 2.30 / 2.37 | 0.041 / 0.058 |
| 3-10 | 2,555 | 17 | 0.587 / 0.615 | 2.82 / 2.64 | 0.072 / 0.061 |
| above 10 | 474 | 4 | 0.666 / 0.652 | 3.47 / 2.39 | 0.108 / 0.016 |

</details>

<details><summary>Values behind the figure, 2024</summary>

| HRRR (mm) | hours | days with heavy rain | chance of rain | wet-hour mean (mm) | share of wet hours > 7.6 mm |
| --- | --- | --- | --- | --- | --- |
| 0, dry nearby | 39,487 | 3 | 0.024 / 0.032 | 1.35 / 1.41 | 0.006 / 0.024 |
| 0, rain nearby | 2,580 | 3 | 0.152 / 0.212 | 1.77 / 2.47 | 0.019 / 0.075 |
| trace to 0.1 | 5,716 | 5 | 0.188 / 0.208 | 1.73 / 1.33 | 0.018 / 0.018 |
| 0.1-1 | 4,144 | 8 | 0.388 / 0.378 | 1.79 / 1.50 | 0.021 / 0.011 |
| 1-3 | 1,599 | 5 | 0.535 / 0.536 | 2.48 / 1.99 | 0.055 / 0.016 |
| 3-10 | 923 | 7 | 0.610 / 0.675 | 3.10 / 3.97 | 0.089 / 0.122 |
| above 10 | 326 | 5 | 0.698 / 0.748 | 4.33 / 6.92 | 0.167 / 0.365 |

</details>
