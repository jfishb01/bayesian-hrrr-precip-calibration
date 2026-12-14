# v2.1 validation report

[← All results](../README.md)

**Modifies v2.0 to use an extended generalized Pareto amount in place of the gamma, with a tail shape xi and a small-amount shape kappa shared by every cell.** The draws come closer to the observed number of hours above 7.6 mm (0.94 times the observed count in 2024 and 1.13 in training, vs 0.67 for v2.0), but the tail runs away. xi sits against its upper bound of 0.5 (0.46-0.50), about 30% of draws have a wettest hour above twice the one observed at their cell, and the largest draw is 8,045 mm. One tail shape fitted to every wet hour is set by the many small amounts and not by the heavy ones. Scores barely change from v2.0 (focal CRPS 0.207 vs 0.206 mm), since the CRPS hardly sees rare huge draws. The fit takes 29 minutes

*Interim report. The v2 metrics and plots are still to be chosen, so this page lists the saved scores only.*

Generated 2026-12-14 13:07. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 over a 5 x 5 block of cells around the focal cell at lead 12 h; scored on 2024-06-01 to 2024-08-31.

## Fit health

Worst R-hat 1.0030, smallest bulk ESS 1405 and tail ESS 1564 across 10 parameters. 0 divergences, 0 draws at the max tree depth, 23 leapfrog steps per draw. Fit 29 min, predict 0.8 min.

## Focal cell

The focal cell at 12 h, with v1.8 (fitted to this cell alone) for comparison. Lower is better.

| forecast | CRPS (mm) | Brier | heavy-rain CRPS (mm) | hours | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v2.1 | 0.207 | 0.0927 | 0.0315 | 2,191 | 10 | 25.8 | 3.66e+03 |
| v1.8 | 0.206 | 0.0923 | 0.0317 | 2,191 | 10 | 25.8 | 73.7 |
| raw HRRR | 0.345 | 0.131 | 0.0672 | 2,191 | 10 | 25.8 | 18.1 |
| climatology | 0.244 | 0.111 | 0.0333 | 2,191 | 10 | 25.8 | 19.9 |

## Whole block

All 25 cells pooled.

| forecast | CRPS (mm) | Brier | heavy-rain CRPS (mm) | hours | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v2.1 | 0.189 | 0.0832 | 0.0288 | 54,775 | 288 | 39.2 | 8.04e+03 |
| raw HRRR | 0.335 | 0.122 | 0.0734 | 54,775 | 288 | 39.2 | 41.7 |
| climatology | 0.226 | 0.102 | 0.0306 | 54,775 | 288 | 39.2 | 27 |

## Appendix

<details><summary>Scores by cell</summary>

Cells are given as offsets from the focal cell (east, north). Skill is against climatology, so higher is better.

| cell (east, north) | CRPS skill | Brier skill | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- |
| -2, +2 | 0.171 | 0.184 | 9 | 14.5 | 1.23e+03 |
| -1, +2 | 0.169 | 0.184 | 10 | 13.2 | 1.95e+03 |
| +0, +2 | 0.179 | 0.21 | 9 | 19.8 | 1.77e+03 |
| +1, +2 | 0.193 | 0.206 | 10 | 22.1 | 8.04e+03 |
| +2, +2 | 0.194 | 0.214 | 14 | 22 | 4.8e+03 |
| -2, +1 | 0.154 | 0.194 | 10 | 16.7 | 739 |
| -1, +1 | 0.159 | 0.202 | 8 | 22.8 | 1.55e+03 |
| +0, +1 | 0.165 | 0.174 | 10 | 26.5 | 1.11e+03 |
| +1, +1 | 0.173 | 0.19 | 12 | 22.1 | 4.85e+03 |
| +2, +1 | 0.176 | 0.197 | 13 | 31.8 | 1.94e+03 |
| -2, +0 | 0.145 | 0.189 | 11 | 29.9 | 2.06e+03 |
| -1, +0 | 0.144 | 0.189 | 10 | 27.1 | 1.05e+03 |
| +0, +0 | 0.154 | 0.168 | 10 | 25.8 | 3.66e+03 |
| +1, +0 | 0.167 | 0.179 | 12 | 26.4 | 1.73e+03 |
| +2, +0 | 0.166 | 0.192 | 15 | 39.2 | 1.77e+03 |
| -2, -1 | 0.136 | 0.176 | 14 | 27.5 | 993 |
| -1, -1 | 0.136 | 0.145 | 13 | 26.9 | 2.02e+03 |
| +0, -1 | 0.14 | 0.15 | 12 | 27.3 | 2.91e+03 |
| +1, -1 | 0.165 | 0.176 | 13 | 25.3 | 1.66e+03 |
| +2, -1 | 0.172 | 0.191 | 12 | 33.4 | 2.59e+03 |
| -2, -2 | 0.131 | 0.153 | 14 | 26.8 | 2.22e+03 |
| -1, -2 | 0.14 | 0.151 | 12 | 28.5 | 1.45e+03 |
| +0, -2 | 0.153 | 0.169 | 11 | 25.3 | 850 |
| +1, -2 | 0.17 | 0.178 | 11 | 26.1 | 3.39e+03 |
| +2, -2 | 0.185 | 0.193 | 13 | 33.2 | 1.65e+03 |

</details>
