# v2.5 validation report

[← All results](../README.md)

**Modifies v2.4 to replace the 15 km neighbourhood max with seven neighbourhood predictors in both parts, the HRRR max and the share of cells with 1 mm or more in three rings (within 15 km, 15-45 km and 45-114 km) and the distance to the nearest HRRR rain (0.1 mm or more), standardized and entered through a QR decomposition.** Scores improve more than in any earlier v2 step. Block Brier drops from 0.0808 to 0.0737 (9%), block CRPS from 0.186 to 0.177 mm and focal CRPS from 0.203 to 0.191 mm. The chance of rain now matches the observed rate across the HRRR bands. When the cell's HRRR is dry the draws give 0.91 times the observed rain in training (1.36 for v2.4), and at 0.1-1 mm they give 1.12 times (0.77 for v2.4). The distance to the nearest HRRR rain carries most of the chance of rain (-0.90 per sd), with the outer ring's max (+0.50) and wet share (+0.37) next, and the cell's own blend drops from 0.65 to 0.17. The inner maxima come out negative (-0.17 and -0.10) because they overlap with the distance. For the amount the outer ring's max matters most (+0.22). The tail isn't helped. The heavy-rain ratio is 0.69 (0.72 for v2.4), and when the cell's HRRR is dry only 0.6% of the draws' wet hours go above 7.6 mm vs 3.6% observed. The outer ring stops at 114 km because that is all the 40-cell HRRR cache holds around every block cell. Stan's random starting values left two chains of the quick fit stuck for most of warmup, so the model sets its own starting values near the data. The fit takes 3 hours vs 55 minutes for v2.4

Generated 2026-12-17 02:46. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 over a 5 x 5 block of cells around the focal cell at lead 12 h; scored on 2024-06-01 to 2024-08-31, with v2.4 (the version it modifies) for comparison. In every figure, black is observed, teal is v2.5 and blue is v2.4, as in the v1 reports. All scores are for 2024 unless marked training.

## Summary

- **Per-cell Brier skill is 0.275**, against 0.205 for v2.4. The change is +0.070 (90% interval +0.035 to +0.109), larger than chance.
- **Per-cell CRPS skill is 0.219**, against 0.177 for v2.4. The change is +0.041 (90% interval +0.016 to +0.070), larger than chance.
- **The block mean is no better than climatology.** Its skill is +0.019 (90% interval -0.095 to +0.111), where above 0 is the target. 77% of hours fall inside the draws' 90% range against a target of 90%. 16% fall below it, mostly dry hours where the draws still put rain somewhere, and 7% above it. The change from v2.4 is +0.074 (+0.026 to +0.137), larger than chance.
- **Heavy hours are 0.69 times the observed count** above 7.6 mm in 2024 (90% interval 0.48 to 1.16) and 0.73 times in training (0.54 to 1.02), where 1 is the target. 2024's heavy hours come from few storms, so its interval is wide.
- **Cells and hours move together less than observed.** Rain at cells 3 km apart correlates at 0.31 in the draws against 0.96 observed, and from one hour to the next at 0.31 against 0.58.

Intervals come from resampling whole days of 2024, so storms that span many cells and hours count once per day rather than once per hour.

### Scorecard

Each column is model over observed, so 1 is right, except the last two, where 0.90 is right. The first three are counts of hours, the next three how strongly rain at nearby cells and successive hours moves together.

| version | hours > 7.6 mm | hours with rain in the block | hours with 13+ cells wet | correlation at 3 km | lag-1 correlation | wet spells of 3 h or more | inside 90% range, single cell | inside 90% range, block mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| v2.5 | 0.69 | 2.93 | 0.48 | 0.32 | 0.54 | 0.36 | 0.97 | 0.77 |
| v2.4 | 0.72 | 3.81 | 0.39 | 0.30 | 0.40 | 0.26 | 0.96 | 0.78 |
| target | 1 | 1 | 1 | 1 | 1 | 1 | 0.90 | 0.90 |

## Fit health

Worst R-hat 1.0056, smallest bulk ESS 660 and tail ESS 1264 across 77 parameters. 0 divergences, 0 draws at the max tree depth, 22.5 leapfrog steps per draw. Fit 165 min, predict 1.9 min.

## Scores

### Focal cell

The focal cell at 12 h, with v1.8 (fitted to this cell alone) for comparison. Skill is against climatology, where 0 is no better and 1 is perfect. 2,191 hours, 10 of them above 7.6 mm, wettest 25.8 mm.

| forecast | Brier | CRPS (mm) | heavy-rain CRPS, > 7.6 mm (mm) | Brier skill | CRPS skill | heavy-rain CRPS skill |
| --- | --- | --- | --- | --- | --- | --- |
| climatology | 0.1115 | 0.244 | 0.0333 | 0 | 0 | 0 |
| raw HRRR | 0.1314 | 0.345 | 0.0672 | -0.179 | -0.413 | -1.020 |
| v1.8 (this cell alone) | 0.0923 | 0.206 | 0.0317 | +0.172 | +0.159 | +0.048 |
| v2.4 | 0.0901 | 0.203 | 0.0313 | +0.192 | +0.171 | +0.059 |
| v2.5 | 0.0822 | 0.191 | 0.0307 | +0.262 | +0.221 | +0.078 |

### Whole block

All 25 cells pooled. 54,775 hours, 288 of them above 7.6 mm, wettest 39.2 mm.

| forecast | Brier | CRPS (mm) | heavy-rain CRPS, > 7.6 mm (mm) | Brier skill | CRPS skill | heavy-rain CRPS skill |
| --- | --- | --- | --- | --- | --- | --- |
| climatology | 0.1016 | 0.226 | 0.0306 | 0 | 0 | 0 |
| raw HRRR | 0.1222 | 0.335 | 0.0734 | -0.202 | -0.482 | -1.403 |
| v2.4 | 0.0808 | 0.186 | 0.0290 | +0.205 | +0.177 | +0.051 |
| v2.5 | 0.0737 | 0.176 | 0.0286 | +0.275 | +0.219 | +0.066 |

### Largest hours

Typical max is the median (and 5-95% range) of each draw's wettest hour, comparable to the observed wettest hour. Largest is the biggest value in any draw, and for climatology the wettest training hour. For the block, both are over all 25 cells. The last column of each pair is the share of draws whose wettest hour at a cell is more than twice that cell's observed wettest hour, which flags a runaway tail (30% for v2.1). It comes from the 200 saved draws, the rest from all draws.

|  | focal, typical max (mm) | focal, largest (mm) | focal, draws above 2x observed max | block, typical max (mm) | block, largest (mm) | block, draws above 2x observed max |
| --- | --- | --- | --- | --- | --- | --- |
| Observed | 25.8 |  |  | 39.2 |  |  |
| Raw HRRR | 18.1 | 18.1 |  | 41.7 | 41.7 |  |
| v1.8 (this cell alone) | 16.3 (10.5-29.2) | 73.7 |  |  |  |  |
| v2.4 | 17.4 (11.8-29.3) | 59.4 | 0.0% | 29.5 (22.8-42.7) | 84.3 | 0.4% |
| v2.5 | 18.6 (12.2-33.4) | 74.9 | 1.0% | 33.7 (25.3-50.9) | 89.6 | 0.9% |
| Climatology |  | 19.9 |  |  | 27.0 |  |

## Per cell

Skill against climatology at each cell of the 5 x 5 block, with the focal cell outlined and north up. Blue is better than climatology and red worse. The scale is fixed at -0.5 to +0.5 in every report, so maps from different versions can be compared directly. Versions differ by a few hundredths, which this scale can't show, so the right-hand maps give the change from v2.4 on their own fixed scale of -0.05 to +0.05.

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
| v2.5 | 0.000 | 0.965 | 0.034 | 0.160 | 0.766 | 0.074 |
| v2.4 | 0.001 | 0.959 | 0.041 | 0.151 | 0.776 | 0.073 |
| target | 0.05 | 0.90 | 0.05 | 0.05 | 0.90 | 0.05 |

### Block mean and variogram score

The block mean is the rain over the whole 225 km² block each hour. The watershed itself is only 9.6 km², about one cell, so the focal-cell scores already stand for it. The block mean matters for larger catchments and grows with the block. The variogram score (Scheuerer and Hamill 2015) compares how different each pair of cells is in the draws and in the observations, weighted by one over the distance between them. Both skills are against climatology, whose members are whole observed hours and so have the right spatial pattern by construction.

| forecast | block-mean CRPS (mm) | skill | variogram score | skill |
| --- | --- | --- | --- | --- |
| climatology | 0.224 | 0 | 12.76 | 0 |
| raw HRRR |  |  | 20.02 | -0.569 |
| v2.4 | 0.237 | -0.056 | 16.62 | -0.302 |
| v2.5 | 0.220 | +0.019 | 16.25 | -0.274 |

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
| 0, dry nearby | 121,867 | 15 | 0.027 / 0.027 | 1.36 / 1.55 | 0.006 / 0.036 |
| 0, rain nearby | 7,232 | 7 | 0.143 / 0.153 | 1.74 / 1.59 | 0.015 / 0.041 |
| trace to 0.1 | 16,138 | 12 | 0.168 / 0.215 | 1.73 / 1.39 | 0.015 / 0.015 |
| 0.1-1 | 10,580 | 17 | 0.410 / 0.398 | 1.78 / 1.63 | 0.018 / 0.020 |
| 1-3 | 4,304 | 20 | 0.526 / 0.550 | 2.32 / 2.37 | 0.042 / 0.058 |
| 3-10 | 2,555 | 17 | 0.585 / 0.615 | 2.87 / 2.64 | 0.074 / 0.061 |
| above 10 | 474 | 4 | 0.660 / 0.652 | 3.60 / 2.39 | 0.121 / 0.016 |

</details>

<details><summary>Values behind the figure, 2024</summary>

| HRRR (mm) | hours | days with heavy rain | chance of rain | wet-hour mean (mm) | share of wet hours > 7.6 mm |
| --- | --- | --- | --- | --- | --- |
| 0, dry nearby | 39,487 | 3 | 0.026 / 0.032 | 1.36 / 1.41 | 0.006 / 0.024 |
| 0, rain nearby | 2,580 | 3 | 0.136 / 0.212 | 1.76 / 2.47 | 0.018 / 0.075 |
| trace to 0.1 | 5,716 | 5 | 0.165 / 0.208 | 1.73 / 1.33 | 0.017 / 0.018 |
| 0.1-1 | 4,144 | 8 | 0.405 / 0.378 | 1.78 / 1.50 | 0.019 / 0.011 |
| 1-3 | 1,599 | 5 | 0.530 / 0.536 | 2.54 / 1.99 | 0.057 / 0.016 |
| 3-10 | 923 | 7 | 0.608 / 0.675 | 3.15 / 3.97 | 0.093 / 0.122 |
| above 10 | 326 | 5 | 0.695 / 0.748 | 4.22 / 6.92 | 0.159 / 0.365 |

</details>
