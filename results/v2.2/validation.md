# v2.2 validation report

[← All results](../README.md)

**Modifies v2.0 to scale the gamma's sd by exp(g * log1p(blend)), so the amount can be wider when HRRR or radar show heavy rain.** No change in the tail. g is slightly negative (-0.08, 90% interval -0.10 to -0.06), so the amount gets a little narrower when HRRR or radar show heavy rain, and the power p rises from 1.00 to 1.11 to make up for it. The draws still have 0.67 times the observed hours above 7.6 mm in 2024 and in training, and scores match v2.0 (focal CRPS 0.206 mm). Neither a wider spread with heavy HRRR forecasts nor the gamma's shape on its own lets the draws reach the observed tail. The fit takes 23 minutes

*Interim report. The v2 metrics and plots are still to be chosen, so this page lists the saved scores only.*

Generated 2026-12-14 12:28. Fitted on 2021-06-01 to 2021-08-31, 2022-06-01 to 2022-08-31, 2023-06-01 to 2023-08-31 over a 5 x 5 block of cells around the focal cell at lead 12 h; scored on 2024-06-01 to 2024-08-31.

## Fit health

Worst R-hat 1.0050, smallest bulk ESS 1787 and tail ESS 2388 across 11 parameters. 0 divergences, 0 draws at the max tree depth, 15 leapfrog steps per draw. Fit 23 min, predict 0.9 min.

## Focal cell

The focal cell at 12 h, with v1.8 (fitted to this cell alone) for comparison. Lower is better.

| forecast | CRPS (mm) | Brier | heavy-rain CRPS (mm) | hours | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v2.2 | 0.206 | 0.0929 | 0.0316 | 2,191 | 10 | 25.8 | 43.6 |
| v1.8 | 0.206 | 0.0923 | 0.0317 | 2,191 | 10 | 25.8 | 73.7 |
| raw HRRR | 0.345 | 0.131 | 0.0672 | 2,191 | 10 | 25.8 | 18.1 |
| climatology | 0.244 | 0.111 | 0.0333 | 2,191 | 10 | 25.8 | 19.9 |

## Whole block

All 25 cells pooled.

| forecast | CRPS (mm) | Brier | heavy-rain CRPS (mm) | hours | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| v2.2 | 0.189 | 0.0832 | 0.029 | 54,775 | 288 | 39.2 | 67 |
| raw HRRR | 0.335 | 0.122 | 0.0734 | 54,775 | 288 | 39.2 | 41.7 |
| climatology | 0.226 | 0.102 | 0.0306 | 54,775 | 288 | 39.2 | 27 |

## Appendix

<details><summary>Scores by cell</summary>

Cells are given as offsets from the focal cell (east, north). Skill is against climatology, so higher is better.

| cell (east, north) | CRPS skill | Brier skill | heavy hours | obs max (mm) | largest draw (mm) |
| --- | --- | --- | --- | --- | --- |
| -2, +2 | 0.175 | 0.183 | 9 | 14.5 | 62.4 |
| -1, +2 | 0.175 | 0.181 | 10 | 13.2 | 41.8 |
| +0, +2 | 0.184 | 0.207 | 9 | 19.8 | 46.5 |
| +1, +2 | 0.195 | 0.203 | 10 | 22.1 | 48 |
| +2, +2 | 0.196 | 0.213 | 14 | 22 | 46.3 |
| -2, +1 | 0.157 | 0.193 | 10 | 16.7 | 64.4 |
| -1, +1 | 0.163 | 0.201 | 8 | 22.8 | 44.4 |
| +0, +1 | 0.168 | 0.172 | 10 | 26.5 | 43.7 |
| +1, +1 | 0.176 | 0.189 | 12 | 22.1 | 49.3 |
| +2, +1 | 0.176 | 0.196 | 13 | 31.8 | 51.1 |
| -2, +0 | 0.147 | 0.189 | 11 | 29.9 | 53.8 |
| -1, +0 | 0.146 | 0.187 | 10 | 27.1 | 42.1 |
| +0, +0 | 0.158 | 0.167 | 10 | 25.8 | 43.6 |
| +1, +0 | 0.169 | 0.178 | 12 | 26.4 | 47.9 |
| +2, +0 | 0.165 | 0.193 | 15 | 39.2 | 48.3 |
| -2, -1 | 0.137 | 0.175 | 14 | 27.5 | 51.6 |
| -1, -1 | 0.139 | 0.144 | 13 | 26.9 | 47 |
| +0, -1 | 0.144 | 0.147 | 12 | 27.3 | 46.4 |
| +1, -1 | 0.166 | 0.174 | 13 | 25.3 | 44.9 |
| +2, -1 | 0.168 | 0.192 | 12 | 33.4 | 59.3 |
| -2, -2 | 0.132 | 0.156 | 14 | 26.8 | 54.2 |
| -1, -2 | 0.141 | 0.154 | 12 | 28.5 | 54.7 |
| +0, -2 | 0.154 | 0.166 | 11 | 25.3 | 47.7 |
| +1, -2 | 0.169 | 0.178 | 11 | 26.1 | 67 |
| +2, -2 | 0.177 | 0.195 | 13 | 33.2 | 61.6 |

</details>
