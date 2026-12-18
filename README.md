# Bayesian HRRR Precipitation Calibration

This project uses Bayesian models to turn NOAA's single-member HRRR precipitation forecast into a calibrated forecast ensemble for a small, flash-flood-prone Vermont watershed (Ranch Brook). Models are fit in Stan against MRMS radar observations and compared with raw HRRR and climatology. The current stage (v2) models a block of grid cells around the watershed at a 12 hour lead time.

The full write-up (data, model, checks, results, and limitations) is in [report.md](./report.md). The current best model and every version's scores are in the [Model Versions](#model-versions) table below.

# Model Versions

This table is generated from [results/notes.yaml](results/notes.yaml) and each run's scores, so edit those instead of the table. Scores are domain-level validation scores (a lower score is better). Each group of versions is scored on its own set of cells and lead times, so only compare a version against its own group's HRRR baseline and siblings. Do not compare against versions in other groups.

Model versions are categorized as follows:

- **v0.***: Models for a single cell at a single lead time
- **v1.***: Models for a single cell at all lead times
- **v2.***: Models for all cells at a single lead time (current stage)
- **v3.***: Models for all cells at all lead times (future work)
- **v4+.***: Any significant model re-work for follow-up improvements (future work)

Quick tests of new modeling ideas use the `--quick` mode. For v1 it fits lead times 1 and 12 h only, and for v2 a 3 x 3 block of cells instead of 5 x 5. v1.8, the per-lead gamma hurdle with draws linked across lead times, is the recommended v1 model. The censored shifted gamma (v0.8, v1.0-v1.3) was replaced once the radar term showed it could not use HRRR's short-lead skill, and it was also slower to fit.

v2 fits the v1.6 gamma hurdle over a 5 x 5 block of cells centred on the watershed's focal cell at a 12 h lead time. Pooling across cells gives the model many more heavy-rain hours to learn the tail from, which is where v1 is weakest. Each step makes one change, and versions are numbered as they are built.

- **Shared parameters** for every cell (complete pooling).
- **Per-cell intercepts** for the chance of rain and the amount, partially pooled across cells and correlated with each other.
- **HRRR coefficient by cell** (optional), only if the cells' calibration against HRRR fans out as HRRR rises once the intercepts vary by cell. After the per-cell intercepts it doesn't, so this step is skipped.
- **Curved HRRR effect**, since every cell's draws give too much rain when HRRR is dry or heavy and too little in between, even in training. Tried and shelved, since the curve mostly stands in for storms HRRR puts slightly off in place or time.
- **Neighbourhood HRRR predictors** (the max or mean over nearby cells in the same hour), for storms HRRR puts slightly in the wrong place. v3 also looks at the hours before and after.
- **Spatial copula** that links the cells in each draw, so watershed totals are realistic.
- **Larger block**, as v1 went from six lead times to all 18.
- **Elevation as a cell-level predictor**, so new cells start from a sensible value.

The focal cell at 12 h is compared against v1.8 at 12 h.

v3 then combines v1 and v2. One v3 version will share across lead times the parameters that barely change with lead in v1.7 (the gamma spread and power and the other predictors' coefficients), and let only the intercepts, the HRRR coefficient and the radar weight vary by lead. This matters most in v3, where the parameter count grows with the number of cells.

Fit time grows with the number of rows, so two options are held in reserve for when more cells are added. Fast approximations of the posterior (Pathfinder or Laplace) could be used for exploratory fits, with full sampling kept for committed versions. Fits over many cells could use a subsample of cells or hours and predict over the full grid.

Near the final model stage, bootstrap confidence intervals on the score differences between versions (and a check across sampler seeds) will be added to tell real gains apart from noise. Until then, small score differences between versions should be read with caution.

<!-- results:start -->
| Version | Description | Brier | CRPS (mm) | Obs max (mm) | Model max (mm) | Largest draw (mm) | Takeaways | Reports |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| [**v2**](results/v2/) | **Block of cells, 12 h lead time** |  |  |  |  |  |  |  |
| *HRRR baseline* | *Raw HRRR forecast on the v2 scoring set* | *0.122* | *0.335* | *39.2* | *41.7* | *41.7* |  |  |
| [v2.4](results/v2.4/validation.md) | Modifies v2.3 to add the largest HRRR amount within 5 cells (15 km) in the same hour as a predictor of both the chance of rain and the amount, for storms HRRR puts slightly in the wrong place | 0.0808 | 0.186 | 39.2 | 29.5 (22.8-42.7) | 84.3 | The neighbourhood max takes over much of the HRRR signal. Its coefficient is 0.87 on the logit scale for the chance of rain (90% interval 0.84 to 0.89) and 0.16 on the log scale for the amount, while the cell's own blend drops from 1.84 to 0.65 and from 0.30 to 0.13. Scores improve over v2.3 (focal CRPS 0.203 vs 0.205 mm, block CRPS 0.186 vs 0.188, block Brier 0.0808 vs 0.0829) and the heavy-rain ratio rises from 0.70 to 0.72. The misfit by HRRR band shrinks but doesn't go away. When the cell's HRRR is dry the draws give 1.36 times the observed rain (1.68 for v2.3), and still only 0.6% of their wet hours go above 7.6 mm vs 3.7% observed. That fits the neighbourhood check, where only 22% of these heavy hours had HRRR rain within 5 cells in the same hour but 55% did within the hour before or after. The fit takes 55 minutes | [validation](results/v2.4/validation.md) |
| [v2.3](results/v2.3/validation.md) | Modifies v2.0 to give each cell its own chance of rain and amount intercepts, partially pooled across cells and correlated with each other | 0.0829 | 0.188 | 39.2 | 30.7 (23.3-45.4) | 78.7 | Cells differ only a little. The sd of the cell offsets is 0.16 on the logit scale for the chance of rain and 0.09 on the log scale for the amount, and the two are correlated (0.71), so cells that rain more often also rain harder. Scores improve slightly over v2.0 (focal CRPS 0.205 vs 0.206 mm, block Brier 0.0829 vs 0.0832) and the heavy-rain ratio rises from 0.67 to 0.70. Within bands of the HRRR amount the cells' bias no longer differs by more than chance, so the HRRR coefficient doesn't need to vary by cell. All cells share one misfit instead. In training the draws give 1.26 times the observed rain when HRRR is dry, 0.54 times at 0.1-1 mm, 0.74 at 1-3 mm and 1.40 above 3 mm, so the effect of HRRR isn't a straight line in log1p(blend). The fit takes 36 minutes vs 17 for v2.0 | [validation](results/v2.3/validation.md) |
| [v2.2](results/v2.2/validation.md) | Modifies v2.0 to scale the gamma's sd by exp(g * log1p(blend)), so the amount can be wider when HRRR or radar show heavy rain | 0.0832 | 0.189 | 39.2 | 27.5 (21.5-39.5) | 67 | No change in the tail. g is slightly negative (-0.08, 90% interval -0.10 to -0.06), so the amount gets a little narrower when HRRR or radar show heavy rain, and the power p rises from 1.00 to 1.11 to make up for it. The draws still have 0.67 times the observed hours above 7.6 mm in 2024 and in training, and scores match v2.0 (focal CRPS 0.206 mm). Neither a wider spread with heavy HRRR forecasts nor the gamma's shape on its own lets the draws reach the observed tail. The fit takes 23 minutes | [validation](results/v2.2/validation.md) |
| [v2.1](results/v2.1/validation.md) | Modifies v2.0 to use an extended generalized Pareto amount in place of the gamma, with a tail shape xi and a small-amount shape kappa shared by every cell | 0.0832 | 0.189 | 39.2 | 175 (82.1-616) | 8.04e+03 | The draws come closer to the observed number of hours above 7.6 mm (0.94 times the observed count in 2024 and 1.13 in training, vs 0.67 for v2.0), but the tail runs away. xi sits against its upper bound of 0.5 (0.46-0.50), about 30% of draws have a wettest hour above twice the one observed at their cell, and the largest draw is 8,045 mm. One tail shape fitted to every wet hour is set by the many small amounts and not by the heavy ones. Scores barely change from v2.0 (focal CRPS 0.207 vs 0.206 mm), since the CRPS hardly sees rare huge draws. The fit takes 29 minutes | [validation](results/v2.1/validation.md) |
| [v2.0](results/v2.0/validation.md) | v1.6 fitted to a 5 x 5 block of cells around the focal cell at a 12 h lead time, with one set of parameters shared by every cell | 0.0832 | 0.189 | 39.2 | 29 (22.4-42.1) | 70.4 | Pooling 25 cells costs nothing at the focal cell, where scores match v1.8 at 12 h (CRPS 0.206 mm for both), and every cell beats climatology (CRPS skill 0.13-0.20). The fit takes 17 minutes with no divergences. The tail is still too light. With 288 heavy hours across the block, the draws have 0.67 times as many hours above 7.6 mm as observed, both in 2024 and in training, the same as v1.8 in training at 12 h. So the shortfall comes from the model's form and not from too few heavy hours at one cell. The typical wettest hour at the focal cell is 15 mm vs 25.8 mm observed | [validation](results/v2.0/validation.md) |
| [**v1**](results/v1/) | **Single cell, 1-18 h lead times** |  |  |  |  |  | v1.8 is the recommended model. The censored shifted gamma versions (v1.0-v1.3) could not use HRRR's short-lead skill, since one distribution set both the chance of rain and the amount. The per-lead hurdles (v1.4-v1.8) separate the two, beat v1.0 at every lead up to 12 h and beat raw HRRR at 1 h, and fit several times faster. Among the hurdles, v1.6's gamma with a fitted spread scores best and has the most realistic range of hourly amounts. v1.7 fits it at every lead from 1 to 18 h and v1.8 links its draws across lead times so each draw rises and falls like an observed storm. The extremes are still off at both ends. At 1 h about 1 in 20 draws has a wettest hour of 77 mm or more against 25.8 mm observed, and beyond 2 h the draws have about 30% too few heavy hours in training (heavy-rain ratio about 0.7) |  |
| *HRRR baseline* | *Raw HRRR forecast on the scoring set of v1.7-v1.8 (39,438 forecasts)* | *0.123* | *0.321* | *25.8* | *40* | *40* |  |  |
| [v1.8](results/v1.8/validation.md) | v1.7 with predictive draws linked across lead times by a Gaussian copula. Each run's draws follow an AR(1) latent series over lead hours, with the correlation set so the draws' lag-1 correlation matches the observed one in training | 0.0916 | 0.202 | 25.8 | 41.3 (27.4-78.3) | 184 | The fitted correlation is 0.70. The lag-1 correlation of the draws on 2024 is 0.59 vs 0.57 observed (0.22 for v1.7), and the chance a wet hour is followed by another is 0.54 vs 0.61 (0.29 for v1.7). Lags of 2-3 h also match, but at 6 h the draws are less correlated than observed in training (0.13 vs 0.18), so storms last a little longer than the AR(1) form allows. Hourly scores are the same as v1.7 since each hour's forecast is unchanged. CRPS of 3 h and 6 h totals improves slightly (0.534 vs 0.538 mm and 0.960 vs 0.981 mm) | [validation](results/v1.8/validation.md) · [prior](results/v1.8/prior.md) |
| [v1.7](results/v1.7/validation.md) | v1.6 fitted at every lead time from 1 to 18 h instead of six of them | 0.0916 | 0.203 | 25.8 | 41.6 (28.1-80.7) | 186 | The model beats raw HRRR and climatology at every lead, with CRPS rising from 0.161 mm at 1 h to 0.221 mm at 18 h. Scores at the shared leads match v1.6, as expected without pooling. The fit takes 23 minutes for 180 parameters with no divergences. Each hour is drawn independently, so draws jump around from one hour to the next. The lag-1 correlation of the draws is 0.22 vs 0.57 observed, and the chance that a wet hour is followed by another is 0.29 vs 0.61 (see the example paths) | [validation](results/v1.7/validation.md) · [prior](results/v1.7/prior.md) |
| *HRRR baseline* | *Raw HRRR forecast on the scoring set of v1.0-v1.6 (13,146 forecasts)* | *0.114* | *0.29* | *25.8* | *28.9* | *28.9* |  |  |
| [v1.6](results/v1.6/validation.md) | Modifies v1.5 to set the sd of the gamma amount to c * m^p, with p fitted at each lead instead of fixed at 0.5 | 0.0876 | 0.195 | 25.8 | 38 (22.7-81.1) | 211 | Best scores in the group (CRPS 0.195 mm, Brier 0.0876, heavy-rain CRPS 0.0318). p is 1.0-1.1 at every lead, so the spread grows in proportion to the mean as in the lognormal, but with the gamma's lighter tail. The largest draw is 211 mm vs 564 mm for v1.4 and 30 mm for v1.5. The typical max is realistic at 1 h (35 mm vs 25.8 mm observed) but low at 6-18 h (14-18 mm). Fitting p roughly doubled the leapfrog steps per draw (31 vs 15) and the fit takes 8 minutes vs 4 for v1.4 | [validation](results/v1.6/validation.md) · [prior](results/v1.6/prior.md) |
| [v1.5](results/v1.5/validation.md) | Modifies v1.4 to use gamma amounts in place of lognormal, with mean m and sd c * sqrt(m) as in v0.8 | 0.0878 | 0.199 | 25.8 | 15.8 (12.7-21.1) | 30.1 | Scores almost the same as v1.4 (CRPS 0.199 vs 0.197 mm) but the amounts are far too narrow. The typical max is 12-13 mm at every lead vs 25.8 mm observed and the largest draw is 30 mm. Hours above 7.6 mm are under-predicted by about half even in the training years, so the gamma's tail is the wrong shape for hourly amounts and not just a difference between years. The prior predictive is much better behaved than v1.4's (largest draw ~3,700 mm vs ~3e10 mm) | [validation](results/v1.5/validation.md) · [prior](results/v1.5/prior.md) |
| [v1.4](results/v1.4/validation.md) | Per-lead hurdle in place of the censored shifted gamma, with a logistic model for whether it rains and a lognormal for how much (the v0.5 structure). Both parts use the v1.3 blended amount with their own radar weight | 0.0876 | 0.197 | 25.8 | 62.9 (35.2-158) | 564 | Best v1 scores so far at every lead up to 12 h (CRPS 0.163 vs 0.207 mm for v1.0 at 1 h) and the first to beat raw HRRR at 1 h on Brier, CRPS and heavy-rain CRPS. Heavy-rain CRPS beats climatology at every lead. The fit takes about 4 minutes vs 21 for v1.3, since only wet hours enter the amount part. The lognormal sigma stays at 1.0-1.1 at every lead, so radar doesn't narrow it, and the largest draws reach several hundred mm (564 mm) | [validation](results/v1.4/validation.md) · [prior](results/v1.4/prior.md) |
| [v1.3](results/v1.3/validation.md) | Modifies v1.2 to combine HRRR and radar into one amount, log1p(w * radar + (1 - w) * hrrr), with the radar weight w fitted at each lead | 0.0916 | 0.221 | 25.8 | 62.4 (45.6-85.5) | 129 | Much better than v1.2 at 1 h (CRPS 0.251 vs 0.328 mm, typical max 62 vs 133 mm) and the radar weight falls with lead time as expected (0.60 at 1 h, 0.28 at 6 h, 0.04 at 18 h). Still worse than v1.0 on CRPS and heavy-rain CRPS at 1-6 h, and the same as v1.0 at 12-18 h. The coefficient on the blended amount is 1.69 at 1 h, so the latent mean grows faster than the amount. The 2024 hours with heavy HRRR and radar get latent means of 31-55 mm where 1-13 mm fell | [validation](results/v1.3/validation.md) |
| [v1.2](results/v1.2/validation.md) | Modifies v1.0 to add the radar-only MRMS amount in the hour ending at init as a predictor (log1p), with its own coefficient at each lead | 0.0909 | 0.237 | 25.8 | 133 (101-174) | 238 | Better Brier at short leads (0.080 vs 0.083 at 1 h) and the radar coefficient falls with lead time as expected (1.07 at 1 h, 0.35 at 18 h). But CRPS and heavy-rain CRPS are much worse at 1-6 h (CRPS 0.328 vs 0.207 mm at 1 h, typical max 133 mm vs 25.8 mm observed). A few 2024 hours had high HRRR, radar and moisture at once, a combination not seen in training. The log link multiplies their effects, which gave latent means of 55-126 mm where 1-13 mm fell. The shift stays near 0.2 mm at every lead | [validation](results/v1.2/validation.md) |
| v1.1 | Modifies v1.0 to fit the power p in the latent gamma's sd (c * m^p) at each lead instead of fixing it at 0.5 |  |  |  |  |  | Shelved without validation scores. At 1-6 h the fit raised p to 0.9-1.5 and the shift to 2-5 mm, with posterior correlations up to 0.99 between alpha, spread, p and shift. It only sampled well with a dense metric and took hours per fit. The fit bends the shift to separate the chance of rain from the amount, which suggests the problem at short leads is the chance of rain and not the shape of the amount distribution |  |
| [v1.0](results/v1.0/validation.md) | The v0.8 censored shifted gamma fitted separately at leads 1, 2, 3, 6, 12 and 18 h (own parameters at each lead, no pooling), with the shift capped at 2 mm | 0.0916 | 0.211 | 25.8 | 44.4 (33.5-61.7) | 96 | Beats climatology and raw HRRR on Brier and CRPS at every lead except 1 h, where raw HRRR has a better Brier and heavy-rain CRPS and ties on CRPS. Heavy-rain CRPS is worse than climatology at 1-6 h and the typical max is too high at short leads (40 mm at 1 h vs 25.8 mm observed). The 12 h scores match v0.8. Without the cap, leads 1-3 had a second mode with a 5-27 mm shift that mimics a censored normal and has no physical meaning. At 1 h that mode scored better (CRPS 0.170 vs 0.206 mm) but was very slow to sample | [validation](results/v1.0/validation.md) |
| [**v0**](results/v0/) | **Single cell, 12 h lead time** |  |  |  |  |  | v0.8 is the recommended model because of its realistic range of hourly amounts, even though it scores slightly worse than v0.5. The v0.6 and v0.7 choices were tuned on July 2023 and their gains did not carry over to 2024 |  |
| *HRRR baseline* | *Raw HRRR forecast on the v0 scoring set* | *0.131* | *0.345* | *25.8* | *18.1* | *18.1* |  |  |
| [v0.8](results/v0.8/validation.md) | Censored shifted gamma (Scheuerer & Hamill 2015) in place of the hurdle: one distribution for both the chance of rain and the amount, censored at 0.1 mm | 0.0935 | 0.214 | 25.8 | 22.2 (15-35) | 58 | Slightly worse Brier, CRPS and heavy-rain CRPS than v0.5, but well calibrated, with heavy-rain counts close to observed and far fewer unrealistically large amounts (max draw ~58 mm vs ~290 mm). No hurdle threshold to tune and no hurdle/amount mismatch. Robust to the censor (0.05-0.25 mm change CRPS by < 0.002 mm); censoring at 0 mm didn't fit | [validation](results/v0.8/validation.md) · [prior](results/v0.8/prior.md) |
| [v0.7](results/v0.7/validation.md) | Modifies v0.6 to widen the priors on the rain amount intercept and coefficients | 0.0949 | 0.207 | 25.8 | 17.1 (10.7-32.7) | 98.8 | Scores the same as v0.6. The v0.6 prior on the HRRR forecast coefficient sat ~3 sd from its posterior. Separately, gamma and Weibull amounts were tested with and without truncation and scored no better than the lognormal, and truncated gamma failed to fit. Results for these experiments were not retained | [validation](results/v0.7/validation.md) · [prior](results/v0.7/prior.md) |
| [v0.6](results/v0.6/validation.md) | Modifies v0.5 to raise the rain threshold from 0.1 mm to 0.5 mm (the lognormal is not truncated at the threshold) | 0.095 | 0.207 | 25.8 | 17.5 (11.1-34.1) | 100 | Similar CRPS and heavy-rain CRPS to v0.5, with a narrower spread (sigma 0.79 vs 1.10) and far fewer unrealistically large amounts. Brier is slightly worse because hours with 0.1-0.5 mm are now forecast as no rain. Separately, truncating the lognormal at 0.5 mm widened the spread and scored worse. Results for this experiment were not retained | [validation](results/v0.6/validation.md) · [prior](results/v0.6/prior.md) |
| [v0.5](results/v0.5/validation.md) | Modifies v0.1 to do a lognormal fit to the full rain amount instead of the amount above the rain threshold (simplified version of v0.4 without the varying spread) | 0.092 | 0.206 | 25.8 | 29 (15.2-72.3) | 287 | Best scores so far, matching v0.4 with a simpler model. Still has some heavy-rain overprediction, but beats out HRRR | [validation](results/v0.5/validation.md) · [prior](results/v0.5/prior.md) |
| [v0.4](results/v0.4/validation.md) | Modifies v0.3 to do a lognormal fit to the full rain amount instead of the amount above the rain threshold | 0.092 | 0.206 | 25.8 | 33.1 (16.7-106) | 566 | Scores better than v0.3 and improves upon the extent of overprediction at the extremes. The parameter for spread varying with the HRRR forecast is centered near 0 which suggests it can be removed. The varying spread in v0.3 was mostly making up for the threshold subtraction | [validation](results/v0.4/validation.md) · [prior](results/v0.4/prior.md) |
| [v0.3](results/v0.3/validation.md) | Hurdle model with spread allowed to vary with the HRRR precipitation forecast | 0.0916 | 0.209 | 25.8 | 92.2 (34.2-429) | 7.96e+03 | No better than the v0.1 model and still has a tendency to overpredict the frequency and magnitude of heavy-rain events | [validation](results/v0.3/validation.md) · [prior](results/v0.3/prior.md) |
| [v0.2](results/v0.2/validation.md) | Hurdle model without precipitable water as a predictor | 0.0962 | 0.215 | 25.8 | 67.4 (28.7-239) | 1.67e+03 | Same issues as v0.1 and scores worse. Keep precipitable_water_atmosphere as a feature. | [validation](results/v0.2/validation.md) · [prior](results/v0.2/prior.md) |
| [v0.1](results/v0.1/validation.md) | Hurdle model: will it rain and if so, how much? | 0.0919 | 0.207 | 25.8 | 73.1 (30.3-269) | 1.77e+03 | Reasonably well calibrated for a single cell and lead time, but over-predicts heavy-rain frequency and magnitude | [validation](results/v0.1/validation.md) · [prior](results/v0.1/prior.md) |
| [v0.0](results/v0.0/validation.md) | Lognormal model of precipitation quantity | 0.0923 | 0.234 | 25.8 | 27.2 (9.92-107) | 866 | Precipitation forecasts are poorly calibrated (see exceedance calibration plots) | [validation](results/v0.0/validation.md) · [prior](results/v0.0/prior.md) |
<!-- results:end -->

# Design

Each run of `model_harness.py` follows the same Bayesian workflow, so every model version is evaluated the same way. Settings shared by all versions (study area, focal cell, lead time, training and validation windows, seed) live in `model_config.py`.

1. **Data.** `ingestion/` pulls HRRR forecasts and MRMS observations (via dynamical.org) for the watershed plus a buffer, caches them locally, and regrids MRMS onto HRRR's 3km grid.
2. **Model.** Each version is a folder in `models/` (e.g. `models/v0.5/`) with one Stan file and one Python subclass of `PrecipitationForecastModel` that supplies its priors, its Stan inputs, and the forecasts it uses. The base class in `models/base_model.py` handles selecting the focal cell and lead time, transforming predictors, flattening the data for Stan, and turning posterior draws back into a forecast ensemble.
3. **Prior predictive check.** `--use-prior-predictive` samples from the priors alone and scores the simulated data against the training window.
4. **Fit and validate.** By default the model is fit on the training window (summers 2021-2023) and its posterior predictive draws are scored on the validation window (summer 2024). Summers 2025-2026 are held out as a test set (`--test`).
5. **Scoring.** The model's draws, raw HRRR, and a climatology ensemble are scored on the same forecasts with the Brier score, CRPS, and a heavy-rain threshold-weighted CRPS, along with calibration, reliability, heavy-rain count, and posterior plots.
6. **Report.** Each run writes its report, scores, and figures to `results/<version>/`, and `results.py` rebuilds the [results index](results/README.md) and the Model Versions table above. Each version's description and takeaway are written by hand in `results/notes.yaml`.

`utils/install_cmdstan.py` installs CmdStan (see Installation).

# Running the code

## Installation

This project's python environment and dependencies are managed through `uv`. Activate the project's virtual environment and install all necessary dependencies by running the following script. Note that this has only been tested on macOS.

`./start_env.sh && source .venv/bin/activate && python utils/install_cmdstan.py`

Download [VT_USGS_Streamgage_Layers.zip](https://www.sciencebase.gov/catalog/item/6a216abcb66b0118007399aa) (see the **Attached Files** dropdown) and unzip it so the shapefiles sit in `data/VT_USGS_Streamgage_Layers/`, i.e. `data/VT_USGS_Streamgage_Layers/VT_USGS_Streamgage_Watersheds.shp` exists.

## Running a model

Model versions are directories in `models/` (e.g. `v0.0`). Run a model with:

```bash
python model_harness.py -m <model_version>  # where <model_version> is of the form v0.0
```

If this is the very first time you are running a model, you may need to download the source weather data first (this is in addition to the watershed shapefiles in the **Installation** step). Add the `--download` flag to do this. Data that already exists is skipped, so there is minimal cost to including it.

```bash
python model_harness.py -m <model_version> --download
```

By default a run scores the validation window (`validation.md`). To run the prior predictive check instead (`prior.md`), use:

```bash
python model_harness.py -m <model_version> --use-prior-predictive
```

For a quick test of a v1 model, fit only the 1 h and 12 h lead times and score them on the full validation window (`quick.md`, kept out of git and the leaderboard). Since v1 models fit each lead separately, this gives the same results for those leads as a full run in about a third of the time.

```bash
python model_harness.py -m <model_version> --quick
```

Descriptions and takeaways for each version live in [results/notes.yaml](results/notes.yaml). After editing it, rebuild the index without refitting:

```bash
python model_harness.py --index-only
```

# Data sources

Data for HRRR forecasts and MRMS observations are from NOAA NWS NCEP, processed by [dynamical.org](https://dynamical.org) (CC-BY-4.0). Watershed boundaries are from USGS ([ScienceBase](https://www.sciencebase.gov/catalog/item/6a216abcb66b0118007399aa)).
