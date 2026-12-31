# v3.3 validation report

[← All results](../README.md)

Generated 2026-12-30 19:34. Trained on the summers of 2021 to 2023 and scored on the summer of 2024.

## About this model

### The model

v3.3 is v3.2 applied to the whole Winooski River basin instead of the 5 x 5 block of cells around Ranch Brook. It is the same hurdle model with the same inputs, fitted separately for each hour ahead from 1 to 18 hours. A logistic regression gives the chance of measurable rain in the hour, a gamma distribution gives the amount if it rains, and a Gaussian copula links the draws across cells and hours.

### What changed

- The model was refitted at 79 of the 314 cells inside the basin. The coefficients are shared by every cell, so the other 235 can be forecast without being fitted.
- Each fitted cell has its own offset, as in v3.2. An unfitted cell gets a random offset in each draw, taken from the spread the fitted cells' offsets follow.
- The copula was retuned at the fitted cells, since the basin has much longer distances than the block.
- Predictors are standardized over the fitted cells, and storms are found on a larger HRRR grid, so storm size and intensity can differ slightly from v3.2's when a storm reaches the edge of the block's grid.

### Did it work

Yes. Cells that weren't fitted are forecast almost as well as those that were, and scores at Ranch Brook's cells are about the same as v3.2's. Basin-average rain is forecast much better than by raw HRRR or climatology at every hour ahead.

### Still underperforming

Too little rain is forecast on high ground, mostly at cells that weren't fitted, and less than v3.2 gave at Ranch Brook's cells. Elevation isn't a predictor yet and is planned for v4. Heavy basin-wide rain is still forecast too rarely, and ranges for later six-hour totals are too narrow.

## How the fitted cells were chosen

Fitting all 314 cells would take far longer, and neighbouring cells see nearly the same rain, so a quarter of them were fitted. A fraction sets the spacing between cells, so the same rule can be used in other watersheds.

The cells were picked with the local pivotal method (Grafström, Lundström and Schelin 2012), a random sample that spreads itself out. Neighbouring cells compete for a place, so two similar cells are rarely both picked. Here similar means close on the map and at a similar height in HRRR's terrain.

- Every cell was equally likely to be picked, and none was forced in or out. Ranch Brook's main cell wasn't picked.
- No rainfall data was used, so the choice can't favour cells that are easy to forecast.
- The pick is one draw with the project's usual seed (6300). `select_cells` in `models/v3.3/storm_gamma_basin.py` reproduces it, and `models/v3.3/cells.csv` lists every cell.
- A cell counts as inside the basin if its centre is. Basin averages also use the cells that only partly overlap the basin.

![Fitted cells](images/fitted_cells_validation.png)

The basin has 314 cells with their centre inside it, and 79 were fitted. The last column is the average of 1,000 plain random picks of the same size.

| measure | this pick | plain random |
| --- | --- | --- |
| average distance from an unfitted cell to the nearest fitted one (km) | 3.4 | 3.8 |
| largest distance to the nearest fitted one (km) | 6.7 | 10.5 |
| average mismatch in terrain height quantiles (m) | 8 | 18 |

## Do the unfitted cells hold up?

**Result.** Unfitted cells pass the 2% rule at 18 of 18 leads. Their error is 0.2 to 1.7% worse than at fitted cells, and both groups beat raw HRRR at every lead.

The rule was set before the first basin fit. Each group's mean CRPS is divided by raw HRRR's at the same cells, so wetter places don't count against a group, and the unfitted cells' ratio can be at most 2% higher. Every cell is scored on 2024, which no cell was trained on.

![Unfitted cells](images/unfitted_cells_validation.png)

The gap is small but it always points the same way. Its 90% range from resampling days is above 0 at 6 leads. Splitting the 314 cells at random also gives gaps this large, and the real one is inside that 90% range at 17 of 18 leads, so much of it could be ordinary differences between places. Leads share the same cells and storms, so they aren't 18 separate tests. Forecasting the fitted cells without their own offsets changes their CRPS by only -0.04 to +0.20%, so little is lost by not having an offset.

| lead (h) | fitted, CRPS over HRRR's | unfitted, CRPS over HRRR's | unfitted worse by (90% range) | random splits (90% range) | 90% range holds, fitted | 90% range holds, unfitted |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.676 | 0.684 | +1.1% (+0.5 to +1.7) | -1.2 to +1.2% | 0.978 | 0.979 |
| 2 | 0.616 | 0.625 | +1.5% (+0.6 to +2.3) | -1.4 to +1.5% | 0.974 | 0.975 |
| 3 | 0.629 | 0.630 | +0.2% (-1.0 to +1.2) | -1.7 to +1.6% | 0.974 | 0.975 |
| 4 | 0.617 | 0.618 | +0.3% (-0.6 to +1.2) | -1.3 to +1.4% | 0.976 | 0.976 |
| 5 | 0.588 | 0.590 | +0.4% (-0.6 to +1.2) | -1.9 to +1.9% | 0.976 | 0.976 |
| 6 | 0.561 | 0.569 | +1.4% (+0.5 to +2.2) | -1.6 to +1.7% | 0.977 | 0.977 |
| 7 | 0.550 | 0.554 | +0.7% (-0.4 to +1.7) | -2.2 to +2.3% | 0.977 | 0.977 |
| 8 | 0.552 | 0.555 | +0.5% (-0.5 to +1.4) | -2.1 to +2.2% | 0.976 | 0.977 |
| 9 | 0.534 | 0.535 | +0.3% (-0.5 to +0.9) | -1.8 to +1.8% | 0.977 | 0.977 |
| 10 | 0.528 | 0.533 | +0.9% (-0.1 to +1.7) | -1.7 to +1.7% | 0.975 | 0.975 |
| 11 | 0.543 | 0.552 | +1.7% (+0.6 to +2.6) | -1.7 to +1.7% | 0.974 | 0.974 |
| 12 | 0.544 | 0.551 | +1.2% (+0.2 to +2.1) | -1.8 to +1.9% | 0.972 | 0.972 |
| 13 | 0.537 | 0.544 | +1.2% (+0.3 to +2.0) | -2.1 to +2.2% | 0.971 | 0.972 |
| 14 | 0.531 | 0.534 | +0.7% (-0.3 to +1.6) | -2.5 to +2.5% | 0.970 | 0.971 |
| 15 | 0.534 | 0.538 | +0.7% (-0.3 to +1.6) | -2.0 to +2.0% | 0.971 | 0.971 |
| 16 | 0.545 | 0.550 | +1.0% (-0.1 to +1.9) | -1.7 to +1.7% | 0.969 | 0.970 |
| 17 | 0.543 | 0.547 | +0.6% (-0.5 to +1.8) | -1.8 to +1.8% | 0.968 | 0.969 |
| 18 | 0.564 | 0.568 | +0.8% (-0.1 to +1.6) | -1.8 to +1.9% | 0.969 | 0.970 |

### High ground

The weak spot is high ground. This is the rain forecast over the rain observed, where 1 is right. The highest fifth is the cells above 516 m.

| cells | 1 h | 6 h | 12 h | 18 h | average over leads |
| --- | --- | --- | --- | --- | --- |
| all fitted | 0.89 | 1.07 | 0.99 | 0.90 | 0.99 |
| all unfitted | 0.89 | 1.07 | 0.99 | 0.90 | 0.99 |
| highest fifth, fitted | 0.87 | 1.02 | 0.96 | 0.87 | 0.95 |
| highest fifth, unfitted | 0.87 | 0.94 | 0.88 | 0.79 | 0.88 |

## Against v3.2 at the cells they share

**Result.** At the 13 cells of v3.2's block that are inside the basin, CRPS is within 1.6% of v3.2's at every lead.

Only 2 of these cells were fitted here, while v3.2 fitted all of them. Both use 2,000 draws and the same hours.

The cost is that v3.3 forecasts less rain here than v3.2 at every lead. At 18 h it gives 0.76 of the observed rain, against 0.86. A likely reason is that v3.2 learned an offset for each of these cells, while most get a random one here.

| lead (h) | v3.3 CRPS (mm) | v3.2 CRPS (mm) | change | v3.3 forecast over observed rain | v3.2 forecast over observed rain |
| --- | --- | --- | --- | --- | --- |
| 1 | 0.1363 | 0.1357 | +0.4% | 0.83 | 0.97 |
| 2 | 0.1591 | 0.1566 | +1.6% | 0.81 | 0.93 |
| 3 | 0.1643 | 0.1633 | +0.6% | 0.86 | 0.97 |
| 4 | 0.1632 | 0.1633 | -0.0% | 0.90 | 1.00 |
| 5 | 0.1690 | 0.1690 | +0.0% | 0.93 | 1.08 |
| 6 | 0.1673 | 0.1674 | -0.1% | 0.92 | 1.05 |
| 7 | 0.1704 | 0.1716 | -0.7% | 0.92 | 1.06 |
| 8 | 0.1713 | 0.1723 | -0.6% | 0.94 | 1.06 |
| 9 | 0.1765 | 0.1784 | -1.1% | 0.92 | 1.03 |
| 10 | 0.1773 | 0.1779 | -0.4% | 0.93 | 1.04 |
| 11 | 0.1783 | 0.1789 | -0.4% | 0.88 | 0.96 |
| 12 | 0.1804 | 0.1798 | +0.3% | 0.83 | 0.93 |
| 13 | 0.1848 | 0.1849 | -0.0% | 0.78 | 0.88 |
| 14 | 0.1854 | 0.1846 | +0.4% | 0.76 | 0.85 |
| 15 | 0.1849 | 0.1846 | +0.2% | 0.78 | 0.86 |
| 16 | 0.1907 | 0.1911 | -0.2% | 0.79 | 0.89 |
| 17 | 0.1954 | 0.1949 | +0.2% | 0.78 | 0.87 |
| 18 | 0.1984 | 0.1979 | +0.3% | 0.76 | 0.86 |

## Basin-average rain

**Result.** Error is 32 to 42% lower than raw HRRR's at every lead. Skill over climatology falls from 0.53 at 1 h to 0.23 at 18 h.

This averages all 382 cells that touch the basin, each weighted by how much of it is inside, over 500 linked draws. The copula was retuned on the training summers. Its correlation falls to 1/e at 46.6 km, with a power of 1.15 and 0.555 carried from one hour to the next.

![Basin average](images/basin_average_validation.png)

The range should hold 0.90. Later six-hour totals fall short when rain is forecast, so their ranges are too narrow.

| leads (h) | CRPS (mm) | raw HRRR | climatology | 90% range holds | holds when rain is forecast | forecast over observed rain |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.089 | 0.130 | 0.188 | 0.96 | 0.91 | 0.89 |
| 2 | 0.112 | 0.173 | 0.188 | 0.95 | 0.89 | 0.92 |
| 3 | 0.115 | 0.172 | 0.188 | 0.95 | 0.91 | 0.99 |
| 4 | 0.115 | 0.171 | 0.188 | 0.95 | 0.91 | 1.03 |
| 5 | 0.120 | 0.186 | 0.188 | 0.96 | 0.90 | 1.07 |
| 6 | 0.119 | 0.190 | 0.188 | 0.96 | 0.92 | 1.07 |
| 7 | 0.123 | 0.202 | 0.188 | 0.96 | 0.92 | 1.07 |
| 8 | 0.126 | 0.202 | 0.188 | 0.96 | 0.92 | 1.09 |
| 9 | 0.128 | 0.220 | 0.188 | 0.95 | 0.90 | 1.06 |
| 10 | 0.129 | 0.215 | 0.189 | 0.95 | 0.89 | 1.07 |
| 11 | 0.135 | 0.223 | 0.190 | 0.95 | 0.90 | 1.03 |
| 12 | 0.136 | 0.222 | 0.190 | 0.95 | 0.91 | 0.99 |
| 13 | 0.137 | 0.232 | 0.190 | 0.95 | 0.90 | 0.93 |
| 14 | 0.137 | 0.237 | 0.190 | 0.95 | 0.92 | 0.91 |
| 15 | 0.136 | 0.231 | 0.190 | 0.94 | 0.90 | 0.91 |
| 16 | 0.140 | 0.229 | 0.191 | 0.95 | 0.90 | 0.92 |
| 17 | 0.145 | 0.243 | 0.191 | 0.94 | 0.89 | 0.91 |
| 18 | 0.147 | 0.237 | 0.191 | 0.94 | 0.89 | 0.90 |
| 1 to 6 total | 0.483 | 0.727 | 1.067 | 0.94 | 0.88 | 0.99 |
| 7 to 12 total | 0.572 | 0.858 | 1.075 | 0.92 | 0.85 | 1.05 |
| 13 to 18 total | 0.637 | 1.059 | 1.083 | 0.90 | 0.81 | 0.91 |

## Fit health

**Result.** 0 divergences. R-hat is at most 1.016 and the smallest effective sample size is 926. 10 leads narrowly miss the R-hat rule of 1.01, always at a cell offset. They were accepted without rerunning.

| lead (h) | max R-hat | min ESS | divergences | minutes |
| --- | --- | --- | --- | --- |
| 1 | 1.012 | 1021 | 0 | 127 |
| 2 | 1.010 | 1068 | 0 | 70 |
| 3 | 1.016 | 946 | 0 | 73 |
| 4 | 1.009 | 941 | 0 | 66 |
| 5 | 1.009 | 1087 | 0 | 62 |
| 6 | 1.010 | 1051 | 0 | 84 |
| 7 | 1.012 | 932 | 0 | 60 |
| 8 | 1.009 | 1054 | 0 | 63 |
| 9 | 1.011 | 982 | 0 | 84 |
| 10 | 1.010 | 1087 | 0 | 61 |
| 11 | 1.012 | 1054 | 0 | 64 |
| 12 | 1.008 | 990 | 0 | 68 |
| 13 | 1.010 | 926 | 0 | 59 |
| 14 | 1.012 | 1036 | 0 | 59 |
| 15 | 1.008 | 1102 | 0 | 68 |
| 16 | 1.010 | 1001 | 0 | 57 |
| 17 | 1.012 | 1079 | 0 | 61 |
| 18 | 1.011 | 1078 | 0 | 68 |
