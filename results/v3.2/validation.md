# v3.2 validation report

[← All results](../README.md)

Generated 2026-12-24 10:36 from the run of 2026-12-23 20:21.

## About this model

### The model

v3.2 is a hurdle model that corrects HRRR's hourly rain forecasts for a 5 x 5 block of 3 km cells around Ranch Brook, fitted separately for each hour ahead from 1 to 18 hours. A logistic regression gives the chance that a cell gets measurable rain in the hour, and a gamma distribution whose spread grows with the mean gives the amount if it does. Each cell gets its own offset in both parts, partially pooled toward the block average. Forecasts are drawn together with a Gaussian copula, so nearby cells and neighbouring hours tend to be wet or dry, and heavy or light, at the same time. The strength of that link is the same at every hour ahead.

### Inputs

The inputs are the same as v3.1's. Both parts describe the nearest storm in the HRRR forecast, found the way MODE (the object-based verification method from NCAR) finds them, by smoothing the forecast and outlining connected areas of rain. The 30 km total follows the neighbourhood approach used to post-process convection-allowing forecasts such as HREF.

The chance of rain uses
- distance to the nearest HRRR rain
- storm size
- 30 km precipitation total
- moisture

The amount uses
- the cell's HRRR amount
- storm intensity
- storm size
- 30 km precipitation total
- moisture

### What changed

The change being tested against v3.1 is the copula, which combines v2.8's link between cells with v1.8's link between hours. It was tuned on the training summers after the fit, so the draws match how observed rain is correlated by distance and from one hour to the next. The regressions weren't refitted. v3.1's fits are reused, so the forecast for any one cell and hour is unchanged apart from sampling noise.

### Why

v3.1 drew each cell and hour on its own, which made its storms too small, too patchy and too short-lived. That left its forecasts of block-average rain and of totals over several hours far too sure of themselves, and those matter more for flash floods than a single cell in a single hour.

### Did it work

Yes. Correlation between cells and from one hour to the next is now close to observed, and the number of hours with rain somewhere in the block is about right. Forecasts of the block average and of totals over several hours are clearly better than v3.1's at every hour ahead, and match v2.8's where the two can be compared. Single-cell scores are the same as v3.1's, as expected.

### Still underperforming

There are too few heavy hours at long leads, which linking the draws can't fix. The wettest hour in the block, too large in v3.1, is now about right at short leads but too small at long leads. v3.1's looked closer there only because its unlinked cells gave it many separate chances at a large value. Storms still cover the whole block, or last three hours or more, a little less often than observed. The ranges for the block average are slightly too wide. The eastern edge of the block still gets too few heavy hours.

### Comparison to baselines

v3.2 beats both raw HRRR and the summer climatology at every hour ahead, for single cells and for the block average. Its gain over climatology is largest at the shortest leads and shrinks out to 18 hours. For single cells, its gain over HRRR is smallest at 1 hour and grows to a steady level by about 7 hours.

### How it was run

Each lead was trained on the summers of 2021 to 2023 and scored on the summer of 2024.

## Summary

Colours match the figures. $\color{#00b894}{\blacksquare}$ v3.2 · $\color{#257de0}{\blacksquare}$ v3.1 · $\color{#6b6b6b}{\blacksquare}$ raw HRRR · $\color{#f2a600}{\blacksquare}$ climatology · $\color{#1f1f1f}{\blacksquare}$ observed · $\color{#b0b0b0}{\blacksquare}$ v2.8, v1.8

### Table 1. Against v3.1 and the baselines

Skill is against climatology, where 0 is no better and 1 is perfect. The other rows are the forecast's value over the observed value, so 1 is right, except coverage, where 0.90 is right. A dash marks a lead v3.1 wasn't fitted or didn't converge at, or a measure that doesn't apply. Tables use the saved subset of draws, so skill can differ from the figures in the third decimal. Lag-1 correlation at 18 h is between 17 and 18 h.

The filled block is the value closest to the target, and nothing is filled when they all tie.

<img src="images/table_1_validation.png" alt="Table 1" width="1025">

<details><summary>Table 1 as text</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.2 | $\color{#257de0}{\blacksquare}$ v3.1 | $\color{#6b6b6b}{\blacksquare}$ raw HRRR | $\color{#f2a600}{\blacksquare}$ climatology. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h | 12 h | 18 h |
| --- | --- | --- | --- | --- |
| CRPS skill, single cells (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.413}}}$ \| $\color{#257de0}{\textsf{+0.409}}$ \| $\color{#6b6b6b}{\textsf{+0.131}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.273}}}$ \| ★ $\color{#257de0}{\textsf{\textbf{+0.273}}}$ \| $\color{#6b6b6b}{\textsf{-0.315}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | $\color{#00b894}{\textsf{+0.224}}$ \| ★ $\color{#257de0}{\textsf{\textbf{+0.225}}}$ \| $\color{#6b6b6b}{\textsf{-0.481}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.167}}}$ \| $\color{#257de0}{\textsf{+0.165}}$ \| $\color{#6b6b6b}{\textsf{-0.543}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ |
| CRPS skill, 15 km mean (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.455}}}$ \| $\color{#257de0}{\textsf{+0.338}}$ \| $\color{#6b6b6b}{\textsf{+0.183}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.303}}}$ \| $\color{#257de0}{\textsf{+0.110}}$ \| $\color{#6b6b6b}{\textsf{-0.226}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.245}}}$ \| $\color{#257de0}{\textsf{+0.027}}$ \| $\color{#6b6b6b}{\textsf{-0.405}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.186}}}$ \| $\color{#257de0}{\textsf{-0.044}}$ \| $\color{#6b6b6b}{\textsf{-0.479}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ |
| hours > 7.6 mm (target 1) | $\color{#00b894}{\textsf{0.99}}$ \| ★ $\color{#257de0}{\textsf{\textbf{1.00}}}$ \| $\color{#6b6b6b}{\textsf{0.68}}$ \| $\color{#f2a600}{\textsf{0.66}}$ | $\color{#00b894}{\textsf{1.03}}$ \| ★ $\color{#257de0}{\textsf{\textbf{1.01}}}$ \| $\color{#6b6b6b}{\textsf{1.29}}$ \| $\color{#f2a600}{\textsf{0.66}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.80}}}$ \| ★ $\color{#257de0}{\textsf{\textbf{0.80}}}$ \| $\color{#6b6b6b}{\textsf{1.59}}$ \| $\color{#f2a600}{\textsf{0.63}}$ | $\color{#00b894}{\textsf{0.65}}$ \| $\color{#257de0}{\textsf{0.67}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.24}}}$ \| $\color{#f2a600}{\textsf{0.62}}$ |
| wettest hour in a 15 km window (target 1) | $\color{#00b894}{\textsf{1.15}}$ \| $\color{#257de0}{\textsf{1.62}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.96}}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{1.01}}}$ \| $\color{#257de0}{\textsf{1.71}}$ \| $\color{#6b6b6b}{\textsf{0.98}}$ \| – | $\color{#00b894}{\textsf{0.74}}$ \| $\color{#257de0}{\textsf{1.22}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.06}}}$ \| – | $\color{#00b894}{\textsf{0.60}}$ \| $\color{#257de0}{\textsf{0.89}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.08}}}$ \| – |
| hours with rain anywhere in a 15 km window (target 1) | ★ $\color{#00b894}{\textsf{\textbf{0.92}}}$ \| $\color{#257de0}{\textsf{1.97}}$ \| $\color{#6b6b6b}{\textsf{0.87}}$ \| $\color{#f2a600}{\textsf{0.90}}$ | ★ $\color{#00b894}{\textsf{\textbf{1.00}}}$ \| $\color{#257de0}{\textsf{2.64}}$ \| $\color{#6b6b6b}{\textsf{0.97}}$ \| $\color{#f2a600}{\textsf{0.90}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.98}}}$ \| $\color{#257de0}{\textsf{2.68}}$ \| $\color{#6b6b6b}{\textsf{1.04}}$ \| $\color{#f2a600}{\textsf{0.89}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.98}}}$ \| $\color{#257de0}{\textsf{2.78}}$ \| $\color{#6b6b6b}{\textsf{1.05}}$ \| $\color{#f2a600}{\textsf{0.87}}$ |
| hours with half or more of a 15 km window wet (target 1) | ★ $\color{#00b894}{\textsf{\textbf{0.86}}}$ \| $\color{#257de0}{\textsf{0.72}}$ \| $\color{#6b6b6b}{\textsf{0.78}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.86}}}$ | $\color{#00b894}{\textsf{0.90}}$ \| $\color{#257de0}{\textsf{0.60}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.96}}}$ \| $\color{#f2a600}{\textsf{0.86}}$ | $\color{#00b894}{\textsf{0.86}}$ \| $\color{#257de0}{\textsf{0.48}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.09}}}$ \| $\color{#f2a600}{\textsf{0.85}}$ | $\color{#00b894}{\textsf{0.84}}$ \| $\color{#257de0}{\textsf{0.45}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.11}}}$ \| $\color{#f2a600}{\textsf{0.82}}$ |
| correlation at 3 km (target 1) | ★ $\color{#00b894}{\textsf{\textbf{1.00}}}$ \| $\color{#257de0}{\textsf{0.60}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.00}}}$ \| $\color{#f2a600}{\textsf{0.98}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.99}}}$ \| $\color{#257de0}{\textsf{0.39}}$ \| $\color{#6b6b6b}{\textsf{0.98}}$ \| $\color{#f2a600}{\textsf{0.98}}$ | $\color{#00b894}{\textsf{0.97}}$ \| $\color{#257de0}{\textsf{0.31}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.99}}}$ \| $\color{#f2a600}{\textsf{0.98}}$ | $\color{#00b894}{\textsf{0.97}}$ \| $\color{#257de0}{\textsf{0.27}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.98}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.98}}}$ |
| lag-1 correlation (target 1) | ★ $\color{#00b894}{\textsf{\textbf{1.05}}}$ \| $\color{#257de0}{\textsf{0.78}}$ \| $\color{#6b6b6b}{\textsf{0.91}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{1.03}}}$ \| $\color{#257de0}{\textsf{0.63}}$ \| $\color{#6b6b6b}{\textsf{0.94}}$ \| – | $\color{#00b894}{\textsf{0.98}}$ \| $\color{#257de0}{\textsf{0.55}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.01}}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{0.93}}}$ \| $\color{#257de0}{\textsf{0.49}}$ \| $\color{#6b6b6b}{\textsf{0.88}}$ \| – |
| wet hours in spells of 3 h or more (target 1) | ★ $\color{#00b894}{\textsf{\textbf{0.92}}}$ \| $\color{#257de0}{\textsf{0.67}}$ \| $\color{#6b6b6b}{\textsf{0.89}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{0.94}}}$ \| $\color{#257de0}{\textsf{0.64}}$ \| $\color{#6b6b6b}{\textsf{1.12}}$ \| – | $\color{#00b894}{\textsf{0.88}}$ \| $\color{#257de0}{\textsf{0.56}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.12}}}$ \| – | $\color{#00b894}{\textsf{0.81}}$ \| $\color{#257de0}{\textsf{0.43}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.16}}}$ \| – |
| inside 90% range, 15 km mean (target 0.90) | $\color{#00b894}{\textsf{0.96}}$ \| $\color{#257de0}{\textsf{0.84}}$ \| – \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ | $\color{#00b894}{\textsf{0.96}}$ \| $\color{#257de0}{\textsf{0.78}}$ \| – \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ | $\color{#00b894}{\textsf{0.96}}$ \| $\color{#257de0}{\textsf{0.76}}$ \| – \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ | $\color{#00b894}{\textsf{0.95}}$ \| $\color{#257de0}{\textsf{0.76}}$ \| – \| ★ $\color{#f2a600}{\textsf{\textbf{0.94}}}$ |

</details>

### Table 2. Against v2.8 (linking across cells)

v2.8 is fitted at 12 h only and links its draws across cells with a spatial copula, so it shows what linking cells buys. Skills are against climatology, and the rest are over observed.

The filled block is the value closest to the target, and nothing is filled when they all tie.

<img src="images/table_2_validation.png" alt="Table 2" width="398">

<details><summary>Table 2 as text</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.2 | $\color{#b0b0b0}{\blacksquare}$ v2.8. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 12 h |
| --- | --- |
| CRPS skill, single cells (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.224}}}$ \| $\color{#b0b0b0}{\textsf{+0.216}}$ |
| 15 km mean CRPS skill (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.245}}}$ \| $\color{#b0b0b0}{\textsf{+0.236}}$ |
| variogram skill (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.269}}}$ \| $\color{#b0b0b0}{\textsf{+0.262}}$ |
| hours with rain anywhere in a 15 km window (target 1) | ★ $\color{#00b894}{\textsf{\textbf{0.98}}}$ \| $\color{#b0b0b0}{\textsf{0.96}}$ |
| hours with half or more of a 15 km window wet (target 1) | $\color{#00b894}{\textsf{0.86}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{0.87}}}$ |
| correlation at 3 km (target 1) | $\color{#00b894}{\textsf{0.97}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{0.99}}}$ |
| inside 90% range, 15 km mean (target 0.90) | $\color{#00b894}{\textsf{0.96}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{0.95}}}$ |

</details>

### Table 3. Against v1.8 (linking across hours)

v1.8 is the recommended v1 model. It forecasts the focal cell only and links its draws across leads with a copula, so it shows what linking hours buys. Both models are scored at the focal cell. CRPS skill is against climatology, and the rest are over observed.

The filled block is the value closest to the target, and nothing is filled when they all tie.

<img src="images/table_3_validation.png" alt="Table 3" width="687">

<details><summary>Table 3 as text</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.2 | $\color{#b0b0b0}{\blacksquare}$ v1.8. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h | 12 h | 18 h |
| --- | --- | --- | --- | --- |
| focal-cell CRPS skill (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.420}}}$ \| $\color{#b0b0b0}{\textsf{+0.340}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.271}}}$ \| $\color{#b0b0b0}{\textsf{+0.192}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.226}}}$ \| $\color{#b0b0b0}{\textsf{+0.151}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.173}}}$ \| $\color{#b0b0b0}{\textsf{+0.110}}$ |
| hours > 7.6 mm (target 1) | $\color{#00b894}{\textsf{1.30}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{1.19}}}$ | $\color{#00b894}{\textsf{1.46}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{1.10}}}$ | $\color{#00b894}{\textsf{1.14}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{0.93}}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.99}}}$ \| $\color{#b0b0b0}{\textsf{0.75}}$ |
| lag-1 correlation (target 1) | $\color{#00b894}{\textsf{1.08}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{1.05}}}$ | $\color{#00b894}{\textsf{1.06}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{1.04}}}$ | ★ $\color{#00b894}{\textsf{\textbf{1.01}}}$ \| $\color{#b0b0b0}{\textsf{1.02}}$ | $\color{#00b894}{\textsf{0.97}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{1.00}}}$ |
| wet hours in spells of 3 h or more (target 1) | $\color{#00b894}{\textsf{0.95}}$ \| $\color{#b0b0b0}{\textsf{0.95}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.94}}}$ \| $\color{#b0b0b0}{\textsf{0.88}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.88}}}$ \| $\color{#b0b0b0}{\textsf{0.85}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.83}}}$ \| $\color{#b0b0b0}{\textsf{0.82}}$ |

</details>

### Supporting bullets

- **15 of 18 leads meet the fit rule and the rest miss it narrowly.** The worst R-hat is 1.012 at 3 h, against 1.012 for v3.1 at 3 h. *Shown by the worst R-hat column of the fit health table.*
- **From 3 h on, the coefficients change from lead to lead by no more than chance would explain.** Taking each part's coefficients together, chance alone gives a change as large as the largest one seen 92% of the time in the chance part and 19% in the amount part. The closest calls are storm intensity (amount) and storm size (amount). *Shown by the coefficients figure and the change test table.*
- **The pooled scores are about the same as v3.1's, with exceptions at single leads.** Over leads 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17 and 18, the change in single-cell CRPS skill is +0.001 (90% interval -0.000 to +0.002) and in Brier skill +0.001 (-0.000 to +0.002). CRPS and heavy-rain CRPS skill are better at 1 h, Brier skill is better at 6 h, heavy-rain CRPS skill is better at 8 h and heavy-rain CRPS skill is better at 17 h. *Shown by the skill-by-lead figure and the change table.*
- **Forecast storms are still partly off in size or pattern.** Cells 3 km apart correlate at 0.93 against 0.96 observed at 18 h, and hours with half or more of a 15 km window wet come out at 0.84 to 0.90 of the observed count. v2.8 at 12 h reaches 0.99 and 0.87 of observed. *Shown by the correlation at 3 km and half or more of a 15 km window wet rows of tables 1 and 2, and by the correlation and storm size figures.*
- **Forecast storms are still partly off in how long they last.** Lag-1 correlation along a run comes out at 0.93 to 1.05 of observed, and wet hours in spells of 3 h or more at 0.81 to 0.94. v1.8 reaches 1.00 to 1.05 on lag-1 at the focal cell. *Shown by the lag-1 correlation and wet hours in spells rows of tables 1 and 3, and by the persistence figure.*
- **Too few heavy hours at long leads.** Hours above 7.6 mm come out at 0.65 to 0.80 of the observed count from 12 to 18 h, and at 0.86 to 1.13 up to 6 h. The wettest hour in a 15 km window is 33 to 45 mm up to 6 h against 39 mm observed. Over leads 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17 and 18 it is 24 to 45 mm, against 35 to 72 mm for v3.1. *Shown by the hours > 7.6 mm and wettest hour rows of table 1, and by the tail figure.*
- **The block's eastern column gets the fewest heavy hours.** Its cells come out at 0.45 to 0.97 of the observed count at the leads shown. *Shown by the bottom row of the per-cell figure.*
- **Single cells are better than raw HRRR and climatology at every lead.** CRPS skill against climatology runs from 0.412 at 1 h to 0.168 at 18 h and averages 0.251. Against raw HRRR it runs from 0.323 at 1 h to 0.504 at 7 h and averages 0.456. *Shown by the skill-by-lead figure.*
- **The 15 km mean beats climatology at every lead and the spatial pattern beats it at every lead.** Skill of the 15 km mean goes from +0.455 at 1 h to +0.186 at 18 h and is above 0 at every lead. Variogram skill is above 0 at every lead. *Shown by the 15 km mean row of table 1 and by the area skill figure.*

## Fit health

**Result.** 15 of 18 leads meet the rule. The worst R-hat is 1.012 at 3 h, the lowest ESS is 684 and there are no divergences.

The rule is R-hat below 1.01 and ESS above 400 for every parameter. Each lead ran 4 chains of 1,000 warmup and 500 draws. The fits took 388 min summed over 18 leads. They are v3.1's fits, reused, since v3.2 only changes how draws are made. Values that miss the rule are red and bold.

<details><summary>Fit health by lead</summary>

| lead (h) | worst R-hat | parameter with the worst R-hat | min bulk ESS | min tail ESS | divergences | leapfrog steps per draw | fit (min) | v3.1 fit (min) | meets the rule |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | $\color{#d6336c}{\textsf{\textbf{1.010}}}$ | cell_a[1,11] | 684 | 1072 | 0 | 30 | 40.3 | 40.3 | $\color{#d6336c}{\textsf{\textbf{no}}}$ |
| 2 | 1.007 | cell_a[1,1] | 957 | 966 | 0 | 21 | 33.7 | 33.7 | yes |
| 3 | $\color{#d6336c}{\textsf{\textbf{1.012}}}$ | lp__ | 786 | 1138 | 0 | 20 | 31.7 | 31.7 | $\color{#d6336c}{\textsf{\textbf{no}}}$ |
| 4 | 1.008 | cell_h[1,20] | 924 | 1098 | 0 | 15 | 22.0 | 22.0 | yes |
| 5 | 1.008 | cell_h[1,22] | 893 | 1070 | 0 | 19 | 19.4 | 19.4 | yes |
| 6 | 1.007 | cell_h[1,8] | 844 | 1019 | 0 | 15 | 18.2 | 18.2 | yes |
| 7 | 1.005 | cell_a[1,6] | 979 | 1156 | 0 | 19 | 19.5 | 19.5 | yes |
| 8 | 1.009 | cell_a[1,13] | 864 | 952 | 0 | 19 | 19.7 | 19.7 | yes |
| 9 | 1.007 | theta_hurdle[1,3] | 902 | 1054 | 0 | 15 | 18.5 | 18.5 | yes |
| 10 | 1.005 | cell_h[1,8] | 955 | 1166 | 0 | 17 | 19.2 | 19.2 | yes |
| 11 | 1.009 | cell_a[1,15] | 748 | 1033 | 0 | 19 | 19.7 | 19.7 | yes |
| 12 | 1.006 | cell_h[1,20] | 719 | 1074 | 0 | 15 | 17.7 | 17.7 | yes |
| 13 | 1.008 | cell_a[1,5] | 914 | 1024 | 0 | 16 | 18.3 | 18.3 | yes |
| 14 | 1.009 | theta_amount[1,1] | 908 | 1104 | 0 | 15 | 17.9 | 17.9 | yes |
| 15 | 1.007 | theta_hurdle[1,3] | 817 | 980 | 0 | 15 | 17.5 | 17.5 | yes |
| 16 | 1.008 | alpha_amount[1] | 825 | 1127 | 0 | 17 | 18.9 | 18.9 | yes |
| 17 | $\color{#d6336c}{\textsf{\textbf{1.011}}}$ | cell_a[1,25] | 945 | 923 | 0 | 15 | 17.6 | 17.6 | $\color{#d6336c}{\textsf{\textbf{no}}}$ |
| 18 | 1.007 | cell_a[1,1] | 869 | 899 | 0 | 15 | 17.7 | 17.7 | yes |

</details>

## How the draws are linked

**Result.** Cells d km apart correlate at exp(-(d / 50.8 km)^1.2) in the latent field, which carries over to the next hour with correlation 0.52.

These were chosen on the training summers, the first two so the draws match the observed correlation at every distance and the last so they match it one hour apart. The longer lags weren't fitted, so they check the form.

<details><summary>Training correlation between cells</summary>

| distance (km) | observed | independent draws | copula draws |
| --- | --- | --- | --- |
| 3 | 0.939 | 0.321 | 0.933 |
| 4.2 | 0.899 | 0.320 | 0.903 |
| 6 | 0.856 | 0.318 | 0.863 |
| 6.7 | 0.832 | 0.317 | 0.845 |
| 8.5 | 0.789 | 0.315 | 0.804 |
| 9 | 0.787 | 0.315 | 0.795 |
| 9.5 | 0.771 | 0.313 | 0.784 |
| 10.8 | 0.742 | 0.312 | 0.755 |
| 12 | 0.727 | 0.310 | 0.732 |
| 12.4 | 0.715 | 0.310 | 0.723 |
| 12.7 | 0.705 | 0.309 | 0.717 |
| 13.4 | 0.694 | 0.309 | 0.702 |
| 15 | 0.667 | 0.305 | 0.673 |
| 17 | 0.639 | 0.303 | 0.640 |

</details>

<details><summary>Training correlation between hours</summary>

| lag (h) | observed | independent hours | copula draws |
| --- | --- | --- | --- |
| 1 | 0.555 | 0.304 | 0.554 |
| 2 | 0.333 | 0.253 | 0.361 |
| 3 | 0.259 | 0.211 | 0.261 |
| 6 | 0.151 | 0.135 | 0.140 |

</details>

## Skill by lead

**Result.** Single-cell CRPS skill goes from 0.41 at 1 h to 0.17 at 18 h, better than climatology and raw HRRR at every lead. The pooled change in CRPS skill from v3.1 is within chance, but CRPS and heavy-rain CRPS skill are better at 1 h, Brier skill is better at 6 h, heavy-rain CRPS skill is better at 8 h and heavy-rain CRPS skill is better at 17 h.

Skill is 1 minus the forecast's score over the baseline's, so 0 is no better than the baseline and 1 is perfect. The baseline itself is always at 0 because it is compared with itself, which doesn't mean its error is 0. Lines past the fixed axes are clipped, and hollow points are leads whose fit didn't converge.

![Skill by lead](images/skill_by_lead_validation.png)

Change in skill against climatology from v3.1, at the leads both fitted and converged, with 90% intervals from resampling whole days of 2024. A verdict is better or worse when its interval excludes 0.

| lead (h) | change in CRPS skill (90% interval) | verdict | change in Brier skill (90% interval) | verdict | change in heavy-rain CRPS skill (90% interval) | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | +0.004 (+0.000 to +0.007) | **better** | -0.000 (-0.003 to +0.002) | within chance | +0.016 (+0.001 to +0.029) | **better** |
| 2 | +0.002 (-0.003 to +0.007) | within chance | +0.003 (-0.001 to +0.006) | within chance | +0.004 (-0.011 to +0.031) | within chance |
| 3 | +0.004 (-0.000 to +0.008) | within chance | +0.001 (-0.003 to +0.004) | within chance | +0.012 (-0.000 to +0.023) | within chance |
| 4 | -0.004 (-0.009 to +0.002) | within chance | +0.001 (-0.002 to +0.004) | within chance | -0.012 (-0.023 to +0.005) | within chance |
| 5 | +0.000 (-0.005 to +0.005) | within chance | +0.001 (-0.002 to +0.004) | within chance | -0.001 (-0.013 to +0.014) | within chance |
| 6 | +0.000 (-0.003 to +0.005) | within chance | +0.004 (+0.000 to +0.007) | **better** | -0.005 (-0.019 to +0.007) | within chance |
| 7 | +0.003 (-0.002 to +0.007) | within chance | +0.002 (-0.001 to +0.005) | within chance | +0.005 (-0.014 to +0.023) | within chance |
| 8 | +0.003 (-0.000 to +0.007) | within chance | +0.001 (-0.002 to +0.005) | within chance | +0.015 (+0.004 to +0.027) | **better** |
| 9 | +0.004 (-0.001 to +0.008) | within chance | +0.000 (-0.003 to +0.004) | within chance | +0.007 (-0.004 to +0.017) | within chance |
| 10 | +0.000 (-0.005 to +0.006) | within chance | -0.000 (-0.004 to +0.004) | within chance | -0.002 (-0.017 to +0.011) | within chance |
| 11 | -0.004 (-0.010 to +0.002) | within chance | +0.002 (-0.002 to +0.005) | within chance | -0.009 (-0.022 to +0.006) | within chance |
| 12 | -0.001 (-0.007 to +0.005) | within chance | -0.002 (-0.005 to +0.001) | within chance | +0.009 (-0.010 to +0.028) | within chance |
| 13 | -0.002 (-0.006 to +0.002) | within chance | -0.003 (-0.006 to +0.000) | within chance | +0.003 (-0.006 to +0.011) | within chance |
| 14 | +0.001 (-0.003 to +0.006) | within chance | -0.001 (-0.005 to +0.002) | within chance | -0.009 (-0.023 to +0.004) | within chance |
| 15 | +0.001 (-0.002 to +0.005) | within chance | +0.002 (-0.002 to +0.006) | within chance | -0.002 (-0.010 to +0.011) | within chance |
| 16 | -0.001 (-0.005 to +0.004) | within chance | +0.003 (-0.001 to +0.006) | within chance | -0.006 (-0.011 to +0.001) | within chance |
| 17 | +0.002 (-0.003 to +0.006) | within chance | -0.001 (-0.005 to +0.003) | within chance | +0.009 (+0.001 to +0.014) | **better** |
| 18 | +0.002 (-0.002 to +0.007) | within chance | +0.002 (-0.002 to +0.005) | within chance | -0.003 (-0.012 to +0.006) | within chance |
| 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17 and 18 pooled | **+0.001 (-0.000 to +0.002)** | within chance | **+0.001 (-0.000 to +0.002)** | within chance | **+0.002 (-0.001 to +0.007)** | within chance |

<details><summary>Scores by lead</summary>

| lead (h) | Brier | HRRR Brier | climatology Brier | CRPS (mm) | HRRR CRPS | climatology CRPS | heavy-rain CRPS | HRRR heavy-rain CRPS | climatology heavy-rain CRPS | focal-cell CRPS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.0460 | 0.0623 | 0.1011 | 0.1321 | 0.1953 | 0.2248 | 0.0297 | 0.0445 | 0.0306 | 0.1418 |
| 2 | 0.0638 | 0.0939 | 0.1011 | 0.1520 | 0.2456 | 0.2248 | 0.0273 | 0.0503 | 0.0306 | 0.1643 |
| 3 | 0.0667 | 0.1085 | 0.1011 | 0.1568 | 0.2794 | 0.2248 | 0.0270 | 0.0566 | 0.0306 | 0.1694 |
| 4 | 0.0661 | 0.1039 | 0.1011 | 0.1575 | 0.2722 | 0.2248 | 0.0277 | 0.0626 | 0.0306 | 0.1696 |
| 5 | 0.0675 | 0.1104 | 0.1011 | 0.1630 | 0.2964 | 0.2248 | 0.0280 | 0.0647 | 0.0306 | 0.1767 |
| 6 | 0.0677 | 0.1118 | 0.1011 | 0.1619 | 0.2955 | 0.2248 | 0.0267 | 0.0637 | 0.0306 | 0.1755 |
| 7 | 0.0675 | 0.1149 | 0.1011 | 0.1662 | 0.3349 | 0.2248 | 0.0267 | 0.0837 | 0.0306 | 0.1801 |
| 8 | 0.0685 | 0.1136 | 0.1011 | 0.1671 | 0.3245 | 0.2248 | 0.0273 | 0.0661 | 0.0306 | 0.1804 |
| 9 | 0.0703 | 0.1206 | 0.1014 | 0.1722 | 0.3224 | 0.2258 | 0.0276 | 0.0642 | 0.0306 | 0.1863 |
| 10 | 0.0705 | 0.1225 | 0.1015 | 0.1712 | 0.3385 | 0.2258 | 0.0275 | 0.0780 | 0.0306 | 0.1844 |
| 11 | 0.0708 | 0.1233 | 0.1015 | 0.1729 | 0.3372 | 0.2258 | 0.0279 | 0.0774 | 0.0306 | 0.1868 |
| 12 | 0.0712 | 0.1222 | 0.1016 | 0.1740 | 0.3346 | 0.2259 | 0.0277 | 0.0734 | 0.0306 | 0.1874 |
| 13 | 0.0725 | 0.1195 | 0.1020 | 0.1786 | 0.3291 | 0.2264 | 0.0281 | 0.0663 | 0.0306 | 0.1924 |
| 14 | 0.0735 | 0.1233 | 0.1022 | 0.1790 | 0.3252 | 0.2266 | 0.0276 | 0.0599 | 0.0306 | 0.1923 |
| 15 | 0.0751 | 0.1267 | 0.1025 | 0.1791 | 0.3348 | 0.2270 | 0.0276 | 0.0656 | 0.0306 | 0.1925 |
| 16 | 0.0772 | 0.1267 | 0.1029 | 0.1844 | 0.3595 | 0.2278 | 0.0280 | 0.0688 | 0.0306 | 0.1984 |
| 17 | 0.0792 | 0.1314 | 0.1032 | 0.1883 | 0.3763 | 0.2297 | 0.0284 | 0.0863 | 0.0306 | 0.2015 |
| 18 | 0.0806 | 0.1382 | 0.1033 | 0.1910 | 0.3546 | 0.2297 | 0.0284 | 0.0655 | 0.0306 | 0.2050 |

</details>

## Coefficients by lead

**Result.** From 3 h on, the coefficients change from lead to lead by no more than chance would explain. Taking each part's coefficients together, chance alone gives a change as large as the largest one seen 92% of the time in the chance part and 19% in the amount part. The closest calls are storm intensity (amount) and storm size (amount).

Each panel is one coefficient, per standard deviation for storm features and moisture. The line is the posterior median from Stan. The band is a 90% bootstrap confidence interval from resampling the training days in 3-day blocks, not a posterior interval. Stan's own intervals are several times narrower, because the model treats every cell and hour as independent when one storm often wets most of the block for hours. The cell offset panels keep Stan's intervals. The last row isn't effects of inputs. Spread and power set how wide the amount distribution is, with a standard deviation of spread times the mean raised to the power, and the cell offset panels show how much cells differ from the block average and whether cells that are wet more often also get more rain.

![Coefficients by lead](images/coefficients_validation.png)

The bands show how uncertain each lead is on its own. They aren't a test of changes between leads, since the leads share the same storms. The table tests the changes directly, with the same days drawn at every lead.

| coefficient | largest change | between | size in standard deviations | chance of one this large | changes outside their 90% range |
| --- | --- | --- | --- | --- | --- |
| intercept (chance) | +0.11 | 17 to 18 h | 1.9 | 0.53 | 2 of 15 |
| moisture (chance) | +0.04 | 17 to 18 h | 1.8 | 0.61 | 1 of 15 |
| distance to HRRR rain (chance) | +0.10 | 11 to 12 h | 1.9 | 0.52 | 1 of 15 |
| storm size (chance) | +0.11 | 11 to 12 h | 1.2 | 0.95 | 0 of 15 |
| 30 km total (chance) | -0.05 | 4 to 5 h | 1.4 | 0.91 | 0 of 15 |
| intercept (amount) | +0.18 | 4 to 5 h | 2.6 | 0.14 | 1 of 15 |
| cell's own HRRR (amount) | +0.16 | 9 to 10 h | 1.6 | 0.72 | 0 of 15 |
| moisture (amount) | +0.02 | 7 to 8 h | 1.4 | 0.88 | 0 of 15 |
| storm intensity (amount) | +0.12 | 8 to 9 h | 3.0 | 0.05 | 3 of 15 |
| storm size (amount) | -0.22 | 4 to 5 h | 2.9 | 0.06 | 2 of 15 |
| 30 km total (amount) | -0.06 | 8 to 9 h | 2.0 | 0.47 | 1 of 15 |

The test starts at 3 h, chosen after seeing that some effects clearly change in the first hours. The chance column is for each coefficient on its own, so with several coefficients one low value isn't strong evidence. Finding no more than chance also doesn't show that the effects are constant.

There are only 3 training summers and days were resampled within each one, so the bands don't fully cover how much one summer differs from another and may still be too narrow. The forecasts still use Stan's narrower coefficient uncertainty.

<details><summary>Coefficient medians</summary>

Back-and-forth is how far the median moves between neighbouring leads beyond its net change, per step, in widths of the 90% interval. It describes the lines and isn't a test.

| coefficient | median at 1 h | median at 6 h | median at 12 h | median at 18 h | back-and-forth | v3.1 back-and-forth |
| --- | --- | --- | --- | --- | --- | --- |
| intercept (chance) | -3.97 | -3.48 | -3.48 | -3.36 | 0.06 | 0.06 |
| moisture (chance) | +0.00 | +0.28 | +0.21 | +0.28 | 0.04 | 0.04 |
| distance to HRRR rain (chance) | -1.60 | -0.63 | -0.44 | -0.53 | 0.12 | 0.12 |
| storm size (chance) | +0.24 | +0.92 | +1.16 | +0.90 | 0.17 | 0.17 |
| 30 km total (chance) | +0.51 | +0.35 | +0.32 | +0.31 | 0.07 | 0.07 |
| intercept (amount) | -0.19 | +0.13 | +0.16 | +0.10 | 0.17 | 0.17 |
| cell's own HRRR (amount) | +0.55 | -0.03 | +0.02 | -0.18 | 0.20 | 0.20 |
| moisture (amount) | +0.11 | +0.21 | +0.20 | +0.19 | 0.06 | 0.06 |
| storm intensity (amount) | +0.17 | +0.32 | +0.28 | +0.27 | 0.18 | 0.18 |
| storm size (amount) | -0.12 | -0.30 | -0.23 | -0.14 | 0.21 | 0.21 |
| 30 km total (amount) | +0.08 | +0.09 | +0.06 | +0.10 | 0.22 | 0.22 |
| spread | +0.90 | +0.91 | +0.92 | +0.93 | 0.11 | 0.11 |
| power | +0.94 | +1.07 | +1.10 | +1.07 | 0.10 | 0.10 |
| sd of cell offsets (chance) | +0.24 | +0.14 | +0.13 | +0.13 | 0.00 | 0.00 |
| sd of cell offsets (amount) | +0.06 | +0.09 | +0.09 | +0.09 | 0.08 | 0.08 |
| cell offset correlation | +0.55 | +0.36 | +0.22 | +0.27 | 0.03 | 0.03 |

</details>

## Tail

**Result.** Hours above 7.6 mm, over observed, come out at 0.99 at 1 h, 1.03 at 6 h, 0.80 at 12 h and 0.65 at 18 h. The wettest hour is 33 to 45 mm up to 7 h against 39 mm observed. At the leads both versions converged at it is 24 to 45 mm against v3.1's 35 to 72 mm.

In the top left 1 is right, and a solid line below its dashed training line means 2024 had more heavy hours than training. In the top right the band should cover the black line, and in the bottom row a line above black passes that amount too often. Raw HRRR is clipped at the top of the first panel.

![Tail](images/tail_validation.png)

<details><summary>Tail values</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.2 | $\color{#257de0}{\blacksquare}$ v3.1. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h | 12 h | 18 h |
| --- | --- | --- | --- | --- |
| heavy-rain frequency, 2024 (target 1) | $\color{#00b894}{\textsf{0.99}}$ \| ★ $\color{#257de0}{\textsf{\textbf{1.00}}}$ | $\color{#00b894}{\textsf{1.03}}$ \| ★ $\color{#257de0}{\textsf{\textbf{1.01}}}$ | $\color{#00b894}{\textsf{0.80}}$ \| $\color{#257de0}{\textsf{0.80}}$ | $\color{#00b894}{\textsf{0.65}}$ \| ★ $\color{#257de0}{\textsf{\textbf{0.67}}}$ |
| heavy-rain frequency, training (target 1) | $\color{#00b894}{\textsf{0.89}}$ \| $\color{#257de0}{\textsf{0.89}}$ | $\color{#00b894}{\textsf{0.77}}$ \| $\color{#257de0}{\textsf{0.77}}$ | $\color{#00b894}{\textsf{0.73}}$ \| $\color{#257de0}{\textsf{0.73}}$ | $\color{#00b894}{\textsf{0.69}}$ \| $\color{#257de0}{\textsf{0.69}}$ |
| wettest hour in a 15 km window, mm (target 39) | ★ $\color{#00b894}{\textsf{\textbf{45}}}$ \| $\color{#257de0}{\textsf{63}}$ | ★ $\color{#00b894}{\textsf{\textbf{40}}}$ \| $\color{#257de0}{\textsf{67}}$ | $\color{#00b894}{\textsf{29}}$ \| ★ $\color{#257de0}{\textsf{\textbf{48}}}$ | $\color{#00b894}{\textsf{24}}$ \| ★ $\color{#257de0}{\textsf{\textbf{35}}}$ |
| heavy-rain CRPS skill (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.029}}}$ \| $\color{#257de0}{\textsf{+0.028}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.126}}}$ \| $\color{#257de0}{\textsf{+0.122}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.094}}}$ \| $\color{#257de0}{\textsf{+0.089}}$ | $\color{#00b894}{\textsf{+0.072}}$ \| $\color{#257de0}{\textsf{+0.072}}$ |

</details>

## Calibration

**Result.** The 90% range of the 15 km mean holds 0.95 to 0.96 of observations, so it is close to the target or too wide. Given rain, 0.14 to 0.16 of observed amounts fall in the lowest tenth of the draws, where 0.10 is right.

Forecast chance against how often the event happened. Points below the diagonal happened less often than forecast. The amber point is climatology, and the grey squares are raw HRRR, whose chance is always 0 or 1. The light grey bars along the bottom show how many cell-hours the model gave each chance, on a log scale, so points over short bars rest on few hours.

![Calibration](images/calibration_validation.png)

Where each observed wet amount falls among the wet draws. Flat is calibrated, a U means the range is too narrow, a hump too wide, and a slope down to the right means the forecast amounts are too high.

![Spread](images/pit_validation.png)

Share of observed 15 km means inside, below and above the draws' 90% range. Single cells are left out because most hours are dry, which puts them near the target whatever the model does.

The filled block is the value closest to the target, and nothing is filled when they all tie.

<img src="images/table_coverage_validation.png" alt="Coverage table" width="856">

<details><summary>Coverage table as text</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.2 | $\color{#257de0}{\blacksquare}$ v3.1 | $\color{#f2a600}{\blacksquare}$ climatology. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h | 12 h | 18 h |
| --- | --- | --- | --- | --- |
| 15 km mean, inside (target 0.90) | $\color{#00b894}{\textsf{0.96}}$ \| $\color{#257de0}{\textsf{0.84}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ | $\color{#00b894}{\textsf{0.96}}$ \| $\color{#257de0}{\textsf{0.78}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ | $\color{#00b894}{\textsf{0.96}}$ \| $\color{#257de0}{\textsf{0.76}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ | $\color{#00b894}{\textsf{0.95}}$ \| $\color{#257de0}{\textsf{0.76}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.94}}}$ |
| 15 km mean, below (target 0.05) | ★ $\color{#00b894}{\textsf{\textbf{0.00}}}$ \| $\color{#257de0}{\textsf{0.11}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.00}}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.00}}}$ \| $\color{#257de0}{\textsf{0.16}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.00}}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.00}}}$ \| $\color{#257de0}{\textsf{0.17}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.00}}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.00}}}$ \| $\color{#257de0}{\textsf{0.16}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.00}}}$ |
| 15 km mean, above (target 0.05) | $\color{#00b894}{\textsf{0.04}}$ \| $\color{#257de0}{\textsf{0.06}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.05}}}$ | $\color{#00b894}{\textsf{0.03}}$ \| $\color{#257de0}{\textsf{0.06}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.05}}}$ | $\color{#00b894}{\textsf{0.04}}$ \| $\color{#257de0}{\textsf{0.07}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.05}}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.05}}}$ \| $\color{#257de0}{\textsf{0.08}}$ \| $\color{#f2a600}{\textsf{0.06}}$ |

</details>

## Per cell

**Result.** The eastern column has the fewest heavy hours at every lead shown, at 0.45 to 0.97 of observed. Each cell has only about 12 observed heavy hours, so single cells are noisy.

Each square is one 3 km cell, north up, with the focal cell outlined. Blue is better in the top row and better than v3.1 in the middle row. In the bottom row 1 is right, red is too few heavy hours and blue too many.

![Skill by cell](images/cell_skill_validation.png)

## Correlation between cells

**Result.** Cells 3 km apart correlate at 0.96 at 1 h and 0.93 at 18 h, against 0.96 observed.

How alike two cells are by how far apart they are, over hours with rain somewhere in the domain. The black line is the target, and a line well below it means the draws rain on cells independently, giving patchy storms.

![Correlation by distance](images/correlation_validation.png)

<details><summary>Correlation values</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.2 | $\color{#257de0}{\blacksquare}$ v3.1 | $\color{#6b6b6b}{\blacksquare}$ raw HRRR | $\color{#f2a600}{\blacksquare}$ climatology | $\color{#b0b0b0}{\blacksquare}$ v2.8 | $\color{#1f1f1f}{\blacksquare}$ observed. ★ marks the value closest to the target, and nothing is marked when they all tie. The last value is the observed, the target.

| measure | 1 h | 6 h | 12 h | 18 h |
| --- | --- | --- | --- | --- |
| amounts, 3 km | ★ $\color{#00b894}{\textsf{\textbf{0.96}}}$ \| $\color{#257de0}{\textsf{0.57}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.96}}}$ \| $\color{#f2a600}{\textsf{0.94}}$ \| – \| $\color{#1f1f1f}{\textsf{0.96}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.94}}}$ \| $\color{#257de0}{\textsf{0.37}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.94}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.94}}}$ \| – \| $\color{#1f1f1f}{\textsf{0.96}}$ | $\color{#00b894}{\textsf{0.93}}$ \| $\color{#257de0}{\textsf{0.29}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.95}}}$ \| $\color{#f2a600}{\textsf{0.94}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{0.95}}}$ \| $\color{#1f1f1f}{\textsf{0.96}}$ | $\color{#00b894}{\textsf{0.93}}$ \| $\color{#257de0}{\textsf{0.26}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.94}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.94}}}$ \| – \| $\color{#1f1f1f}{\textsf{0.96}}$ |
| amounts, 17 km | $\color{#00b894}{\textsf{0.75}}$ \| $\color{#257de0}{\textsf{0.54}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.71}}}$ \| $\color{#f2a600}{\textsf{0.63}}$ \| – \| $\color{#1f1f1f}{\textsf{0.70}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.69}}}$ \| $\color{#257de0}{\textsf{0.37}}$ \| $\color{#6b6b6b}{\textsf{0.57}}$ \| $\color{#f2a600}{\textsf{0.64}}$ \| – \| $\color{#1f1f1f}{\textsf{0.70}}$ | $\color{#00b894}{\textsf{0.65}}$ \| $\color{#257de0}{\textsf{0.29}}$ \| $\color{#6b6b6b}{\textsf{0.58}}$ \| $\color{#f2a600}{\textsf{0.64}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{0.66}}}$ \| $\color{#1f1f1f}{\textsf{0.71}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.64}}}$ \| $\color{#257de0}{\textsf{0.26}}$ \| $\color{#6b6b6b}{\textsf{0.57}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.64}}}$ \| – \| $\color{#1f1f1f}{\textsf{0.70}}$ |
| amounts, distance where correlation falls to 0.5 (km) | $\color{#00b894}{\textsf{> 17}}$ \| $\color{#257de0}{\textsf{> 17}}$ \| $\color{#6b6b6b}{\textsf{> 17}}$ \| $\color{#f2a600}{\textsf{> 17}}$ \| – \| $\color{#1f1f1f}{\textsf{> 17}}$ | ★ $\color{#00b894}{\textsf{\textbf{> 17}}}$ \| $\color{#257de0}{\textsf{< 3}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{> 17}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{> 17}}}$ \| – \| $\color{#1f1f1f}{\textsf{> 17}}$ | ★ $\color{#00b894}{\textsf{\textbf{> 17}}}$ \| $\color{#257de0}{\textsf{< 3}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{> 17}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{> 17}}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{> 17}}}$ \| $\color{#1f1f1f}{\textsf{> 17}}$ | ★ $\color{#00b894}{\textsf{\textbf{> 17}}}$ \| $\color{#257de0}{\textsf{< 3}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{> 17}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{> 17}}}$ \| – \| $\color{#1f1f1f}{\textsf{> 17}}$ |
| wet or dry, 3 km | ★ $\color{#00b894}{\textsf{\textbf{0.74}}}$ \| $\color{#257de0}{\textsf{0.42}}$ \| $\color{#6b6b6b}{\textsf{0.77}}$ \| $\color{#f2a600}{\textsf{0.73}}$ \| – \| $\color{#1f1f1f}{\textsf{0.74}}$ | $\color{#00b894}{\textsf{0.73}}$ \| $\color{#257de0}{\textsf{0.29}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.74}}}$ \| $\color{#f2a600}{\textsf{0.73}}$ \| – \| $\color{#1f1f1f}{\textsf{0.74}}$ | $\color{#00b894}{\textsf{0.72}}$ \| $\color{#257de0}{\textsf{0.24}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.74}}}$ \| $\color{#f2a600}{\textsf{0.73}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{0.74}}}$ \| $\color{#1f1f1f}{\textsf{0.74}}$ | $\color{#00b894}{\textsf{0.72}}$ \| $\color{#257de0}{\textsf{0.22}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.73}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.73}}}$ \| – \| $\color{#1f1f1f}{\textsf{0.74}}$ |
| wet or dry, 17 km | $\color{#00b894}{\textsf{0.35}}$ \| $\color{#257de0}{\textsf{0.38}}$ \| $\color{#6b6b6b}{\textsf{0.34}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.29}}}$ \| – \| $\color{#1f1f1f}{\textsf{0.28}}$ | $\color{#00b894}{\textsf{0.36}}$ \| ★ $\color{#257de0}{\textsf{\textbf{0.30}}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.30}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.30}}}$ \| – \| $\color{#1f1f1f}{\textsf{0.28}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.30}}}$ \| $\color{#257de0}{\textsf{0.23}}$ \| $\color{#6b6b6b}{\textsf{0.32}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.30}}}$ \| $\color{#b0b0b0}{\textsf{0.31}}$ \| $\color{#1f1f1f}{\textsf{0.28}}$ | $\color{#00b894}{\textsf{0.31}}$ \| $\color{#257de0}{\textsf{0.21}}$ \| $\color{#6b6b6b}{\textsf{0.32}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.29}}}$ \| – \| $\color{#1f1f1f}{\textsf{0.27}}$ |
| wet or dry, distance where correlation falls to 0.5 (km) | $\color{#00b894}{\textsf{9.5}}$ \| $\color{#257de0}{\textsf{< 3}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{9.0}}}$ \| $\color{#f2a600}{\textsf{7.4}}$ \| – \| $\color{#1f1f1f}{\textsf{8.3}}$ | $\color{#00b894}{\textsf{9.6}}$ \| $\color{#257de0}{\textsf{< 3}}$ \| $\color{#6b6b6b}{\textsf{6.8}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{7.5}}}$ \| – \| $\color{#1f1f1f}{\textsf{8.3}}$ | ★ $\color{#00b894}{\textsf{\textbf{8.4}}}$ \| $\color{#257de0}{\textsf{< 3}}$ \| $\color{#6b6b6b}{\textsf{7.4}}$ \| $\color{#f2a600}{\textsf{7.5}}$ \| $\color{#b0b0b0}{\textsf{9.1}}$ \| $\color{#1f1f1f}{\textsf{8.2}}$ | ★ $\color{#00b894}{\textsf{\textbf{8.7}}}$ \| $\color{#257de0}{\textsf{< 3}}$ \| $\color{#6b6b6b}{\textsf{7.1}}$ \| $\color{#f2a600}{\textsf{7.5}}$ \| – \| $\color{#1f1f1f}{\textsf{8.2}}$ |

</details>

## Storm size

**Result.** Hours with rain anywhere in a 15 km window come out at 0.92 to 1.00 times the observed count, and hours with half or more of it wet at 0.84 to 0.90.

Hours in which at least a given share of a 15 km window was wet (top) or above 7.6 mm (bottom) at once. A line above black at the left and below it at the right means too many small storms and too few covering the window.

![Storm size](images/storm_size_validation.png)

<details><summary>Storm size values</summary>

Each value is over the observed value, so 1 is right. A connected wet region is a group of wet cells that share a side, cut off at the domain's edge.

Each cell reads $\color{#00b894}{\blacksquare}$ v3.2 | $\color{#257de0}{\blacksquare}$ v3.1 | $\color{#6b6b6b}{\blacksquare}$ raw HRRR | $\color{#f2a600}{\blacksquare}$ climatology | $\color{#b0b0b0}{\blacksquare}$ v2.8. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h | 12 h | 18 h |
| --- | --- | --- | --- | --- |
| hours with rain anywhere in a 15 km window (target 1) | ★ $\color{#00b894}{\textsf{\textbf{0.92}}}$ \| $\color{#257de0}{\textsf{1.97}}$ \| $\color{#6b6b6b}{\textsf{0.87}}$ \| $\color{#f2a600}{\textsf{0.90}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{1.00}}}$ \| $\color{#257de0}{\textsf{2.64}}$ \| $\color{#6b6b6b}{\textsf{0.97}}$ \| $\color{#f2a600}{\textsf{0.90}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{0.98}}}$ \| $\color{#257de0}{\textsf{2.68}}$ \| $\color{#6b6b6b}{\textsf{1.04}}$ \| $\color{#f2a600}{\textsf{0.89}}$ \| $\color{#b0b0b0}{\textsf{0.96}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.98}}}$ \| $\color{#257de0}{\textsf{2.78}}$ \| $\color{#6b6b6b}{\textsf{1.05}}$ \| $\color{#f2a600}{\textsf{0.87}}$ \| – |
| hours with half or more of a 15 km window wet (target 1) | ★ $\color{#00b894}{\textsf{\textbf{0.86}}}$ \| $\color{#257de0}{\textsf{0.72}}$ \| $\color{#6b6b6b}{\textsf{0.78}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.86}}}$ \| – | $\color{#00b894}{\textsf{0.90}}$ \| $\color{#257de0}{\textsf{0.60}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.96}}}$ \| $\color{#f2a600}{\textsf{0.86}}$ \| – | $\color{#00b894}{\textsf{0.86}}$ \| $\color{#257de0}{\textsf{0.48}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.09}}}$ \| $\color{#f2a600}{\textsf{0.85}}$ \| $\color{#b0b0b0}{\textsf{0.87}}$ | $\color{#00b894}{\textsf{0.84}}$ \| $\color{#257de0}{\textsf{0.45}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.11}}}$ \| $\color{#f2a600}{\textsf{0.82}}$ \| – |
| hours with all of a 15 km window wet (target 1) | ★ $\color{#00b894}{\textsf{\textbf{0.96}}}$ \| $\color{#257de0}{\textsf{0.17}}$ \| $\color{#6b6b6b}{\textsf{0.88}}$ \| $\color{#f2a600}{\textsf{0.83}}$ \| – | $\color{#00b894}{\textsf{0.96}}$ \| $\color{#257de0}{\textsf{0.03}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.01}}}$ \| $\color{#f2a600}{\textsf{0.84}}$ \| – | $\color{#00b894}{\textsf{0.84}}$ \| $\color{#257de0}{\textsf{0.01}}$ \| $\color{#6b6b6b}{\textsf{1.23}}$ \| $\color{#f2a600}{\textsf{0.83}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{0.91}}}$ | $\color{#00b894}{\textsf{0.80}}$ \| $\color{#257de0}{\textsf{0.00}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.15}}}$ \| $\color{#f2a600}{\textsf{0.80}}$ \| – |
| hours with any of a 15 km window above 7.6 mm (target 1) | ★ $\color{#00b894}{\textsf{\textbf{0.78}}}$ \| $\color{#257de0}{\textsf{1.96}}$ \| $\color{#6b6b6b}{\textsf{0.67}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.78}}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{0.88}}}$ \| $\color{#257de0}{\textsf{3.35}}$ \| $\color{#6b6b6b}{\textsf{1.43}}$ \| $\color{#f2a600}{\textsf{0.77}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{0.75}}}$ \| $\color{#257de0}{\textsf{3.36}}$ \| $\color{#6b6b6b}{\textsf{1.57}}$ \| $\color{#f2a600}{\textsf{0.73}}$ \| $\color{#b0b0b0}{\textsf{0.68}}$ | $\color{#00b894}{\textsf{0.69}}$ \| $\color{#257de0}{\textsf{3.25}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.42}}}$ \| $\color{#f2a600}{\textsf{0.69}}$ \| – |
| hours with a fifth or more of a 15 km window above 7.6 mm (target 1) | ★ $\color{#00b894}{\textsf{\textbf{0.95}}}$ \| $\color{#257de0}{\textsf{1.11}}$ \| $\color{#6b6b6b}{\textsf{0.76}}$ \| $\color{#f2a600}{\textsf{0.65}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{1.02}}}$ \| $\color{#257de0}{\textsf{1.06}}$ \| $\color{#6b6b6b}{\textsf{1.41}}$ \| $\color{#f2a600}{\textsf{0.65}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{0.83}}}$ \| $\color{#257de0}{\textsf{0.71}}$ \| $\color{#6b6b6b}{\textsf{1.88}}$ \| $\color{#f2a600}{\textsf{0.59}}$ \| $\color{#b0b0b0}{\textsf{0.73}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.72}}}$ \| $\color{#257de0}{\textsf{0.41}}$ \| $\color{#6b6b6b}{\textsf{1.59}}$ \| $\color{#f2a600}{\textsf{0.59}}$ \| – |
| mean area of a connected wet region (target 1) | $\color{#00b894}{\textsf{0.93}}$ \| $\color{#257de0}{\textsf{0.26}}$ \| $\color{#6b6b6b}{\textsf{0.96}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.97}}}$ \| – | $\color{#00b894}{\textsf{0.88}}$ \| $\color{#257de0}{\textsf{0.18}}$ \| $\color{#6b6b6b}{\textsf{1.05}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.98}}}$ \| – | $\color{#00b894}{\textsf{0.85}}$ \| $\color{#257de0}{\textsf{0.16}}$ \| $\color{#6b6b6b}{\textsf{1.12}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.98}}}$ \| $\color{#b0b0b0}{\textsf{0.92}}$ | $\color{#00b894}{\textsf{0.83}}$ \| $\color{#257de0}{\textsf{0.16}}$ \| $\color{#6b6b6b}{\textsf{1.12}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.97}}}$ \| – |

</details>

## Persistence across hours

**Result.** Lag-1 correlation along a run is 0.93 to 1.05 of observed, and wet hours in spells of 3 h or more are 0.81 to 0.94.

Persistence is measured along each run's leads, and the black line is the target. A line below it means the draws forget the storm from one hour to the next. v1.8 forecasts the focal cell only, so its target is the dashed black line.

![Persistence](images/persistence_validation.png)

<details><summary>Persistence values</summary>

A version fitted at fewer leads only counts the pairs of leads it has, and its wet spells are left out because they would be cut short.

Each cell reads $\color{#00b894}{\blacksquare}$ v3.2 | $\color{#257de0}{\blacksquare}$ v3.1 | $\color{#6b6b6b}{\blacksquare}$ raw HRRR | $\color{#b0b0b0}{\blacksquare}$ v1.8. ★ marks the value closest to the target, and nothing is marked when they all tie. v1.8 (focal cell only) is never marked, since the target differs.

| measure | whole run | observed | observed, focal cell |
| --- | --- | --- | --- |
| lag-1 correlation | ★ $\color{#00b894}{\textsf{\textbf{0.59}}}$ \| $\color{#257de0}{\textsf{0.35}}$ \| $\color{#6b6b6b}{\textsf{0.56}}$ \| $\color{#b0b0b0}{\textsf{0.59}}$ | 0.58 | 0.57 |
| lag-3 correlation | $\color{#00b894}{\textsf{0.29}}$ \| $\color{#257de0}{\textsf{0.24}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.25}}}$ \| $\color{#b0b0b0}{\textsf{0.29}}$ | 0.26 | 0.27 |
| lag-6 correlation | ★ $\color{#00b894}{\textsf{\textbf{0.16}}}$ \| $\color{#257de0}{\textsf{0.15}}$ \| $\color{#6b6b6b}{\textsf{0.13}}$ \| $\color{#b0b0b0}{\textsf{0.15}}$ | 0.16 | 0.16 |
| chance the next hour is wet, after a wet hour | $\color{#00b894}{\textsf{0.55}}$ \| $\color{#257de0}{\textsf{0.39}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.66}}}$ \| $\color{#b0b0b0}{\textsf{0.54}}$ | 0.61 | 0.61 |
| share of wet spells of 3 h or more | $\color{#00b894}{\textsf{0.25}}$ \| $\color{#257de0}{\textsf{0.13}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.34}}}$ \| $\color{#b0b0b0}{\textsf{0.24}}$ | 0.32 | 0.33 |
| share of wet spells of 6 h or more | ★ $\color{#00b894}{\textsf{\textbf{0.05}}}$ \| $\color{#257de0}{\textsf{0.02}}$ \| $\color{#6b6b6b}{\textsf{0.10}}$ \| $\color{#b0b0b0}{\textsf{0.05}}$ | 0.06 | 0.07 |

</details>

## Totals over several hours

**Result.** For totals of the 15 km mean, CRPS skill is +0.37 to +0.51 and the 90% range holds 0.94 to 0.96 of observations, against +0.18 to +0.37 and 0.50 to 0.69 for v3.1.

Rain summed over consecutive leads of the same run, which is closer to what drives flash floods than any one hour. Draws made for each cell and hour on their own give totals with too narrow a range.

The filled block is the value closest to the target, and nothing is filled when they all tie.

<img src="images/table_totals_validation.png" alt="Totals table" width="856">

<details><summary>Totals table as text</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.2 | $\color{#257de0}{\blacksquare}$ v3.1 | $\color{#f2a600}{\blacksquare}$ climatology. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 to 3 h | 1 to 6 h | 7 to 12 h | 13 to 18 h |
| --- | --- | --- | --- | --- |
| CRPS skill, single cells (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.444}}}$ \| $\color{#257de0}{\textsf{+0.442}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.483}}}$ \| $\color{#257de0}{\textsf{+0.480}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.412}}}$ \| $\color{#257de0}{\textsf{+0.405}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.348}}}$ \| $\color{#257de0}{\textsf{+0.340}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ |
| CRPS skill, 15 km mean (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.478}}}$ \| $\color{#257de0}{\textsf{+0.344}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.513}}}$ \| $\color{#257de0}{\textsf{+0.374}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.436}}}$ \| $\color{#257de0}{\textsf{+0.251}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.367}}}$ \| $\color{#257de0}{\textsf{+0.184}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ |
| inside 90% range, single cells (target 0.90) | $\color{#00b894}{\textsf{0.97}}$ \| $\color{#257de0}{\textsf{0.96}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.94}}}$ | $\color{#00b894}{\textsf{0.96}}$ \| ★ $\color{#257de0}{\textsf{\textbf{0.94}}}$ \| $\color{#f2a600}{\textsf{0.95}}$ | $\color{#00b894}{\textsf{0.96}}$ \| ★ $\color{#257de0}{\textsf{\textbf{0.94}}}$ \| $\color{#f2a600}{\textsf{0.95}}$ | $\color{#00b894}{\textsf{0.95}}$ \| ★ $\color{#257de0}{\textsf{\textbf{0.93}}}$ \| $\color{#f2a600}{\textsf{0.94}}$ |
| inside 90% range, 15 km mean (target 0.90) | $\color{#00b894}{\textsf{0.96}}$ \| $\color{#257de0}{\textsf{0.69}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.94}}}$ | $\color{#00b894}{\textsf{0.96}}$ \| $\color{#257de0}{\textsf{0.56}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ | $\color{#00b894}{\textsf{0.96}}$ \| $\color{#257de0}{\textsf{0.53}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.94}}}$ \| $\color{#257de0}{\textsf{0.50}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.94}}}$ |

</details>

## Skill by area and variogram score

**Result.** Skill against climatology is above 0 at every lead for the 15 km mean and at every lead for the variogram score. At 18 h they are +0.19 and +0.20.

The area panels score the mean over a square window, where draws made for each cell on its own lose skill as the window grows. The variogram score (Scheuerer and Hamill 2015) checks whether differences between pairs of cells match the observed ones.

![Skill by area and variogram score](images/area_skill_validation.png)

<details><summary>Area and variogram values</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.2 | $\color{#257de0}{\blacksquare}$ v3.1 | $\color{#6b6b6b}{\blacksquare}$ raw HRRR | $\color{#f2a600}{\blacksquare}$ climatology | $\color{#b0b0b0}{\blacksquare}$ v2.8. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h | 12 h | 18 h |
| --- | --- | --- | --- | --- |
| 3 km mean CRPS skill (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.413}}}$ \| $\color{#257de0}{\textsf{+0.409}}$ \| $\color{#6b6b6b}{\textsf{+0.131}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{+0.273}}}$ \| ★ $\color{#257de0}{\textsf{\textbf{+0.273}}}$ \| $\color{#6b6b6b}{\textsf{-0.315}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| – | $\color{#00b894}{\textsf{+0.224}}$ \| ★ $\color{#257de0}{\textsf{\textbf{+0.225}}}$ \| $\color{#6b6b6b}{\textsf{-0.481}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| $\color{#b0b0b0}{\textsf{+0.216}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.167}}}$ \| $\color{#257de0}{\textsf{+0.165}}$ \| $\color{#6b6b6b}{\textsf{-0.543}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| – |
| 15 km mean CRPS skill (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.455}}}$ \| $\color{#257de0}{\textsf{+0.338}}$ \| $\color{#6b6b6b}{\textsf{+0.183}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{+0.303}}}$ \| $\color{#257de0}{\textsf{+0.110}}$ \| $\color{#6b6b6b}{\textsf{-0.226}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{+0.245}}}$ \| $\color{#257de0}{\textsf{+0.027}}$ \| $\color{#6b6b6b}{\textsf{-0.405}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| $\color{#b0b0b0}{\textsf{+0.236}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.186}}}$ \| $\color{#257de0}{\textsf{-0.044}}$ \| $\color{#6b6b6b}{\textsf{-0.479}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| – |
| variogram score per pair (target 0) | ★ $\color{#00b894}{\textsf{\textbf{0.022}}}$ \| $\color{#257de0}{\textsf{0.039}}$ \| $\color{#6b6b6b}{\textsf{0.028}}$ \| $\color{#f2a600}{\textsf{0.042}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{0.029}}}$ \| $\color{#257de0}{\textsf{0.057}}$ \| $\color{#6b6b6b}{\textsf{0.056}}$ \| $\color{#f2a600}{\textsf{0.042}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{0.031}}}$ \| $\color{#257de0}{\textsf{0.055}}$ \| $\color{#6b6b6b}{\textsf{0.067}}$ \| $\color{#f2a600}{\textsf{0.042}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{0.031}}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.035}}}$ \| $\color{#257de0}{\textsf{0.059}}$ \| $\color{#6b6b6b}{\textsf{0.073}}$ \| $\color{#f2a600}{\textsf{0.043}}$ \| – |
| variogram skill (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.489}}}$ \| $\color{#257de0}{\textsf{+0.089}}$ \| $\color{#6b6b6b}{\textsf{+0.331}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{+0.319}}}$ \| $\color{#257de0}{\textsf{-0.355}}$ \| $\color{#6b6b6b}{\textsf{-0.319}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| – | ★ $\color{#00b894}{\textsf{\textbf{+0.269}}}$ \| $\color{#257de0}{\textsf{-0.304}}$ \| $\color{#6b6b6b}{\textsf{-0.571}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| $\color{#b0b0b0}{\textsf{+0.262}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.200}}}$ \| $\color{#257de0}{\textsf{-0.367}}$ \| $\color{#6b6b6b}{\textsf{-0.686}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ \| – |

</details>
