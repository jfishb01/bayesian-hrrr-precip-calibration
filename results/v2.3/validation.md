# v2.3 validation report

[← All results](../README.md)

**Modifies v2.0 to give each cell its own chance of rain and amount intercepts, partially pooled across cells and correlated with each other.** Cells differ only a little. The sd of the cell offsets is 0.16 on the logit scale for the chance of rain and 0.09 on the log scale for the amount, and the two are correlated (0.71), so cells that rain more often also rain harder. Scores improve slightly over v2.0 (focal CRPS 0.205 vs 0.206 mm, block Brier 0.0829 vs 0.0832) and the heavy-rain ratio rises from 0.67 to 0.70. Within bands of the HRRR amount the cells' bias no longer differs by more than chance, so the HRRR coefficient doesn't need to vary by cell. All cells share one misfit instead. In training the draws give 1.26 times the observed rain when HRRR is dry, 0.54 times at 0.1-1 mm, 0.74 at 1-3 mm and 1.40 above 3 mm, so the effect of HRRR isn't a straight line in log1p(blend). The fit takes 36 minutes vs 17 for v2.0

*Interim report. The v2 metrics and plots are still to be chosen, so this page lists the saved scores only.*

Generated 2026-12-14 14:19. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 over a 5 x 5 block of cells around the focal cell at lead 12 h; scored on 2024-06-01 to 2024-08-31.

## Fit health

Worst R-hat 1.0043, smallest bulk ESS 571 and tail ESS 949 across 63 parameters. 0 divergences, 0 draws at the max tree depth, 20.3 leapfrog steps per draw. Fit 36 min, predict 0.8 min.

## Focal cell

The focal cell at 12 h, with v1.8 (fitted to this cell alone) for comparison. Lower is better.

| forecast | CRPS (mm) | Brier | heavy-rain CRPS (mm) | hours | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v2.3 | 0.205 | 0.0922 | 0.0314 | 2,191 | 10 | 25.8 | 64.1 |
| v1.8 | 0.206 | 0.0923 | 0.0317 | 2,191 | 10 | 25.8 | 73.7 |
| raw HRRR | 0.345 | 0.131 | 0.0672 | 2,191 | 10 | 25.8 | 18.1 |
| climatology | 0.244 | 0.111 | 0.0333 | 2,191 | 10 | 25.8 | 19.9 |

## Whole block

All 25 cells pooled.

| forecast | CRPS (mm) | Brier | heavy-rain CRPS (mm) | hours | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v2.3 | 0.188 | 0.0829 | 0.0289 | 54,775 | 288 | 39.2 | 78.7 |
| raw HRRR | 0.335 | 0.122 | 0.0734 | 54,775 | 288 | 39.2 | 41.7 |
| climatology | 0.226 | 0.102 | 0.0306 | 54,775 | 288 | 39.2 | 27 |

## Appendix

<details><summary>Scores by cell</summary>

Cells are given as offsets from the focal cell (east, north). Skill is against climatology, so higher is better.

| cell (east, north) | CRPS skill | Brier skill | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- |
| -2, +2 | 0.176 | 0.182 | 9 | 14.5 | 63.1 |
| -1, +2 | 0.18 | 0.186 | 10 | 13.2 | 53.2 |
| +0, +2 | 0.196 | 0.223 | 9 | 19.8 | 53.4 |
| +1, +2 | 0.203 | 0.211 | 10 | 22.1 | 53.4 |
| +2, +2 | 0.198 | 0.212 | 14 | 22 | 50.3 |
| -2, +1 | 0.159 | 0.192 | 10 | 16.7 | 58.2 |
| -1, +1 | 0.17 | 0.207 | 8 | 22.8 | 46.9 |
| +0, +1 | 0.178 | 0.183 | 10 | 26.5 | 75.1 |
| +1, +1 | 0.183 | 0.195 | 12 | 22.1 | 64 |
| +2, +1 | 0.177 | 0.195 | 13 | 31.8 | 53.8 |
| -2, +0 | 0.15 | 0.188 | 11 | 29.9 | 56.6 |
| -1, +0 | 0.152 | 0.187 | 10 | 27.1 | 55.7 |
| +0, +0 | 0.162 | 0.173 | 10 | 25.8 | 64.1 |
| +1, +0 | 0.169 | 0.177 | 12 | 26.4 | 64.1 |
| +2, +0 | 0.167 | 0.189 | 15 | 39.2 | 59.7 |
| -2, -1 | 0.138 | 0.172 | 14 | 27.5 | 62.1 |
| -1, -1 | 0.143 | 0.148 | 13 | 26.9 | 63.9 |
| +0, -1 | 0.15 | 0.16 | 12 | 27.3 | 54.5 |
| +1, -1 | 0.167 | 0.177 | 13 | 25.3 | 60.7 |
| +2, -1 | 0.171 | 0.193 | 12 | 33.4 | 54.3 |
| -2, -2 | 0.135 | 0.153 | 14 | 26.8 | 67.6 |
| -1, -2 | 0.143 | 0.153 | 12 | 28.5 | 53.3 |
| +0, -2 | 0.156 | 0.172 | 11 | 25.3 | 78.7 |
| +1, -2 | 0.169 | 0.179 | 11 | 26.1 | 51.2 |
| +2, -2 | 0.184 | 0.198 | 13 | 33.2 | 58.7 |

</details>
