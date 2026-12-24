# v3.0 validation report

[← All results](../README.md)

Generated 2026-12-23 22:12 from the run of 2026-12-21 11:54.

## About this model

### The model

v3.0 is a hurdle model that corrects HRRR's hourly rain forecasts for a 5 x 5 block of 3 km cells around Ranch Brook, fitted separately for each hour ahead from 1 to 7 hours. A logistic regression gives the chance that a cell gets measurable rain in the hour, and a gamma distribution whose spread grows with the mean gives the amount if it does. Each cell gets its own offset in both parts, partially pooled toward the block average. Forecasts are drawn for each cell and hour on their own.

### Inputs

Both parts use the same inputs. The rings describe HRRR's rain around each cell, out to about 15, 45 and 115 km, so a storm that HRRR puts slightly in the wrong place still counts.

The chance of rain and the amount both use
- a blend of the cell's HRRR amount and the latest radar rainfall, with a fitted weight in each part
- the heaviest HRRR rain in each of the three rings
- the share of each ring that is wet
- distance to the nearest HRRR rain
- the same ring and distance inputs from the forecast hours before and after
- moisture

### What changed

v3.0 is the first v3 version, so it is compared with v2.6, which it is built from. v2.6 was fitted at 12 hours ahead only. v3.0 keeps the same model and inputs but fits each hour ahead on its own, with nothing shared between them.

### Why

A forecast an hour ahead and one half a day ahead shouldn't trust HRRR and radar by the same amount. Fitting each hour ahead on its own shows how the effects change, which is needed before they can be made smooth across hours.

### Did it work

Partly. The forecasts are good at every hour ahead that was fitted, but the fits at 4 and 5 hours didn't converge, because the amount part couldn't settle on how much to rely on radar or HRRR. The ring inputs overlap heavily, so their effects trade off against each other and jump between hours. The full run was stopped after 7 hours for these reasons.

### Still underperforming

Because each cell and hour is drawn on its own, forecast storms are too small, too patchy and too short-lived. The model also forecasts too few heavy hours at the shortest leads, and the eastern edge of the block gets the fewest. Its wettest hour is close to the observed one.

### Comparison to baselines

For single cells, v3.0 beats both raw HRRR and the summer climatology at every hour ahead that was fitted. Its gain over climatology is largest at 1 hour and shrinks with hours ahead, while its gain over HRRR is smallest at 1 hour and grows. Averaged over the whole block, it still beats climatology, but only slightly by 5 to 7 hours.

### How it was run

Each lead was trained on the summers of 2021 to 2023 and scored on the summer of 2024.

## Summary

Colours match the figures. $\color{#00b894}{\blacksquare}$ v3.0 · $\color{#6b6b6b}{\blacksquare}$ raw HRRR · $\color{#f2a600}{\blacksquare}$ climatology · $\color{#1f1f1f}{\blacksquare}$ observed · $\color{#b0b0b0}{\blacksquare}$ v1.8

### Table 1. Against the baselines

Skill is against climatology, where 0 is no better and 1 is perfect. The other rows are the forecast's value over the observed value, so 1 is right, except coverage, where 0.90 is right. A dash marks a measure that doesn't apply. Tables use the saved subset of draws, so skill can differ from the figures in the third decimal.

The filled block is the value closest to the target, and nothing is filled when they all tie.

<img src="images/table_1_validation.png" alt="Table 1" width="579">

<details><summary>Table 1 as text</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.0 | $\color{#6b6b6b}{\blacksquare}$ raw HRRR | $\color{#f2a600}{\blacksquare}$ climatology. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h |
| --- | --- | --- |
| CRPS skill, single cells (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.418}}}$ \| $\color{#6b6b6b}{\textsf{+0.131}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.250}}}$ \| $\color{#6b6b6b}{\textsf{-0.315}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ |
| CRPS skill, 15 km mean (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.345}}}$ \| $\color{#6b6b6b}{\textsf{+0.183}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.072}}}$ \| $\color{#6b6b6b}{\textsf{-0.226}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ |
| hours > 7.6 mm (target 1) | ★ $\color{#00b894}{\textsf{\textbf{0.72}}}$ \| $\color{#6b6b6b}{\textsf{0.68}}$ \| $\color{#f2a600}{\textsf{0.66}}$ | ★ $\color{#00b894}{\textsf{\textbf{0.96}}}$ \| $\color{#6b6b6b}{\textsf{1.29}}$ \| $\color{#f2a600}{\textsf{0.66}}$ |
| wettest hour in a 15 km window (target 1) | $\color{#00b894}{\textsf{1.14}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.96}}}$ \| – | $\color{#00b894}{\textsf{1.10}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.98}}}$ \| – |
| hours with rain anywhere in a 15 km window (target 1) | $\color{#00b894}{\textsf{1.95}}$ \| $\color{#6b6b6b}{\textsf{0.87}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.90}}}$ | $\color{#00b894}{\textsf{2.73}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.97}}}$ \| $\color{#f2a600}{\textsf{0.90}}$ |
| hours with half or more of a 15 km window wet (target 1) | $\color{#00b894}{\textsf{0.70}}$ \| $\color{#6b6b6b}{\textsf{0.78}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.86}}}$ | $\color{#00b894}{\textsf{0.60}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.96}}}$ \| $\color{#f2a600}{\textsf{0.86}}$ |
| correlation at 3 km (target 1) | $\color{#00b894}{\textsf{0.58}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.00}}}$ \| $\color{#f2a600}{\textsf{0.98}}$ | $\color{#00b894}{\textsf{0.38}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.98}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.98}}}$ |
| lag-1 correlation (target 1) | $\color{#00b894}{\textsf{0.73}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.91}}}$ \| – | $\color{#00b894}{\textsf{0.63}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.94}}}$ \| – |
| wet hours in spells of 3 h or more (target 1) | – \| – \| – | – \| – \| – |
| inside 90% range, 15 km mean (target 0.90) | $\color{#00b894}{\textsf{0.84}}$ \| – \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ | $\color{#00b894}{\textsf{0.78}}$ \| – \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ |

</details>

### Table 2. Against v2.8 (linking across cells)

v2.8 is fitted at 12 h only and v3.0 isn't, so there is nothing to compare.

### Table 3. Against v1.8 (linking across hours)

v1.8 is the recommended v1 model. It forecasts the focal cell only and links its draws across leads with a copula, so it shows what linking hours buys. Both models are scored at the focal cell. CRPS skill is against climatology, and the rest are over observed.

The filled block is the value closest to the target, and nothing is filled when they all tie.

<img src="images/table_3_validation.png" alt="Table 3" width="494">

<details><summary>Table 3 as text</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.0 | $\color{#b0b0b0}{\blacksquare}$ v1.8. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h |
| --- | --- | --- |
| focal-cell CRPS skill (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.427}}}$ \| $\color{#b0b0b0}{\textsf{+0.340}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.248}}}$ \| $\color{#b0b0b0}{\textsf{+0.192}}$ |
| hours > 7.6 mm (target 1) | ★ $\color{#00b894}{\textsf{\textbf{1.00}}}$ \| $\color{#b0b0b0}{\textsf{1.19}}$ | $\color{#00b894}{\textsf{1.35}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{1.10}}}$ |
| lag-1 correlation (target 1) | $\color{#00b894}{\textsf{0.77}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{1.05}}}$ | $\color{#00b894}{\textsf{0.64}}$ \| ★ $\color{#b0b0b0}{\textsf{\textbf{1.04}}}$ |
| wet hours in spells of 3 h or more (target 1) | – \| $\color{#b0b0b0}{\textsf{0.95}}$ | – \| $\color{#b0b0b0}{\textsf{0.88}}$ |

</details>

### Supporting bullets

- **4 of 7 leads meet the fit rule, and leads 4 and 5 didn't converge.** The worst R-hat is 1.735 at 5 h. *Shown by the worst R-hat column of the fit health table.*
- **Forecast storms are too small and too patchy.** Cells 3 km apart correlate at 0.37 against 0.96 observed at 6 h, and hours with half or more of a 15 km window wet come out at 0.60 to 0.70 of the observed count. *Shown by the correlation at 3 km and half or more of a 15 km window wet rows of table 1, and by the correlation and storm size figures.*
- **Forecast storms are too short-lived.** Lag-1 correlation along a run comes out at 0.63 to 0.73 of observed. v1.8 reaches 1.04 to 1.05 on lag-1 at the focal cell. *Shown by the lag-1 correlation row of tables 1 and 3, and by the persistence figure.*
- **Too few heavy hours at short leads.** Hours above 7.6 mm come out at 0.72 to 0.96 of the observed count up to 6 h. The wettest hour in a 15 km window is 38 to 45 mm up to 6 h against 39 mm observed. *Shown by the hours > 7.6 mm and wettest hour rows of table 1, and by the tail figure.*
- **The block's eastern column gets the fewest heavy hours.** Its cells come out at 0.53 to 0.92 of the observed count at the leads shown. *Shown by the bottom row of the per-cell figure.*
- **Single cells are better than raw HRRR and climatology at every lead.** CRPS skill against climatology runs from 0.420 at 1 h to 0.254 at 7 h and averages 0.297. Against raw HRRR it runs from 0.332 at 1 h to 0.500 at 7 h and averages 0.416. *Shown by the skill-by-lead figure.*
- **The 15 km mean beats climatology at every lead and the spatial pattern beats it at few leads.** Skill of the 15 km mean goes from +0.345 at 1 h to +0.071 at 7 h and is above 0 at every lead. Variogram skill is above 0 at 1 of 7 leads (1 h). *Shown by the 15 km mean row of table 1 and by the area skill figure.*

## Fit health

**Result.** 4 of 7 leads meet the rule. The worst R-hat is 1.735 at 5 h, the lowest ESS is 6 and there are no divergences. Leads 4 and 5 didn't converge (R-hat above 1.05).

The rule is R-hat below 1.01 and ESS above 400 for every parameter. Each lead ran 4 chains of 1,000 warmup and 500 draws. The fits took 641 min summed over 7 leads. Values that miss the rule are red and bold.

<details><summary>Fit health by lead</summary>

| lead (h) | worst R-hat | parameter with the worst R-hat | min bulk ESS | min tail ESS | divergences | leapfrog steps per draw | fit (min) | previous fit (min) | meets the rule |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1.004 | z_amount[1,12] | 784 | 1172 | 0 | 31 | 135.6 |  | yes |
| 2 | 1.005 | z_hurdle[1,1] | 728 | 1031 | 0 | 25 | 87.1 |  | yes |
| 3 | 1.006 | z_amount[1,11] | 728 | 1070 | 0 | 21 | 81.8 |  | yes |
| 4 | $\color{#d6336c}{\textsf{\textbf{1.403}}}$ | weight_amount[1] | $\color{#d6336c}{\textsf{\textbf{8}}}$ | $\color{#d6336c}{\textsf{\textbf{121}}}$ | 0 | 28 | 89.0 |  | $\color{#d6336c}{\textsf{\textbf{no}}}$ |
| 5 | $\color{#d6336c}{\textsf{\textbf{1.735}}}$ | coef_amount[1] | $\color{#d6336c}{\textsf{\textbf{6}}}$ | $\color{#d6336c}{\textsf{\textbf{232}}}$ | 0 | 25 | 85.8 |  | $\color{#d6336c}{\textsf{\textbf{no}}}$ |
| 6 | 1.009 | z_amount[1,13] | 717 | 1009 | 0 | 19 | 80.0 |  | yes |
| 7 | $\color{#d6336c}{\textsf{\textbf{1.017}}}$ | rho_cell[1] | $\color{#d6336c}{\textsf{\textbf{351}}}$ | 679 | 0 | 23 | 81.3 |  | $\color{#d6336c}{\textsf{\textbf{no}}}$ |

</details>

## Skill by lead

**Result.** Single-cell CRPS skill goes from 0.42 at 1 h to 0.25 at 7 h, better than climatology and raw HRRR at every lead.

Skill is 1 minus the forecast's score over the baseline's, so 0 is no better than the baseline and 1 is perfect. The baseline itself is always at 0 because it is compared with itself, which doesn't mean its error is 0. Lines past the fixed axes are clipped, and hollow points are leads whose fit didn't converge.

![Skill by lead](images/skill_by_lead_validation.png)

<details><summary>Scores by lead</summary>

| lead (h) | Brier | HRRR Brier | climatology Brier | CRPS (mm) | HRRR CRPS | climatology CRPS | heavy-rain CRPS | HRRR heavy-rain CRPS | climatology heavy-rain CRPS | focal-cell CRPS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.0449 | 0.0623 | 0.1011 | 0.1304 | 0.1953 | 0.2248 | 0.0274 | 0.0445 | 0.0306 | 0.1392 |
| 2 | 0.0629 | 0.0939 | 0.1011 | 0.1543 | 0.2456 | 0.2248 | 0.0280 | 0.0503 | 0.0306 | 0.1668 |
| 3 | 0.0661 | 0.1085 | 0.1011 | 0.1576 | 0.2794 | 0.2248 | 0.0275 | 0.0566 | 0.0306 | 0.1706 |
| 4 | 0.0677 | 0.1039 | 0.1011 | 0.1618 | 0.2722 | 0.2248 | 0.0282 | 0.0626 | 0.0306 | 0.1752 |
| 5 | 0.0687 | 0.1104 | 0.1011 | 0.1667 | 0.2964 | 0.2248 | 0.0283 | 0.0647 | 0.0306 | 0.1799 |
| 6 | 0.0682 | 0.1118 | 0.1011 | 0.1677 | 0.2955 | 0.2248 | 0.0285 | 0.0637 | 0.0306 | 0.1819 |
| 7 | 0.0691 | 0.1149 | 0.1011 | 0.1676 | 0.3349 | 0.2248 | 0.0277 | 0.0837 | 0.0306 | 0.1818 |

</details>

## Coefficients by lead

**Result.** Too few neighbouring leads converged to measure how steady the coefficients are.

Each panel is one coefficient's posterior median (line) and 90% interval (band), per standard deviation for storm features and moisture. A steady effect is a smooth line, and one that jumps by more than its band is a coefficient the data can't pin down. The last row isn't effects of inputs. Spread and power set how wide the amount distribution is, with a standard deviation of spread times the mean raised to the power, and the cell offset panels show how much cells differ from the block average and whether cells that are wet more often also get more rain.

![Coefficients by lead](images/coefficients_validation.png)

<details><summary>Coefficient medians and steadiness</summary>

Back-and-forth is how far the median moves between neighbouring leads beyond its net change, per step, in widths of the 90% interval. 0 means it moves one way only and above 1 is a zigzag. It is blank with fewer than 6 steps between neighbouring converged leads.

| coefficient | median at 1 h | median at 6 h | back-and-forth | previous back-and-forth |
| --- | --- | --- | --- | --- |
| intercept (chance) | -4.02 | -3.35 |  |  |
| cell's own HRRR (chance) | +0.64 | +0.12 |  |  |
| radar weight (chance) | +1.00 | +0.98 |  |  |
| moisture (chance) | +0.00 | +0.27 |  |  |
| hrrr ring0 max (chance) | -0.20 | -0.07 |  |  |
| hrrr ring1 max (chance) | +0.02 | +0.06 |  |  |
| hrrr ring2 max (chance) | -0.04 | +0.10 |  |  |
| hrrr ring0 share (chance) | +0.42 | +0.04 |  |  |
| hrrr ring1 share (chance) | +0.07 | +0.14 |  |  |
| hrrr ring2 share (chance) | +0.05 | +0.13 |  |  |
| distance to HRRR rain (chance) | -1.65 | -0.60 |  |  |
| hrrr ring0 max nearby hours (chance) | -0.03 | -0.09 |  |  |
| hrrr ring1 max nearby hours (chance) | +0.03 | -0.03 |  |  |
| hrrr ring2 max nearby hours (chance) | +0.16 | +0.06 |  |  |
| hrrr ring0 share nearby hours (chance) | -0.09 | -0.03 |  |  |
| hrrr ring1 share nearby hours (chance) | +0.27 | +0.02 |  |  |
| hrrr ring2 share nearby hours (chance) | -0.17 | +0.18 |  |  |
| hrrr near rain distance nearby hours (chance) | -0.26 | -0.63 |  |  |
| intercept (amount) | -0.61 | +0.02 |  |  |
| cell's own HRRR (amount) | +0.20 | -0.17 |  |  |
| radar weight (amount) | +0.03 | +0.99 |  |  |
| moisture (amount) | +0.09 | +0.25 |  |  |
| hrrr ring0 max (amount) | +0.07 | +0.06 |  |  |
| hrrr ring1 max (amount) | +0.05 | +0.07 |  |  |
| hrrr ring2 max (amount) | +0.12 | +0.16 |  |  |
| hrrr ring0 share (amount) | +0.08 | -0.06 |  |  |
| hrrr ring1 share (amount) | +0.02 | +0.06 |  |  |
| hrrr ring2 share (amount) | -0.11 | +0.09 |  |  |
| distance to HRRR rain (amount) | -0.25 | -0.05 |  |  |
| hrrr ring0 max nearby hours (amount) | +0.07 | +0.01 |  |  |
| hrrr ring1 max nearby hours (amount) | +0.03 | +0.14 |  |  |
| hrrr ring2 max nearby hours (amount) | -0.11 | -0.18 |  |  |
| hrrr ring0 share nearby hours (amount) | -0.03 | +0.08 |  |  |
| hrrr ring1 share nearby hours (amount) | +0.06 | -0.05 |  |  |
| hrrr ring2 share nearby hours (amount) | +0.05 | -0.04 |  |  |
| hrrr near rain distance nearby hours (amount) | +0.12 | +0.21 |  |  |
| spread | +0.85 | +0.89 |  |  |
| power | +0.97 | +1.11 |  |  |
| sd of cell offsets (chance) | +0.23 | +0.14 |  |  |
| sd of cell offsets (amount) | +0.07 | +0.10 |  |  |
| cell offset correlation | +0.54 | +0.27 |  |  |

</details>

## Tail

**Result.** Hours above 7.6 mm, over observed, come out at 0.72 at 1 h and 0.96 at 6 h. The wettest hour is 38 to 45 mm up to 7 h against 39 mm observed.

In the top left 1 is right, and a solid line below its dashed training line means 2024 had more heavy hours than training. In the top right the band should cover the black line, and in the bottom row a line above black passes that amount too often. Raw HRRR is clipped at the top of the first panel.

![Tail](images/tail_validation.png)

<details><summary>Tail values</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.0. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h |
| --- | --- | --- |
| heavy-rain frequency, 2024 (target 1) | $\color{#00b894}{\textsf{0.72}}$ | $\color{#00b894}{\textsf{0.96}}$ |
| heavy-rain frequency, training (target 1) | $\color{#00b894}{\textsf{0.89}}$ | $\color{#00b894}{\textsf{0.83}}$ |
| wettest hour in a 15 km window, mm (target 39) | $\color{#00b894}{\textsf{45}}$ | $\color{#00b894}{\textsf{43}}$ |
| heavy-rain CRPS skill (target 1) | $\color{#00b894}{\textsf{+0.105}}$ | $\color{#00b894}{\textsf{+0.067}}$ |

</details>

## Calibration

**Result.** The 90% range of the 15 km mean holds 0.78 to 0.84 of observations, so it is too narrow. Given rain, 0.13 to 0.16 of observed amounts fall in the lowest tenth of the draws, where 0.10 is right.

Forecast chance against how often the event happened. Points below the diagonal happened less often than forecast. The amber point is climatology, and the grey squares are raw HRRR, whose chance is always 0 or 1. The light grey bars along the bottom show how many cell-hours the model gave each chance, on a log scale, so points over short bars rest on few hours.

![Calibration](images/calibration_validation.png)

Where each observed wet amount falls among the wet draws. Flat is calibrated, a U means the range is too narrow, a hump too wide, and a slope down to the right means the forecast amounts are too high.

![Spread](images/pit_validation.png)

Share of observed 15 km means inside, below and above the draws' 90% range. Single cells are left out because most hours are dry, which puts them near the target whatever the model does.

The filled block is the value closest to the target, and nothing is filled when they all tie.

<img src="images/table_coverage_validation.png" alt="Coverage table" width="494">

<details><summary>Coverage table as text</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.0 | $\color{#f2a600}{\blacksquare}$ climatology. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h |
| --- | --- | --- |
| 15 km mean, inside (target 0.90) | $\color{#00b894}{\textsf{0.84}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ | $\color{#00b894}{\textsf{0.78}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.95}}}$ |
| 15 km mean, below (target 0.05) | $\color{#00b894}{\textsf{0.10}}$ \| $\color{#f2a600}{\textsf{0.00}}$ | $\color{#00b894}{\textsf{0.15}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.00}}}$ |
| 15 km mean, above (target 0.05) | $\color{#00b894}{\textsf{0.06}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.05}}}$ | $\color{#00b894}{\textsf{0.07}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.05}}}$ |

</details>

## Per cell

**Result.** The eastern column has the fewest heavy hours at every lead shown, at 0.53 to 0.92 of observed. Each cell has only about 12 observed heavy hours, so single cells are noisy.

Each square is one 3 km cell, north up, with the focal cell outlined. Blue is better in the top row. In the bottom row 1 is right, red is too few heavy hours and blue too many.

![Skill by cell](images/cell_skill_validation.png)

## Correlation between cells

**Result.** Cells 3 km apart correlate at 0.55 at 1 h and 0.37 at 6 h, against 0.96 observed.

How alike two cells are by how far apart they are, over hours with rain somewhere in the domain. The black line is the target, and a line well below it means the draws rain on cells independently, giving patchy storms.

![Correlation by distance](images/correlation_validation.png)

<details><summary>Correlation values</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.0 | $\color{#6b6b6b}{\blacksquare}$ raw HRRR | $\color{#f2a600}{\blacksquare}$ climatology | $\color{#1f1f1f}{\blacksquare}$ observed. ★ marks the value closest to the target, and nothing is marked when they all tie. The last value is the observed, the target.

| measure | 1 h | 6 h |
| --- | --- | --- |
| amounts, 3 km | $\color{#00b894}{\textsf{0.55}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.96}}}$ \| $\color{#f2a600}{\textsf{0.94}}$ \| $\color{#1f1f1f}{\textsf{0.96}}$ | $\color{#00b894}{\textsf{0.37}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.94}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.94}}}$ \| $\color{#1f1f1f}{\textsf{0.96}}$ |
| amounts, 17 km | $\color{#00b894}{\textsf{0.50}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.71}}}$ \| $\color{#f2a600}{\textsf{0.63}}$ \| $\color{#1f1f1f}{\textsf{0.70}}$ | $\color{#00b894}{\textsf{0.36}}$ \| $\color{#6b6b6b}{\textsf{0.57}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.64}}}$ \| $\color{#1f1f1f}{\textsf{0.70}}$ |
| amounts, distance where correlation falls to 0.5 (km) | $\color{#00b894}{\textsf{16.6}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{> 17}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{> 17}}}$ \| $\color{#1f1f1f}{\textsf{> 17}}$ | $\color{#00b894}{\textsf{< 3}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{> 17}}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{> 17}}}$ \| $\color{#1f1f1f}{\textsf{> 17}}$ |
| wet or dry, 3 km | $\color{#00b894}{\textsf{0.42}}$ \| $\color{#6b6b6b}{\textsf{0.77}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.73}}}$ \| $\color{#1f1f1f}{\textsf{0.74}}$ | $\color{#00b894}{\textsf{0.31}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.74}}}$ \| $\color{#f2a600}{\textsf{0.73}}$ \| $\color{#1f1f1f}{\textsf{0.74}}$ |
| wet or dry, 17 km | $\color{#00b894}{\textsf{0.36}}$ \| $\color{#6b6b6b}{\textsf{0.34}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.29}}}$ \| $\color{#1f1f1f}{\textsf{0.28}}$ | $\color{#00b894}{\textsf{0.30}}$ \| $\color{#6b6b6b}{\textsf{0.30}}$ \| $\color{#f2a600}{\textsf{0.30}}$ \| $\color{#1f1f1f}{\textsf{0.28}}$ |
| wet or dry, distance where correlation falls to 0.5 (km) | $\color{#00b894}{\textsf{< 3}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{9.0}}}$ \| $\color{#f2a600}{\textsf{7.4}}$ \| $\color{#1f1f1f}{\textsf{8.3}}$ | $\color{#00b894}{\textsf{< 3}}$ \| $\color{#6b6b6b}{\textsf{6.8}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{7.5}}}$ \| $\color{#1f1f1f}{\textsf{8.3}}$ |

</details>

## Storm size

**Result.** Hours with rain anywhere in a 15 km window come out at 1.95 to 2.73 times the observed count, and hours with half or more of it wet at 0.60 to 0.70.

Hours in which at least a given share of a 15 km window was wet (top) or above 7.6 mm (bottom) at once. A line above black at the left and below it at the right means too many small storms and too few covering the window.

![Storm size](images/storm_size_validation.png)

<details><summary>Storm size values</summary>

Each value is over the observed value, so 1 is right. A connected wet region is a group of wet cells that share a side, cut off at the domain's edge.

Each cell reads $\color{#00b894}{\blacksquare}$ v3.0 | $\color{#6b6b6b}{\blacksquare}$ raw HRRR | $\color{#f2a600}{\blacksquare}$ climatology. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h |
| --- | --- | --- |
| hours with rain anywhere in a 15 km window (target 1) | $\color{#00b894}{\textsf{1.95}}$ \| $\color{#6b6b6b}{\textsf{0.87}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.90}}}$ | $\color{#00b894}{\textsf{2.73}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.97}}}$ \| $\color{#f2a600}{\textsf{0.90}}$ |
| hours with half or more of a 15 km window wet (target 1) | $\color{#00b894}{\textsf{0.70}}$ \| $\color{#6b6b6b}{\textsf{0.78}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.86}}}$ | $\color{#00b894}{\textsf{0.60}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.96}}}$ \| $\color{#f2a600}{\textsf{0.86}}$ |
| hours with all of a 15 km window wet (target 1) | $\color{#00b894}{\textsf{0.22}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.88}}}$ \| $\color{#f2a600}{\textsf{0.83}}$ | $\color{#00b894}{\textsf{0.03}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{1.01}}}$ \| $\color{#f2a600}{\textsf{0.84}}$ |
| hours with any of a 15 km window above 7.6 mm (target 1) | $\color{#00b894}{\textsf{1.74}}$ \| $\color{#6b6b6b}{\textsf{0.67}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.78}}}$ | $\color{#00b894}{\textsf{3.55}}$ \| $\color{#6b6b6b}{\textsf{1.43}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.77}}}$ |
| hours with a fifth or more of a 15 km window above 7.6 mm (target 1) | ★ $\color{#00b894}{\textsf{\textbf{1.00}}}$ \| $\color{#6b6b6b}{\textsf{0.76}}$ \| $\color{#f2a600}{\textsf{0.65}}$ | ★ $\color{#00b894}{\textsf{\textbf{1.01}}}$ \| $\color{#6b6b6b}{\textsf{1.41}}$ \| $\color{#f2a600}{\textsf{0.65}}$ |
| mean area of a connected wet region (target 1) | $\color{#00b894}{\textsf{0.26}}$ \| $\color{#6b6b6b}{\textsf{0.96}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.97}}}$ | $\color{#00b894}{\textsf{0.18}}$ \| $\color{#6b6b6b}{\textsf{1.05}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.98}}}$ |

</details>

## Persistence across hours

**Result.** Lag-1 correlation along a run is 0.63 to 0.73 of observed. Wet spells need all 18 leads, so they aren't measured here.

Persistence is measured along each run's leads, and the black line is the target. A line below it means the draws forget the storm from one hour to the next. v1.8 forecasts the focal cell only, so its target is the dashed black line.

![Persistence](images/persistence_validation.png)

<details><summary>Persistence values</summary>

A version fitted at fewer leads only counts the pairs of leads it has, and its wet spells are left out because they would be cut short.

Each cell reads $\color{#00b894}{\blacksquare}$ v3.0 | $\color{#6b6b6b}{\blacksquare}$ raw HRRR | $\color{#b0b0b0}{\blacksquare}$ v1.8. ★ marks the value closest to the target, and nothing is marked when they all tie. v1.8 (focal cell only) is never marked, since the target differs.

| measure | whole run | observed | observed, focal cell |
| --- | --- | --- | --- |
| lag-1 correlation | $\color{#00b894}{\textsf{0.41}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.54}}}$ \| $\color{#b0b0b0}{\textsf{0.59}}$ | 0.59 | 0.57 |
| lag-3 correlation | ★ $\color{#00b894}{\textsf{\textbf{0.27}}}$ \| $\color{#6b6b6b}{\textsf{0.23}}$ \| $\color{#b0b0b0}{\textsf{0.29}}$ | 0.26 | 0.27 |
| lag-6 correlation | $\color{#00b894}{\textsf{0.14}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.18}}}$ \| $\color{#b0b0b0}{\textsf{0.15}}$ | 0.16 | 0.16 |
| chance the next hour is wet, after a wet hour | $\color{#00b894}{\textsf{0.45}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.63}}}$ \| $\color{#b0b0b0}{\textsf{0.54}}$ | 0.61 | 0.61 |
| share of wet spells of 3 h or more | – \| – \| $\color{#b0b0b0}{\textsf{0.24}}$ | – | 0.33 |
| share of wet spells of 6 h or more | – \| – \| $\color{#b0b0b0}{\textsf{0.05}}$ | – | 0.07 |

</details>

## Totals over several hours

**Result.** For totals of the 15 km mean, CRPS skill is +0.35 and the 90% range holds 0.71 of observations.

Rain summed over consecutive leads of the same run, which is closer to what drives flash floods than any one hour. Draws made for each cell and hour on their own give totals with too narrow a range.

The filled block is the value closest to the target, and nothing is filled when they all tie.

<img src="images/table_totals_validation.png" alt="Totals table" width="398">

<details><summary>Totals table as text</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.0 | $\color{#f2a600}{\blacksquare}$ climatology. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 to 3 h |
| --- | --- |
| CRPS skill, single cells (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.437}}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ |
| CRPS skill, 15 km mean (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.349}}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ |
| inside 90% range, single cells (target 0.90) | $\color{#00b894}{\textsf{0.95}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.94}}}$ |
| inside 90% range, 15 km mean (target 0.90) | $\color{#00b894}{\textsf{0.71}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.94}}}$ |

</details>

## Skill by area and variogram score

**Result.** Skill against climatology is above 0 at every lead for the 15 km mean and at 1 of 7 leads (1 h) for the variogram score. At 7 h they are +0.07 and -0.29.

The area panels score the mean over a square window, where draws made for each cell on its own lose skill as the window grows. The variogram score (Scheuerer and Hamill 2015) checks whether differences between pairs of cells match the observed ones.

![Skill by area and variogram score](images/area_skill_validation.png)

<details><summary>Area and variogram values</summary>

Each cell reads $\color{#00b894}{\blacksquare}$ v3.0 | $\color{#6b6b6b}{\blacksquare}$ raw HRRR | $\color{#f2a600}{\blacksquare}$ climatology. ★ marks the value closest to the target, and nothing is marked when they all tie.

| measure | 1 h | 6 h |
| --- | --- | --- |
| 3 km mean CRPS skill (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.418}}}$ \| $\color{#6b6b6b}{\textsf{+0.131}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.250}}}$ \| $\color{#6b6b6b}{\textsf{-0.315}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ |
| 15 km mean CRPS skill (target 1) | ★ $\color{#00b894}{\textsf{\textbf{+0.345}}}$ \| $\color{#6b6b6b}{\textsf{+0.183}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | ★ $\color{#00b894}{\textsf{\textbf{+0.072}}}$ \| $\color{#6b6b6b}{\textsf{-0.226}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ |
| variogram score per pair (target 0) | $\color{#00b894}{\textsf{0.032}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{0.028}}}$ \| $\color{#f2a600}{\textsf{0.042}}$ | $\color{#00b894}{\textsf{0.057}}$ \| $\color{#6b6b6b}{\textsf{0.056}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{0.042}}}$ |
| variogram skill (target 1) | $\color{#00b894}{\textsf{+0.236}}$ \| ★ $\color{#6b6b6b}{\textsf{\textbf{+0.331}}}$ \| $\color{#f2a600}{\textsf{+0.000}}$ | $\color{#00b894}{\textsf{-0.339}}$ \| $\color{#6b6b6b}{\textsf{-0.319}}$ \| ★ $\color{#f2a600}{\textsf{\textbf{+0.000}}}$ |

</details>
