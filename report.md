# Report - Josh Fishbein - HW6

Code: [github.com/jfishb01/bayesian-hrrr-precip-calibration](https://github.com/jfishb01/bayesian-hrrr-precip-calibration)

## Data and question

### Research Question

Can Bayesian methods extend an existing single member precipitation forecast product (HRRR) into an ensemble forecast to improve flash flood prediction for mountainous VT watersheds?

While the full project seeks to answer this question over a broad spatial domain at many forecast lead times, the analysis work presented here is scoped down to just examine precipitation forecasts for a single grid cell at one forecast lead time. Extending this to many cells and lead times, and coupling the ensemble with a streamflow model to predict flooding directly, will continue beyond the scope of this course.

### Background and Motivation

Flash flooding in mountainous VT watersheds is becoming increasingly prevalent and extreme. Convective summer storms are highly localized, so small differences in a storm's location, intensity, and timing can determine whether a flood occurs. Existing precipitation forecast products all come with their own set of limitations for predicting these conditions. This project uses Bayesian methods to extend the single-member HRRR forecast into an ensemble, so emergency managers can know the range of possible outcomes and prepare a flood response sooner.

This approach follows earlier precedent for developing probabilistic precipitation forecasts, including time-lagged HRRR ensembles [[1]](#ref-1), multi-model blending [[2]](#ref-2), statistical post-processing [[3]](#ref-3)[[4]](#ref-4), and radar nowcasting [[5]](#ref-5).

Among operational products, HRRR offers the best combination of resolution (3km), hourly updates, and archive length for small watersheds, but it is a single deterministic forecast. This is why it was chosen as the base product for this project (see Table A1 in the Appendix).

### Data

The observational unit is an hourly MRMS precipitation total (mm), regridded from 1km to match HRRR's 3km grid cells and indexed by (x, y, datetime), where datetime marks the end of the hour.

**Observed dataset:** Observations are MRMS surface precipitation estimates (radar-based, with rain-gauge corrections where available) (measured in mm) at hourly intervals and 1km grid cells for a ~60k km² (240km x 240km) region near Stowe, VT centered around the Ranch Brook watershed. Radar readings are indexed by timestamp (`valid_time`) and (x, y) location. The observations are averaged onto the 3km grid cells to align to the same resolutions as HRRR datasets. To run this more limited experiment, the observed spatial domain was trimmed to just a single HRRR cell covering ~54% of the watershed (44.513°N, 72.796°W). Training observations were limited to the summer months of 2024 (June, July, August), with July 2023 used as a validation set.

**Forecast variable dataset:** Forecast variables are HRRR `total_precipitation_surface` (mm) and `precipitable_water_atmosphere` (mm) which are at hourly resolution over 3km grid cells. The same time and spatial domains are used as for the observed dataset. Forecast variables are indexed by their initialization time (`init_time`), the hours ahead they forecast for (`lead_time`), and their (x, y) location. The forecast variables are aligned to observations such that each forecast (`init_time` + `lead_time`, x, y) maps to an observed (`valid_time`, x, y). Because multiple forecasts cover the same observed `valid_time`, this is a many-to-one mapping. For this more limited experiment, the forecast dataset was subset to a single lead time of 12 hours.

**Watershed geometries:** The study area was selected using watershed geometries obtained from USGS. These are not features of the model but were used to select the modeling spatial domain.

Ranch Brook was chosen because it is a small watershed in a VT mountain setting that is prone to flash flooding. Summer months were used to capture weather periods with similar dynamics and characteristics.

Data for HRRR forecasts and MRMS observations are from NOAA NWS NCEP, processed by [dynamical.org](https://dynamical.org) (CC-BY-4.0). Watershed boundaries are from USGS ([ScienceBase](https://www.sciencebase.gov/catalog/item/6a216abcb66b0118007399aa)).

## Methods

### Model Description

The model uses the HRRR quantitative precipitation forecast (QPF; `total_precipitation_surface`, mm) and precipitable water (`precipitable_water_atmosphere`, mm) at a 12-hour lead time for a single cell in the Ranch Brook watershed to predict the observed precipitation amount. This produces a corrected HRRR forecast that also captures its uncertainty. The HRRR QPF has a log1p transformation applied to it, and precipitable water is standardized to its z-score by subtracting its mean and dividing by its standard deviation.

The selected model is a mixture hurdle model that answers two questions:

1. Did it rain?
2. If yes, how much?

The first question is answered with a logistic regression on the two forecast variables.

The second question applies only to hours with rain, and is a linear regression on the log of the amount, using a lognormal likelihood.

This model was selected for the following reasons:

- Most hours have 0mm of precipitation, and HRRR's location and timing errors cause some large misses. A hurdle model predicts whether it rains separately from how much, which gives a much better calibrated fit. A lognormal-only model was tested on this data and was poorly calibrated for both light and heavy precipitation.
- Precipitation amounts are positive and right-skewed, with most rainy hours light and a few very extreme. A lognormal distribution captures this shape.

In the equations below, an hour counts as rain ($Y_{\text{hurdle}}=1$) when the observed amount is at least 0.1mm, and $Y_{\text{amount}}$ is the observed amount in those hours. $X$ holds the two predictors, the log1p HRRR QPF and the standardized precipitable water, so each $\beta$ has one coefficient per predictor ($\beta_{\text{qpf}}$, $\beta_{\text{pwat}}$). The $\alpha$ terms are intercepts, and $\sigma$ is the standard deviation of the log precipitation amount. Hours predicted to have no rain are forecast as exactly 0mm.

#### Model for "did it rain?"

*Likelihood:*

$Y_{\text{hurdle}} | \alpha_{\text{hurdle}}, \beta_{\text{hurdle}} \sim \text{Bernoulli}(\text{logit}^{-1}(\eta))$

$\eta = \alpha_{\text{hurdle}} + \beta_{\text{hurdle}} X$

*Priors:*

$\alpha_{\text{hurdle}} \sim \text{Normal}(\mu=-3, \sigma=1)$

$\beta_{\text{hurdle,qpf}} \sim \text{Normal}(\mu=3, \sigma=3)$

$\beta_{\text{hurdle,pwat}} \sim \text{Normal}(\mu=1, \sigma=1)$

#### Model for "how much?"

*Likelihood:*

$Y_{\text{amount}} | Y_{\text{hurdle}}=1, \alpha_{\text{amount}}, \beta_{\text{amount}}, \sigma \sim \text{Lognormal}(\mu,\sigma)$

$\mu = \alpha_{\text{amount}} + \beta_{\text{amount}} X|Y_{\text{hurdle}}=1$

*Priors:*

$\alpha_{\text{amount}} \sim \text{Normal}(\mu=-1, \sigma=1)$

$\beta_{\text{amount,qpf}} \sim \text{Normal}(\mu=1, \sigma=0.25)$

$\beta_{\text{amount,pwat}} \sim \text{Normal}(\mu=0.25, \sigma=0.1)$

$\sigma \sim \text{Exponential}(\lambda=1.5)$ (rate)

The priors were chosen to be weakly informative and prior predictive checks were run to ensure most simulated rainfall stayed in a plausible range. The standard deviations of the Normal priors were chosen to give most parameters reasonably wide spreads so that the data could primarily inform the posterior. For $\alpha_{\text{hurdle}}$, the intercept at log-odds scale, a prior of -3 was selected to put the chance of rain at ~5% when HRRR QPF and standardized precipitable water are both 0. Both forecast variable coefficients ($\beta_{\text{hurdle,qpf}}$ and $\beta_{\text{hurdle,pwat}}$) are centered on positive values, so rain is expected to become more likely as the HRRR QPF and precipitable water increase. For the amount model, $\alpha_{\text{amount}}$, the intercept prior of -1 on the log scale corresponds to a median of ~0.4mm when HRRR QPF and standardized precipitable water are both 0. The $\beta$ coefficients have log1p HRRR QPF scaling 1:1 with the log of the forecasted precipitation amount and standardized precipitable water scaling at a lower rate. For $\sigma$, a round rate of 1.5 was chosen because it kept most prior predictive precipitation amounts within a realistic range while still allowing the spread to be much wider if the data called for it.

### Estimation and computational verification

The model was fit to a single Ranch Brook cell which covers ~54% of the watershed (44.513°N, 72.796°W) using observations from 2024-06-01 to 2024-08-31 and forecasts at a 12-hour lead time, with rows containing missing values dropped. The data were flattened to one row per (`init_time`, `lead_time`, y, x) before being passed to Stan. It was fit using Stan's default sampler settings (4 chains, 1000 warmup and 1000 sampling iterations per chain, for 4000 posterior draws) with a random seed of `6300`. Stan reported no divergences, ESS bulk and tail values were ~2000 or greater, and all $\hat{R}$ values were below 1.01. The only issues were warnings about invalid `lognormal_lpdf` scale values early in warmup, which are common while the sampler is still exploring and do not affect the results. The data download, every model version, and all figures and scores in this report can be reproduced from the accompanying code.

<p align="center">Table 1: Stan posterior summary</p>

| Quantity | Mean | SD | 5% | 50% | 95% | ESS bulk | ESS tail | $\hat{R}$ |
|---|---|---|---|---|---|---|---|---|
| lp__ | -1089 | 1.955 | -1093 | -1089 | -1087 | 1986 | 2783 | 1.001 |
| $\alpha_{\text{hurdle}}$ | -2.409 | 0.0821 | -2.547 | -2.408 | -2.275 | 5030 | 3135 | 1.001 |
| $\beta_{\text{hurdle,qpf}}$ | 1.612 | 0.1794 | 1.319 | 1.608 | 1.911 | 4942 | 3040 | 1.000 |
| $\beta_{\text{hurdle,pwat}}$ | 0.6991 | 0.07672 | 0.5718 | 0.6984 | 0.8236 | 4339 | 2888 | 1.000 |
| $\alpha_{\text{amount}}$ | -0.4216 | 0.08154 | -0.5581 | -0.4223 | -0.2866 | 3963 | 3048 | 1.001 |
| $\beta_{\text{amount,qpf}}$ | 0.5593 | 0.08692 | 0.4154 | 0.5590 | 0.7038 | 3521 | 3055 | 1.000 |
| $\beta_{\text{amount,pwat}}$ | 0.2298 | 0.05309 | 0.1409 | 0.2305 | 0.3175 | 4411 | 3293 | 1.002 |
| $\sigma$ | 1.047 | 0.04571 | 0.9759 | 1.047 | 1.125 | 5350 | 3030 | 1.000 |

### Posterior-predictive checks

After fitting on the three summer months of 2024, the model was scored against a held-out validation month, July 2023, using metrics and plots that evaluate both parts of the model: whether it rains, and how much.

<p align="center">Table 2: Validation scores</p>

| Score | Climatology | Raw HRRR | Model |
|---|---|---|---|
| Brier | 0.141 | 0.121 | 0.0956 |
| CRPS (mm) | 0.327 | 0.546 | 0.266 |
| Heavy-rain CRPS, > 7.6mm (mm) | 0.0299 | 0.148 | 0.038 |

For all scores, lower is better. Climatology uses every observed hour in the training period as an ensemble member. Scores are generated against 686 hours: 115 wet hours (≥ 0.1mm) and 5 heavy-rain hours (> 7.6mm).

The Brier score is the mean squared difference between the forecast probability of rain (the fraction of ensemble members ≥ 0.1mm) and whether rain was observed (1 or 0), so it measures skill at predicting rain vs no rain. Our model (score=0.0956) outperformed HRRR (score=0.121) and climatology (score=0.141). The lower panel of Figure 1 shows that the model's probability of rain tends to rise when rain (≥ 0.1mm) was actually observed.

![Focal cell predictions](results/v0.5/images/focal_cell_predictions_validation.png)

<p align="center">Figure 1: Hourly precipitation at the focal cell (log scale) for the model's predictive distribution, HRRR and MRMS observations, with the model's probability of rain below</p>

The CRPS score is a generalization of absolute error to a full forecast distribution, in mm. For a single-value forecast like HRRR, it reduces to the absolute error. Our model (score=0.266mm) outperformed HRRR (score=0.546mm) and climatology (score=0.327mm). This improvement is partly visible in the focal cell plot (Figure 1), but it is clearest in the exceedance calibration plot (Figure 2). The model's curve closely follows the diagonal (what a perfectly calibrated model would achieve), while HRRR (a single value with no spread) sits somewhat off the diagonal at both ends. In 12.2% of hours it rained more than HRRR forecast, and in 14.9% it rained less. The model's PIT histogram (Figure 2, lower panel) is close to flat, apart from a low final bin, which indicates that observations are rarely falling in the top 5% of the model's forecast distribution, and is consistent with the heavy-rain overprediction below (see Figure 3).

![Exceedance calibration](results/v0.5/images/exceedance_calibration_validation.png)

<p align="center">Figure 2: Exceedance calibration of the amount forecast for the model and raw HRRR, with the model's PIT histogram below</p>

The heavy-rain CRPS score is a threshold-weighted CRPS, computed after raising forecasts and observations below 7.6mm up to 7.6mm so only errors above the heavy-rain threshold count. The heavy-rain threshold of 7.6mm was selected because it aligns with the American Meteorological Society's definition for heavy rain. Our model (score=0.038mm) substantially outperformed HRRR (score=0.148mm). However, it did not outperform climatology (score=0.0299mm). The heavy rain counts plot (Figure 3) depicts this clearly. In the figure, the model can be seen to overpredict how often heavy rain occurs compared with the observations and climatology, but by much less than HRRR does.

![Heavy rain counts](results/v0.5/images/heavy_rain_counts_validation.png)

<p align="center">Figure 3: Hours above each precipitation amount, observed vs expected by the model, raw HRRR and climatology</p>

Despite its improvements to the calibration of HRRR, the model comes with significant limitations.
1. The model gives some chance of substantial rain in every hour. In every hour of the validation period, at least one of the 4000 posterior draws forecasts about 3.6mm or more, even when the model thinks rain is very unlikely.
2. The model is highly uncertain. Because amounts follow a lognormal distribution, the range of forecast values is quite extreme. While the average central 68% interval of the forecast only spans 0.57mm, the average 95% interval spans 3.0mm and on average the entire forecast range spans 28.4mm which is far too broad.
3. The model forecasts some extreme values that are not realistically possible. The max precipitation forecast is 329mm as compared to ~26mm which is the largest observed hourly precipitation amount for the cell over the entire training and validation window.
4. The model overpredicts how often heavy rain occurs relative to the observations and climatology (Figure 3), though by much less than HRRR.

## Results

![Parameter posteriors](results/v0.5/images/parameter_posteriors_validation.png)

<p align="center">Figure 4: Posterior distributions of the model parameters</p>

Figure 4 shows the posterior distributions of the parameters, which fall into two groups. The "hurdle" parameters model whether it rains, and the "amount" parameters model how much.

For the hurdle, the intercept $\alpha_{\text{hurdle}}$ is $-2.41\pm0.082$ log-odds (95% credible interval [-2.58, -2.25]), which corresponds to a ~8.3% chance of rain when HRRR QPF=0mm and precipitable water is at its mean (standardized precipitable water is 0). The coefficient on the log1p HRRR QPF is $1.61\pm0.18$ ([1.26, 1.97]) and the coefficient on standardized precipitable water is $0.699\pm0.077$ ([0.545, 0.849]). All three intervals are narrow, and both coefficients are clearly positive which means that the model is confident that rain becomes more likely as either predictor increases.

For the amount, the intercept $\alpha_{\text{amount}}$ is $-0.422\pm0.082$ on the log scale ([-0.584, -0.262]), which corresponds to a median of 0.66mm in hours with rain when HRRR QPF=0mm and precipitable water is at its mean (standardized precipitable water is 0). The coefficient on the log1p HRRR QPF is $0.559\pm0.087$ ([0.392, 0.728]) and the coefficient on standardized precipitable water is $0.23\pm0.053$ ([0.126, 0.335]). Both can be seen to have a clear positive association with observed precipitation amounts. The log-scale standard deviation $\sigma$ is $1.05\pm0.046$ ([0.964, 1.14]). This means the model is highly certain of each parameter, but the forecast precipitation amount itself is highly uncertain because $\sigma$ is large on the log scale.

## Discussion

### Model performance

The model partly answers the research question, though more work remains. For one cell at a 12-hour lead time, a relatively simple Bayesian model with few parameters turned HRRR's single forecast into a better-calibrated ensemble of hourly precipitation. Flash flood prediction itself was not tested. This study still needs to expand the model across lead times and spatial domains as well as to integrate the ensemble with a streamflow simulation model in order to achieve the full research objective.

The model improves on HRRR in three ways:
1. It is better at predicting whether it will rain (Brier score 0.0956 vs 0.121).
2. Its precipitation forecasts are much more accurate and better calibrated (CRPS 0.266mm vs 0.546mm).
3. It is much more accurate for heavy rain (heavy-rain CRPS 0.038mm vs 0.148mm).

While this use case is limited (one cell, one lead time, one validation month), it is a promising step toward calibrating HRRR and building an ensemble which could eventually produce storm scenarios that emergency managers could use to anticipate flood risk. The main limitations are the model's broad uncertainty, which gives every hour some chance of substantial rain and produces some large or even unrealistic precipitation amounts, and the assumption that the hours are independent, which means individual draws are not yet coherent storm scenarios. Both of these would need to be resolved for any real-world use. I expect that including neighboring cells and timesteps could significantly reduce this uncertainty by resolving issues related to storm timing and placement errors. The evidence is also limited by the data, since the model was trained on a single summer and validated on a single month, July 2023, which included one of the most significant storm periods on record for the region. Fitting and validating the model over a much longer period would be needed before its estimates can be considered reliable. Lastly, the model assumes that MRMS observations are ground truth. However, they are known to have their own uncertainties, particularly in mountainous watersheds like the one modeled. This means that it is possible that even a model perfectly fit to MRMS would not produce an accurate hydrologic flood response.

### Parameter estimates

The $\beta$ coefficients are all positive, so a higher HRRR QPF or precipitable water raises the chance of rain and the precipitation amount (see Results and Table 1 for the estimates). All parameter estimates are highly certain given the narrow standard deviations, and log1p HRRR QPF has a larger coefficient than the standardized precipitable water, though the two are on different scales. When HRRR forecasts no rain, there is about an 8.3% chance of rain. That rises to about 22% when HRRR forecasts 1mm and about 62% when it forecasts 5mm, and more precipitable water roughly doubles the odds. In draws where the model predicts rain, the median forecast amount is about 0.66mm if HRRR QPF=0mm and about 1.8mm if HRRR QPF=5mm, so the model scales back HRRR's larger forecasts. More precipitable water raises that median by $e^{0.23} \approx 1.26$, a 26% increase. Because $\sigma \approx 1.05$ on the log scale ($e^{1.05} \approx 2.9$), about two-thirds of rainy draws fall between one third and three times the median. For example, with a median of 1.8mm, most rainy draws fall between about 0.6mm and 5.4mm, which is why the forecast range is so wide (Figure 1). The large $\sigma$ value indicates that even with the highly certain parameter estimates, the model itself is still highly uncertain in its predictions.

## Self-assessment

This assignment took me ~25 hours to complete.

I'm again least sure about my priors, particularly for parameters on a log scale that follow non-normal distributions. With a lognormal likelihood, the prior predictive checks were very sensitive to small changes, and getting "reasonable" prior predictions felt like fitting the priors to the data. I opted for slightly broader priors, even though some prior predicted amounts were ~2x what is realistic, because it was the only way I could avoid tuning the priors to the data. The data outweighed the priors in the end so it didn't change the model much, but I'd appreciate feedback on how to choose priors when the log scale makes predictions highly sensitive to small changes, as was the case with the $\sigma$ prior in the Model description.

Based on your feedback on earlier portfolios, I put more time into choosing priors and running prior predictive checks, and built a few small applets with Claude to see how different prior choices played out.

To finish the current v0 phase, I would test sensitivity to the 0.1mm hurdle threshold. I expect the heavy-rain overprediction, which is possibly driven by HRRR's timing and placement errors, to improve in later phases as autoregressive components across lead hours (v1) and neighboring cells (v2) are added. The planned phases are:
- **v1**: a single cell at all lead times, using a hierarchical model pooled by lead time with an autoregressive component across lead hours.
- **v2**: all cells at a single lead time, using a CAR model across (x, y).
- **v3**: all cells at all lead times, combining v1 and v2.
- **v4**: coupling the ensemble with a streamflow simulation model to forecast flood response.

## Declaration of AI use

I used Claude much more heavily on this project than on earlier assignments because of its scale and complexity, but I directed the work throughout. Under my direction, Claude helped with planning and did much of the coding, including the data pipeline and the framework for comparing model versions; it also helped review this report and compute some summary statistics. I rewrote much of its Stan code, chose the priors and validation metrics with its help, and reviewed the outputs at each step. Using the plots and validation results, I found several issues in Claude's work, which led to bug fixes and a simpler model that performed better. I checked each change to the report against the code, results, and sources.

## References

<a id="ref-1"></a>[1] NOAA HRRR Time-Lagged Ensemble (HRRR-TLE), experimental. https://rapidrefresh.noaa.gov/hrrr/hrrrtle/Welcome.cgi

<a id="ref-2"></a>[2] NOAA National Blend of Models (NBM). https://blend.mdl.nws.noaa.gov/nbm-documentation

<a id="ref-3"></a>[3] Sloughter, J. M., Raftery, A. E., Gneiting, T., & Fraley, C. (2007). Probabilistic quantitative precipitation forecasting using Bayesian model averaging. *Monthly Weather Review*, 135, 3209–3220.

<a id="ref-4"></a>[4] Scheuerer, M., & Hamill, T. M. (2015). Statistical postprocessing of ensemble precipitation forecasts by fitting censored, shifted gamma distributions. *Monthly Weather Review*, 143(11), 4578–4596.

<a id="ref-5"></a>[5] Pulkkinen, S., et al. (2019). Pysteps: an open-source Python library for probabilistic precipitation nowcasting (v1.0). *Geoscientific Model Development*, 12, 4185–4219.

## Appendix

<p align="center">Table A1: Existing Forecast Product Overview</p>

| Product | Type | Grid (km) | Runs/day | Members | Horizon (h) | Limitation |
|---|---|---|---|---|---|---|
| HRRR v4 | Deterministic CAM | 3 | 24 | 1 | 18 (48)* | Single solution |
| RRFS v1 | Deterministic CAM | 3 | 24 | 1 | 18 (84)* | Single solution; new, limited archive |
| REFS v1 | CAM ensemble | 3 | 4 | 14 | 60 | Limited runs/day; new, limited archive |
| WoFS | Rapid-update CAM ensemble | 3 | On demand | 18 | 6 | Movable domain; no archive |
| HRRRCast | AI CAM ensemble | 3 | 24 | 18 | 18 (48)* | Experimental; no archive |
| HRDPS (ECCC) | Deterministic CAM | 2.5 | 4 | 1 | 48 | Single solution; limited runs/day |
| NBM v5.0 | Calibrated blend | 2.5 | 24 | — | 264 | Probabilities only; no storm scenarios |
| WPC ERO | Flash flood outlook | — | — | — | 120 | Categorical; no precipitation estimates |
| GEFS v12 | Global ensemble | 25 | 4 | 31 | 840 | Too coarse for small basins |
| ECMWF IFS ENS | Global ensemble | 9 | 4 | 51 | 360 | Coarse; limited runs/day |

\*Longer horizon only for 00/06/12/18Z runs. CAM = convection-allowing model.
