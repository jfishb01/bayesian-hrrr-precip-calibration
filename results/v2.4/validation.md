# v2.4 validation report

[← All results](../README.md)

**Modifies v2.3 to add the largest HRRR amount within 5 cells (15 km) in the same hour as a predictor of both the chance of rain and the amount, for storms HRRR puts slightly in the wrong place.** The neighbourhood max takes over much of the HRRR signal. Its coefficient is 0.87 on the logit scale for the chance of rain (90% interval 0.84 to 0.89) and 0.16 on the log scale for the amount, while the cell's own blend drops from 1.84 to 0.65 and from 0.30 to 0.13. Scores improve over v2.3 (focal CRPS 0.203 vs 0.205 mm, block CRPS 0.186 vs 0.188, block Brier 0.0808 vs 0.0829) and the heavy-rain ratio rises from 0.70 to 0.72. The misfit by HRRR band shrinks but doesn't go away. When the cell's HRRR is dry the draws give 1.36 times the observed rain (1.68 for v2.3), and still only 0.6% of their wet hours go above 7.6 mm vs 3.7% observed. That fits the neighbourhood check, where only 22% of these heavy hours had HRRR rain within 5 cells in the same hour but 55% did within the hour before or after. The fit takes 55 minutes

*Interim report. The v2 metrics and plots are still to be chosen, so this page lists the saved scores only.*

Generated 2026-12-14 18:41. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 over a 5 x 5 block of cells around the focal cell at lead 12 h; scored on 2024-06-01 to 2024-08-31.

## Fit health

Worst R-hat 1.0061, smallest bulk ESS 946 and tail ESS 1437 across 65 parameters. 0 divergences, 0 draws at the max tree depth, 22.1 leapfrog steps per draw. Fit 55 min, predict 1.7 min.

## Focal cell

The focal cell at 12 h, with v1.8 (fitted to this cell alone) for comparison. Lower is better.

| forecast | CRPS (mm) | Brier | heavy-rain CRPS (mm) | hours | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v2.4 | 0.203 | 0.0901 | 0.0313 | 2,191 | 10 | 25.8 | 59.4 |
| v1.8 | 0.206 | 0.0923 | 0.0317 | 2,191 | 10 | 25.8 | 73.7 |
| raw HRRR | 0.345 | 0.131 | 0.0672 | 2,191 | 10 | 25.8 | 18.1 |
| climatology | 0.244 | 0.111 | 0.0333 | 2,191 | 10 | 25.8 | 19.9 |

## Whole block

All 25 cells pooled.

| forecast | CRPS (mm) | Brier | heavy-rain CRPS (mm) | hours | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v2.4 | 0.186 | 0.0808 | 0.029 | 54,775 | 288 | 39.2 | 84.3 |
| raw HRRR | 0.335 | 0.122 | 0.0734 | 54,775 | 288 | 39.2 | 41.7 |
| climatology | 0.226 | 0.102 | 0.0306 | 54,775 | 288 | 39.2 | 27 |

## Appendix

<details><summary>Scores by cell</summary>

Cells are given as offsets from the focal cell (east, north). Skill is against climatology, so higher is better.

| cell (east, north) | CRPS skill | Brier skill | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- |
| -2, +2 | 0.189 | 0.205 | 9 | 14.5 | 70.4 |
| -1, +2 | 0.193 | 0.198 | 10 | 13.2 | 60.1 |
| +0, +2 | 0.198 | 0.229 | 9 | 19.8 | 58.3 |
| +1, +2 | 0.198 | 0.224 | 10 | 22.1 | 60.1 |
| +2, +2 | 0.196 | 0.224 | 14 | 22 | 43.9 |
| -2, +1 | 0.184 | 0.219 | 10 | 16.7 | 55.7 |
| -1, +1 | 0.19 | 0.219 | 8 | 22.8 | 58.5 |
| +0, +1 | 0.182 | 0.2 | 10 | 26.5 | 61.5 |
| +1, +1 | 0.181 | 0.213 | 12 | 22.1 | 48.9 |
| +2, +1 | 0.182 | 0.219 | 13 | 31.8 | 50.3 |
| -2, +0 | 0.175 | 0.203 | 11 | 29.9 | 44.5 |
| -1, +0 | 0.173 | 0.216 | 10 | 27.1 | 47.4 |
| +0, +0 | 0.171 | 0.192 | 10 | 25.8 | 59.4 |
| +1, +0 | 0.174 | 0.206 | 12 | 26.4 | 63.9 |
| +2, +0 | 0.164 | 0.211 | 15 | 39.2 | 76.1 |
| -2, -1 | 0.165 | 0.203 | 14 | 27.5 | 51.6 |
| -1, -1 | 0.169 | 0.173 | 13 | 26.9 | 46.1 |
| +0, -1 | 0.166 | 0.188 | 12 | 27.3 | 53.6 |
| +1, -1 | 0.17 | 0.194 | 13 | 25.3 | 56.2 |
| +2, -1 | 0.168 | 0.207 | 12 | 33.4 | 58.2 |
| -2, -2 | 0.162 | 0.188 | 14 | 26.8 | 84.3 |
| -1, -2 | 0.167 | 0.188 | 12 | 28.5 | 54.7 |
| +0, -2 | 0.167 | 0.194 | 11 | 25.3 | 58 |
| +1, -2 | 0.172 | 0.197 | 11 | 26.1 | 48.1 |
| +2, -2 | 0.183 | 0.222 | 13 | 33.2 | 55.9 |

</details>
