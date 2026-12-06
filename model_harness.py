import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr
from typing import Tuple
import matplotlib.pyplot as plt
from scores.probability import brier_score, crps_for_ensemble


import model_config
from pandera.typing.xarray import Dataset

from models.base_model import PrecipitationForecastModel
from datatypes import ForecastVariables, Observations, Predictions

MEMBER_DIM = "member"
IMAGES_DIR = "images"  # report figures go in <model dir>/images/


def _align_to_forecasts(obs: xr.DataArray, valid_time: xr.DataArray) -> xr.DataArray:
    """Look up the observation for every forecast's valid_time -> dims (init_time, lead_time, y, x).
    Valid times outside the observation record come back as NaN instead of raising."""
    obs = obs.reindex(time=np.unique(valid_time.values))
    return obs.sel(time=valid_time).drop_vars("time")


def _pair_with_observations(
    fcst: xr.DataArray, y: Dataset[Observations]
) -> Tuple[xr.DataArray, xr.DataArray, xr.DataArray]:
    """Match an ensemble forecast with dims (MEMBER_DIM, init_time, lead_time, y, x) to its
    observations. Drops lead 0 (no accumulation) and masks pairs where either side is missing.
    Returns (fcst, obs, valid), with fcst and obs NaN wherever valid is False."""
    fcst = fcst.sel(lead_time=fcst.lead_time >= np.timedelta64(1, "h"))
    obs = _align_to_forecasts(y.precipitation_surface, fcst.valid_time)
    valid = fcst.notnull().all(MEMBER_DIM) & obs.notnull()
    return fcst.where(valid), obs.where(valid), valid


def _score_ensemble(
    fcst: xr.DataArray, y: Dataset[Observations], rain_threshold_mm: float
) -> pd.DataFrame:
    """Brier score and CRPS of an ensemble forecast with dims (MEMBER_DIM, init_time, lead_time, y, x).

    - brier: Brier score of rain/no rain; the forecast probability is the fraction of members at
      or above rain_threshold_mm. Scores the rain/no-rain question on its own.
    - crps_mm: CRPS (ecdf estimator), treating the members as the forecast distribution itself.
    - crps_wet_mm / crps_dry_mm: the same CRPS over only the observed wet (>= rain_threshold_mm)
      or dry hours. Big wet hours dominate the overall CRPS; the split shows whether a change
      helped the rainy hours or just the many dry ones. n_wet counts the wet hours.

    Scores are computed at three scales, one row each:
    - "focal": model_config's focal cell at its focal lead time (the deep-dive case study)
    - "domain_by_lead": every cell in the forecast, one row per lead time
    - "domain": every cell and every lead time pooled
    """
    # Score only (forecast, observation) pairs where both exist, so every scale is scored on the same pairs.
    fcst, obs, valid = _pair_with_observations(fcst, y)
    fcst_prob_rain = (fcst >= rain_threshold_mm).mean(MEMBER_DIM).where(valid)
    wet = valid & (obs >= rain_threshold_mm)
    dry = valid & (obs < rain_threshold_mm)
    obs_rain = wet.astype(float).where(valid)

    def _scores(preserve_dims, subset=lambda da: da):
        def crps(mask):
            return crps_for_ensemble(
                subset(fcst.where(mask)),
                subset(obs.where(mask)),
                ensemble_member_dim=MEMBER_DIM,
                method="ecdf",
                preserve_dims=preserve_dims,
            )

        def count(mask):
            m = subset(mask)
            return m.sum(dim=[d for d in m.dims if d not in (preserve_dims or [])])

        return dict(
            brier=brier_score(
                subset(fcst_prob_rain), subset(obs_rain), preserve_dims=preserve_dims
            ),
            crps_mm=crps(valid),
            crps_wet_mm=crps(wet),
            crps_dry_mm=crps(dry),
            n=count(valid),
            n_wet=count(wet),
        )

    def _row(scores, lead_time_h, **sel):
        row = {k: v.sel(**sel) if sel else v for k, v in scores.items()}
        return dict(
            lead_time_h=lead_time_h,
            **{k: int(v) if k.startswith("n") else float(v) for k, v in row.items()},
        )

    focal_subset = lambda da: PrecipitationForecastModel.filter_focal_lead_time(
        PrecipitationForecastModel.filter_focal_cell(da, keep_dims=False),
        keep_dims=False,
    )

    rows = [
        dict(
            scale="focal",
            **_row(_scores(None, focal_subset), model_config.FOCAL_LEAD_TIME),
        )
    ]
    by_lead = _scores(["lead_time"])
    for lt in by_lead["n"].lead_time.values:
        rows.append(
            dict(
                scale="domain_by_lead",
                **_row(by_lead, int(lt / np.timedelta64(1, "h")), lead_time=lt),
            )
        )
    rows.append(dict(scale="domain", **_row(_scores(None), pd.NA)))
    return pd.DataFrame(rows).astype({"lead_time_h": "Int64"})


def score_baseline(
    X: Dataset[ForecastVariables],
    y: Dataset[Observations],
    rain_threshold_mm: float = model_config.RAIN_THRESHOLD_MM,
) -> pd.DataFrame:
    """Score raw HRRR precipitation against MRMS as the baseline every model has to beat.

    HRRR is a single deterministic forecast, so it is scored as a one-member ensemble: the Brier
    score is the fraction of hours HRRR got rain/no rain wrong and the CRPS is the mean absolute
    error in mm. See _score_ensemble for the scales.

    To compare against score_model, pass X subset to the same cells and runs as the predictions,
    e.g. X.sel(x=pred.x, y=pred.y, init_time=pred.init_time).
    """
    fcst = X.total_precipitation_surface.expand_dims({MEMBER_DIM: 1})
    return _score_ensemble(fcst, y, rain_threshold_mm)


def score_model(
    pred: Dataset[Predictions],
    y: Dataset[Observations],
    rain_threshold_mm: float = model_config.RAIN_THRESHOLD_MM,
) -> pd.DataFrame:
    """Score a model's predictive draws against MRMS, on the same scales as score_baseline.

    Each draw is one ensemble member: the Brier score uses the fraction of draws at or above
    rain_threshold_mm as the probability of rain, and the CRPS uses the draws as the forecast
    distribution. See _score_ensemble for the scales.
    """
    return _score_ensemble(
        pred.precipitation_surface.rename(draw=MEMBER_DIM), y, rain_threshold_mm
    )


def plot_focal_cell_predictions(
    pred: Dataset[Predictions], X: Dataset[ForecastVariables], y: Dataset[Observations]
):
    """Plot the 95% predictive interval and predictive median against observed precipitation, over
    valid time, at model_config's focal cell and focal lead time only.

    pred is a model's predictive draws, with dims (draw, init_time, lead_time, y, x).
    X is the untransformed HRRR forecasts; its precipitation at the same cell, lead time and runs
    is plotted in red as the raw HRRR prediction.
    y is the MRMS observations, with dims (time, y, x).
    Returns the figure, or None (with a message) if pred doesn't include the focal cell and
    lead time. Draws two vertically stacked panels sharing the time axis: a linear y-axis on top, and a
    symmetric log y-axis below (linear below the rain threshold, so dry hours at 0 mm still plot,
    and logarithmic above it).
    """
    try:
        pred_cell = PrecipitationForecastModel.filter_focal_lead_time(
            PrecipitationForecastModel.filter_focal_cell(pred, keep_dims=False),
            keep_dims=False,
        ).precipitation_surface
    except KeyError:
        print(
            "Predictions don't include the focal cell and lead time; skipping focal cell plot."
        )
        return None
    obs_cell = _align_to_forecasts(
        PrecipitationForecastModel.filter_focal_cell(
            y, keep_dims=False
        ).precipitation_surface,
        pred_cell.valid_time,
    )
    hrrr_cell = PrecipitationForecastModel.filter_focal_lead_time(
        PrecipitationForecastModel.filter_focal_cell(X, keep_dims=False),
        keep_dims=False,
    ).total_precipitation_surface.sel(init_time=pred_cell.init_time)
    # One forecast per init_time at a fixed lead time, so valid_time is increasing.
    valid_time = pred_cell.valid_time.values
    lower, median, upper = pred_cell.quantile([0.025, 0.5, 0.975], dim="draw")
    x0, y0 = model_config.FOCAL_CELL_XY

    fig, (ax_linear, ax_log) = plt.subplots(2, 1, figsize=(12, 10), sharex=True)
    for ax in (ax_linear, ax_log):
        ax.fill_between(
            valid_time,
            lower,
            upper,
            color="tab:blue",
            alpha=0.25,
            linewidth=0,
            label="95% predictive interval",
        )
        ax.plot(
            valid_time,
            median,
            color="tab:blue",
            linewidth=1.5,
            label="Predictive median",
        )
        ax.plot(
            valid_time,
            hrrr_cell.values,
            color="tab:red",
            linewidth=1.2,
            label="HRRR forecast",
        )
        ax.plot(
            valid_time,
            obs_cell.values,
            color="black",
            linewidth=1.2,
            marker=".",
            markersize=4,
            label="Observed (MRMS)",
        )
    ax_linear.set_ylabel("Hourly precipitation (mm)")
    ax_log.set_ylabel("Hourly precipitation (mm, symlog)")
    ax_log.set_yscale("symlog", linthresh=model_config.RAIN_THRESHOLD_MM)
    ax_log.set_ylim(bottom=0)
    ax_log.set_xlabel("Valid time (UTC)")
    ax_linear.set_title(
        f"Focal cell ({x0}, {y0}), lead time {model_config.FOCAL_LEAD_TIME} h"
    )
    ax_linear.legend()
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig


def plot_reliability(
    pred: Dataset[Predictions],
    X: Dataset[ForecastVariables],
    y: Dataset[Observations],
    rain_threshold_mm: float = model_config.RAIN_THRESHOLD_MM,
    n_bins: int = 10,
):
    """Reliability diagram for the chance of rain, pooled over every scored cell and lead time.

    The forecast chance of rain is the fraction of draws at or above rain_threshold_mm. Forecasts
    are binned by that chance; each point is a bin's mean forecast chance against the fraction of
    its hours that were wet, with a 95% Wilson interval, so a reliable model sits on the diagonal.
    Raw HRRR (X, matched to pred) is shown in red: its chance is 0 or 1, so it gives two points.
    The lower panel counts forecasts per bin (log scale), showing how sharp the forecasts are.
    """

    def chance_and_outcome(fcst):
        fcst, obs, valid = _pair_with_observations(fcst, y)
        prob = (fcst >= rain_threshold_mm).mean(MEMBER_DIM).values[valid.values]
        return prob, (obs.values[valid.values] >= rain_threshold_mm)

    def bin_stats(prob, wet):
        edges = np.linspace(0, 1, n_bins + 1)
        idx = np.clip(np.digitize(prob, edges[1:-1]), 0, n_bins - 1)
        stats = []
        for b in range(n_bins):
            in_bin = idx == b
            n = in_bin.sum()
            if n == 0:
                continue
            p_hat, z = wet[in_bin].mean(), 1.96
            centre = (p_hat + z**2 / (2 * n)) / (1 + z**2 / n)
            half = (
                z
                * np.sqrt(p_hat * (1 - p_hat) / n + z**2 / (4 * n**2))
                / (1 + z**2 / n)
            )
            stats.append((prob[in_bin].mean(), p_hat, centre - half, centre + half, n))
        return np.array(stats).T, edges

    model_prob, model_wet = chance_and_outcome(
        pred.precipitation_surface.rename(draw=MEMBER_DIM)
    )
    hrrr_prob, hrrr_wet = chance_and_outcome(
        X.total_precipitation_surface.expand_dims({MEMBER_DIM: 1})
    )
    (m_x, m_y, m_lo, m_hi, _), edges = bin_stats(model_prob, model_wet)
    (h_x, h_y, h_lo, h_hi, _), _ = bin_stats(hrrr_prob, hrrr_wet)

    fig, (ax, ax_n) = plt.subplots(
        2, 1, figsize=(6, 7.5), sharex=True, gridspec_kw={"height_ratios": [3, 1]}
    )
    ax.plot(
        [0, 1],
        [0, 1],
        color="grey",
        linestyle="--",
        linewidth=1,
        label="Perfectly reliable",
    )
    ax.errorbar(
        m_x,
        m_y,
        yerr=[m_y - m_lo, m_hi - m_y],
        color="tab:blue",
        marker="o",
        capsize=3,
        label="Model",
    )
    ax.errorbar(
        h_x,
        h_y,
        yerr=[h_y - h_lo, h_hi - h_y],
        color="tab:red",
        marker="s",
        linestyle="none",
        capsize=3,
        label="Raw HRRR",
    )
    ax.axhline(
        model_wet.mean(),
        color="black",
        linewidth=0.8,
        linestyle=":",
        label=f"Observed wet rate ({model_wet.mean():.1%})",
    )
    ax.set_xlim(-0.03, 1.03)  # room for raw HRRR's points at exactly 0 and 1
    ax.set_ylim(0, 1)
    ax.set_ylabel("Observed fraction of wet hours")
    ax.set_title(
        f"Reliability of the chance of rain (>= {rain_threshold_mm} mm), {len(model_prob)} forecasts"
    )
    ax.legend(loc="upper left")
    ax_n.bar(
        edges[:-1],
        np.histogram(model_prob, edges)[0],
        width=np.diff(edges),
        align="edge",
        color="tab:blue",
        alpha=0.6,
        edgecolor="white",
    )
    ax_n.set_yscale("log")
    ax_n.set_xlabel("Forecast chance of rain")
    ax_n.set_ylabel("Forecasts")
    fig.tight_layout()
    return fig


def _randomized_pit(
    fcst: xr.DataArray, y: Dataset[Observations], rng: np.random.Generator
) -> np.ndarray:
    """Randomized probability integral transform of every scored (forecast, observation) pair.

    PIT = F(obs-) + U * (F(obs) - F(obs-)), with F the forecast members' empirical CDF and
    U ~ Uniform(0, 1). The random part spreads ties evenly; it matters for the point mass at 0 mm,
    where a dry hour and dry draws are tied. For a calibrated forecast the PITs are Uniform(0, 1).
    """
    fcst, obs, valid = _pair_with_observations(fcst, y)
    below = (fcst < obs).mean(MEMBER_DIM).values[valid.values]
    at_or_below = (fcst <= obs).mean(MEMBER_DIM).values[valid.values]
    return below + rng.uniform(size=below.size) * (at_or_below - below)


def plot_exceedance_calibration(
    pred: Dataset[Predictions],
    X: Dataset[ForecastVariables],
    y: Dataset[Observations],
    seed: int = model_config.SEED,
):
    """Calibration of the full amount forecast, pooled over every scored cell and lead time.

    For each exceedance probability p, the forecast's (1 - p) quantile is an amount the forecast
    says is exceeded with probability p; the curve is the fraction of hours whose observed amount
    actually exceeded it, so a calibrated forecast sits on the diagonal. Computed from randomized
    PITs (see _randomized_pit) so the point mass at 0 mm is handled fairly: the fraction is
    P(PIT > 1 - p). Raw HRRR (X, matched to pred) is shown in red as a one-member forecast.

    Above the diagonal: amounts are exceeded more often than forecast (too low / too narrow in the
    upper tail); below it, less often. The grey band is the 95% range for a calibrated forecast
    with independent hours; neighbouring hours are correlated, so treat it as too narrow.
    The lower panel is the model's PIT histogram: flat when calibrated, U-shaped when
    overconfident, hump-shaped when underconfident, sloped when biased.
    """
    rng = np.random.default_rng(seed)
    model_pit = _randomized_pit(
        pred.precipitation_surface.rename(draw=MEMBER_DIM), y, rng
    )
    hrrr_pit = _randomized_pit(
        X.total_precipitation_surface.expand_dims({MEMBER_DIM: 1}), y, rng
    )
    p = np.linspace(0, 1, 201)
    exceeded = lambda pit: (pit[None, :] > 1 - p[:, None]).mean(axis=1)
    n = len(model_pit)
    band = 1.96 * np.sqrt(p * (1 - p) / n)

    fig, (ax, ax_h) = plt.subplots(
        2, 1, figsize=(6, 7.5), gridspec_kw={"height_ratios": [3, 1]}
    )
    ax.fill_between(
        p,
        p - band,
        p + band,
        color="grey",
        alpha=0.25,
        linewidth=0,
        label="95% range if calibrated",
    )
    ax.plot(
        [0, 1],
        [0, 1],
        color="grey",
        linestyle="--",
        linewidth=1,
        label="Perfectly calibrated",
    )
    ax.plot(p, exceeded(model_pit), color="tab:blue", linewidth=1.8, label="Model")
    ax.plot(p, exceeded(hrrr_pit), color="tab:red", linewidth=1.5, label="Raw HRRR")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Forecast exceedance probability")
    ax.set_ylabel("Observed fraction of hours exceeding")
    ax.set_title(f"Calibration of the amount forecast, {n} forecasts")
    ax.legend(loc="upper left")
    ax_h.hist(
        model_pit,
        bins=20,
        range=(0, 1),
        density=True,
        color="tab:blue",
        alpha=0.6,
        edgecolor="white",
    )
    ax_h.axhline(1, color="grey", linestyle="--", linewidth=1)
    ax_h.set_xlim(0, 1)
    ax_h.set_xlabel("PIT (model)")
    ax_h.set_ylabel("Density")
    fig.tight_layout()
    return fig


def run_fit_diagnostics(fit):
    """Check the fit diagnostics of a CmdStanPy fit object.

    Raises an AssertionError if any of the following conditions are not met:
    - R-hat < 1.01 for all parameters
    - ESS_bulk > 400 for all parameters
    - ESS_tail > 400 for all parameters
    """
    summary = fit.summary()
    print(summary)
    worst_rhat = summary["R_hat"].max()
    worst_ess_bulk = summary["ESS_bulk"].min()
    worst_ess_tail = summary["ESS_tail"].min()
    divergences = fit.divergences.sum()
    assert (
        worst_rhat < 1.01
    ), f"R-hat issue: {worst_rhat} > 1.01. Model sampling issues detected"
    assert (
        worst_ess_bulk > 400
    ), f"ESS_bulk issue: {worst_ess_bulk} <= 400. Model sampling issues detected"
    assert (
        worst_ess_tail > 400
    ), f"ESS_tail issue: {worst_ess_tail} <= 400. Model sampling issues detected"
    assert (
        divergences == 0
    ), f"{divergences} divergences reported. Model sampling issues detected"
    return summary


def _markdown_table(
    df: pd.DataFrame, index: bool = False, float_format: str = "{:.4g}"
) -> str:
    """Render a DataFrame as a GitHub-flavoured markdown table (no tabulate dependency)."""
    if index:
        df = df.reset_index()

    def fmt(v):
        return float_format.format(v) if isinstance(v, (float, np.floating)) else str(v)

    lines = [
        "| " + " | ".join(str(c) for c in df.columns) + " |",
        "| " + " | ".join("---" for _ in df.columns) + " |",
    ]
    lines += [
        "| " + " | ".join(fmt(v) for v in row) + " |"
        for row in df.itertuples(index=False)
    ]
    return "\n".join(lines)


def save_report(
    model: PrecipitationForecastModel,
    fit_diagnostics: pd.DataFrame,
    score_comparison: pd.DataFrame,
    figures: dict,
    kind: str,
    scored_window: Tuple[object, object],
) -> Path:
    """Write the fit diagnostics, score comparison and focal cell plot to a markdown report in the
    model's directory, so results can be reviewed without refitting.

    The diagnostics table lists only lp__ and the parameters block (not transformed parameters or
    generated quantities, which have a row per data point), preceded by the worst R-hat and ESS
    across every quantity. kind names the report ("prior" or "validation") and scored_window is
    the (start, end) of the data the scores and plots use. figures maps a short name (e.g. "focal_cell") to a matplotlib figure, or
    None to note that it was skipped; each becomes a section with images/<name>_<kind>.png.
    Everything is written to model.model_dir(), overwriting earlier runs of the same kind.
    Returns the report's path.
    """
    model_dir = model.model_dir()
    report_path = model_dir / f"report_{kind}.md"
    params = set(model.stan_model().src_info()["parameters"]) | {"lp__"}
    param_rows = fit_diagnostics[
        fit_diagnostics.index.str.split("[").str[0].isin(params)
    ]
    worst = (
        f"Across all {len(fit_diagnostics)} quantities: max R-hat {fit_diagnostics['R_hat'].max():.4f}, "
        f"min ESS_bulk {fit_diagnostics['ESS_bulk'].min():.0f}, min ESS_tail {fit_diagnostics['ESS_tail'].min():.0f}."
    )
    sections = [
        f"# {model_dir.name} {kind} report",
        f"Generated {pd.Timestamp.now():%Y-%m-%d %H:%M}, watershed {model_config.TARGET_WATERSHED}. "
        f"Fitted on {model_config.TRAIN_WINDOW_START:%Y-%m-%d} to {model_config.TRAIN_WINDOW_END:%Y-%m-%d}; "
        f"scores and plots on {pd.Timestamp(scored_window[0]):%Y-%m-%d} to {pd.Timestamp(scored_window[1]):%Y-%m-%d}.",
        "## Fit diagnostics",
        worst,
        _markdown_table(param_rows.rename_axis("quantity"), index=True),
        "## Score comparison (baseline = raw HRRR)",
        "brier scores the chance of rain alone; crps_mm the full amount forecast, also split by observed "
        "wet and dry hours (n_wet wet hours of n).",
        _markdown_table(score_comparison),
    ]
    for name, fig in figures.items():
        title = name.replace("_", " ").capitalize()
        sections.append(f"## {title}")
        if fig is None:
            sections.append("Skipped (see the run's output).")
            continue
        plot_name = f"{IMAGES_DIR}/{name}_{kind}.png"
        (model_dir / IMAGES_DIR).mkdir(exist_ok=True)
        fig.savefig(model_dir / plot_name, dpi=150, bbox_inches="tight")
        sections.append(f"![{title}]({plot_name})")
    report_path.write_text("\n\n".join(sections) + "\n")
    print(f"Saved report to {report_path}")
    return report_path


def main(
    model_name: str,
    use_prior_predictive: bool = False,
    validation_start=model_config.VALIDATION_WINDOW_START,
    validation_end=model_config.VALIDATION_WINDOW_END,
    assume_downloaded: bool = True,
):
    """Fit the model on the training window and write a report to its directory.

    Posterior (default): fit on the training window, then predict the validation window from the
    fit without refitting; scores and plots use the validation window (report_validation.md).
    Prior predictive (use_prior_predictive=True): sample the priors alone; scores and plots use
    the training window (report_prior.md), since there is no fit to validate.
    """
    model = PrecipitationForecastModel.from_version(model_name)
    X_train, y_train = model.load_data(assume_downloaded=assume_downloaded)
    if use_prior_predictive:
        fit, pred = model.run_prior_predictive(X_train, y_train, seed=model_config.SEED)
        X, y, kind = X_train, y_train, "prior"
        scored_window = (model_config.TRAIN_WINDOW_START, model_config.TRAIN_WINDOW_END)
    else:
        fit, _ = model.run_posterior_predictive(
            X_train, y_train, seed=model_config.SEED
        )
        X, y = model.load_data(
            validation_start, validation_end, assume_downloaded=assume_downloaded
        )
        pred = model.predict(fit, X_train, X, y, seed=model_config.SEED)
        kind, scored_window = "validation", (validation_start, validation_end)

    fit_diagnostics = run_fit_diagnostics(fit)

    # Score the baseline on exactly the forecasts the model predicted: same runs, lead times and
    # cells, and none of the rows the model dropped (NaN in every draw).
    X_matched = X.sel(
        init_time=pred.init_time, lead_time=pred.lead_time, y=pred.y, x=pred.x
    )
    predicted = pred.precipitation_surface.notnull().any("draw")
    X_matched = X_matched.assign(
        total_precipitation_surface=X_matched.total_precipitation_surface.where(
            predicted
        )
    )
    baseline_score = score_baseline(X_matched, y)
    model_score = score_model(pred, y)
    score_comparison = baseline_score.merge(
        model_score,
        on=["scale", "lead_time_h", "n", "n_wet"],
        suffixes=("_baseline", "_model"),
    )
    score_comparison = score_comparison[
        ["scale", "lead_time_h"]
        + [
            f"{score}_{who}"
            for score in ("brier", "crps_mm", "crps_wet_mm", "crps_dry_mm")
            for who in ("baseline", "model")
        ]
        + ["n", "n_wet"]
    ]
    figures = {
        "focal_cell_predictions": plot_focal_cell_predictions(pred, X, y),
        "reliability": plot_reliability(pred, X_matched, y),
        "exceedance_calibration": plot_exceedance_calibration(pred, X_matched, y),
    }
    save_report(model, fit_diagnostics, score_comparison, figures, kind, scored_window)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run the Bayesian workflow on the provided model"
    )
    parser.add_argument(
        "--model",
        "-m",
        type=str,
        default=None,
        required=True,
        help="Model directory under models/ to run through the Bayesian workflow (e.g. v0.0)",
    )
    parser.add_argument(
        "--use-prior-predictive",
        "-p",
        action="store_true",
        help="Run the prior predictive workflow instead of the posterior predictive workflow",
    )
    parser.add_argument(
        "--validation-start",
        type=pd.Timestamp,
        default=model_config.VALIDATION_WINDOW_START,
        help="Start of the window to validate on (default: model_config.VALIDATION_WINDOW_START)",
    )
    parser.add_argument(
        "--validation-end",
        type=pd.Timestamp,
        default=model_config.VALIDATION_WINDOW_END,
        help="End of the window to validate on (default: model_config.VALIDATION_WINDOW_END)",
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download any training- or validation-window data missing from the cache first",
    )
    args = parser.parse_args()
    main(
        args.model,
        use_prior_predictive=args.use_prior_predictive,
        validation_start=args.validation_start,
        validation_end=args.validation_end,
        assume_downloaded=not args.download,
    )
