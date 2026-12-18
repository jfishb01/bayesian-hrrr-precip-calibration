# v2.0 validation report

[← All results](../README.md)

**v1.6 fitted to a 5 x 5 block of cells around the focal cell at a 12 h lead time, with one set of parameters shared by every cell.** Pooling 25 cells costs nothing at the focal cell, where scores match v1.8 at 12 h (CRPS 0.206 mm for both), and every cell beats climatology (CRPS skill 0.13-0.20). The fit takes 17 minutes with no divergences. The tail is still too light. With 288 heavy hours across the block, the draws have 0.67 times as many hours above 7.6 mm as observed, both in 2024 and in training, the same as v1.8 in training at 12 h. So the shortfall comes from the model's form and not from too few heavy hours at one cell. The typical wettest hour at the focal cell is 15 mm vs 25.8 mm observed

*Interim report. The v2 metrics and plots are still to be chosen, so this page lists the saved scores only.*

Generated 2026-12-14 11:56. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 over a 5 x 5 block of cells around the focal cell at lead 12 h; scored on 2024-06-01 to 2024-08-31.

## Fit health

Worst R-hat 1.0019, smallest bulk ESS 1547 and tail ESS 2328 across 10 parameters. 0 divergences, 0 draws at the max tree depth, 13.4 leapfrog steps per draw. Fit 17 min, predict 1.1 min.

## Focal cell

The focal cell at 12 h, with v1.8 (fitted to this cell alone) for comparison. Lower is better.

| forecast | CRPS (mm) | Brier | heavy-rain CRPS (mm) | hours | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v2.0 | 0.206 | 0.0928 | 0.0316 | 2,191 | 10 | 25.8 | 56.3 |
| v1.8 | 0.206 | 0.0923 | 0.0317 | 2,191 | 10 | 25.8 | 73.7 |
| raw HRRR | 0.345 | 0.131 | 0.0672 | 2,191 | 10 | 25.8 | 18.1 |
| climatology | 0.244 | 0.111 | 0.0333 | 2,191 | 10 | 25.8 | 19.9 |

## Whole block

All 25 cells pooled.

| forecast | CRPS (mm) | Brier | heavy-rain CRPS (mm) | hours | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v2.0 | 0.189 | 0.0832 | 0.0289 | 54,775 | 288 | 39.2 | 70.4 |
| raw HRRR | 0.335 | 0.122 | 0.0734 | 54,775 | 288 | 39.2 | 41.7 |
| climatology | 0.226 | 0.102 | 0.0306 | 54,775 | 288 | 39.2 | 27 |

## Appendix

<details><summary>Scores by cell</summary>

Cells are given as offsets from the focal cell (east, north). Skill is against climatology, so higher is better.

| cell (east, north) | CRPS skill | Brier skill | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- |
| -2, +2 | 0.175 | 0.183 | 9 | 14.5 | 56.6 |
| -1, +2 | 0.177 | 0.182 | 10 | 13.2 | 60.8 |
| +0, +2 | 0.186 | 0.208 | 9 | 19.8 | 46.9 |
| +1, +2 | 0.197 | 0.204 | 10 | 22.1 | 50.5 |
| +2, +2 | 0.197 | 0.214 | 14 | 22 | 54.3 |
| -2, +1 | 0.158 | 0.193 | 10 | 16.7 | 55.4 |
| -1, +1 | 0.165 | 0.202 | 8 | 22.8 | 47 |
| +0, +1 | 0.17 | 0.173 | 10 | 26.5 | 53.1 |
| +1, +1 | 0.176 | 0.19 | 12 | 22.1 | 49.5 |
| +2, +1 | 0.178 | 0.198 | 13 | 31.8 | 56.7 |
| -2, +0 | 0.148 | 0.189 | 11 | 29.9 | 53.6 |
| -1, +0 | 0.149 | 0.188 | 10 | 27.1 | 47.5 |
| +0, +0 | 0.158 | 0.168 | 10 | 25.8 | 56.3 |
| +1, +0 | 0.169 | 0.179 | 12 | 26.4 | 46.7 |
| +2, +0 | 0.165 | 0.192 | 15 | 39.2 | 67.8 |
| -2, -1 | 0.137 | 0.174 | 14 | 27.5 | 64.1 |
| -1, -1 | 0.14 | 0.146 | 13 | 26.9 | 65.7 |
| +0, -1 | 0.146 | 0.148 | 12 | 27.3 | 51.8 |
| +1, -1 | 0.167 | 0.175 | 13 | 25.3 | 48.6 |
| +2, -1 | 0.168 | 0.193 | 12 | 33.4 | 56.7 |
| -2, -2 | 0.134 | 0.155 | 14 | 26.8 | 66.5 |
| -1, -2 | 0.143 | 0.155 | 12 | 28.5 | 53.9 |
| +0, -2 | 0.155 | 0.168 | 11 | 25.3 | 51.6 |
| +1, -2 | 0.171 | 0.178 | 11 | 26.1 | 60.2 |
| +2, -2 | 0.179 | 0.196 | 13 | 33.2 | 70.4 |

</details>
