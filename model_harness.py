import argparse
import subprocess
import time
import tempfile
from pathlib import Path
import cmdstanpy
import numpy as np
import pandas as pd
import xarray as xr
from typing import Tuple
import matplotlib.pyplot as plt
from scores.probability import brier_score, crps_for_ensemble


import model_config
from pandera.typing.xarray import Dataset

import results
import report_v1
import report_v2
import report_basin
import report_v3
from models.base_model import PrecipitationForecastModel
from datatypes import ForecastVariables, Observations, Predictions

MEMBER_DIM = "member"
IMAGES_DIR = "images"  # report figures go in results/<version>/images/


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
    fcst: xr.DataArray,
    y: Dataset[Observations],
    rain_threshold_mm: float = model_config.RAIN_THRESHOLD_MM,
    heavy_threshold_mm: float = model_config.HEAVY_RAIN_THRESHOLD_MM,
    by_cell: bool = False,
) -> pd.DataFrame:
    """Scores of an ensemble forecast with dims (MEMBER_DIM, init_time, lead_time, y, x).

    - brier: Brier score of rain/no rain; the forecast probability is the fraction of members at
      or above rain_threshold_mm.
    - crps_mm: CRPS (ecdf estimator), treating the members as the forecast distribution itself.
    - heavy_crps_mm: threshold-weighted CRPS that counts only amounts above heavy_threshold_mm
      (the CRPS of max(forecast, t) against max(observed, t)). It scores every hour, so unlike a
      CRPS over observed wet hours only, it doesn't reward forecasting more rain than falls.
    - n, n_wet, n_heavy: scored hours, observed wet hours, observed hours above heavy_threshold_mm.
    - obs_max_mm: largest observed hourly amount.
    - fcst_max_mm, fcst_max_lo_mm, fcst_max_hi_mm: median and 5-95% range across members of each
      member's largest amount, comparable to obs_max_mm for a model's draws (each draw is one
      plausible set of hours). Not meaningful for climatology, whose members are single hours.
    - fcst_largest_mm: largest amount in any member.

    Scores are computed at three scales, one row each:
    - "focal": model_config's focal cell at its focal lead time (the deep-dive case study)
    - "domain_by_lead": every cell in the forecast, one row per lead time
    - "domain": every cell and every lead time pooled
    - "cell" (only with by_cell): each cell over every lead time, with its y and x
    """
    # Score only (forecast, observation) pairs where both exist, so every scale is scored on the same pairs.
    fcst, obs, valid = _pair_with_observations(fcst, y)
    fcst_prob_rain = (fcst >= rain_threshold_mm).mean(MEMBER_DIM).where(valid)
    wet = valid & (obs >= rain_threshold_mm)
    heavy = valid & (obs > heavy_threshold_mm)
    obs_rain = wet.astype(float).where(valid)
    # NaN stays NaN through np.maximum, so invalid pairs stay masked.
    fcst_heavy = np.maximum(fcst, heavy_threshold_mm)
    obs_heavy = np.maximum(obs, heavy_threshold_mm)

    def _scores(preserve_dims, subset=lambda da: da):
        def crps(f, o):
            return crps_for_ensemble(
                subset(f),
                subset(o),
                ensemble_member_dim=MEMBER_DIM,
                method="ecdf",
                preserve_dims=preserve_dims,
            )

        def count(mask):
            m = subset(mask)
            return m.sum(dim=[d for d in m.dims if d not in (preserve_dims or [])])

        def largest(da):
            # max over everything except preserve_dims and the members
            da = subset(da)
            keep = (*(preserve_dims or []), MEMBER_DIM)
            return da.max(dim=[d for d in da.dims if d not in keep])

        member_max = largest(fcst)

        def member_quantile(q):
            return member_max.quantile(q, dim=MEMBER_DIM).drop_vars("quantile")

        return dict(
            brier=brier_score(
                subset(fcst_prob_rain), subset(obs_rain), preserve_dims=preserve_dims
            ),
            crps_mm=crps(fcst, obs),
            heavy_crps_mm=crps(fcst_heavy, obs_heavy),
            n=count(valid),
            n_wet=count(wet),
            n_heavy=count(heavy),
            obs_max_mm=largest(obs),
            fcst_max_mm=member_quantile(0.5),
            fcst_max_lo_mm=member_quantile(0.05),
            fcst_max_hi_mm=member_quantile(0.95),
            fcst_largest_mm=member_max.max(MEMBER_DIM),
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

    rows = []
    # v3 scores one lead at a time, so the focal lead may be missing
    if np.timedelta64(model_config.FOCAL_LEAD_TIME, "h") in fcst.lead_time.values:
        rows.append(
            dict(
                scale="focal",
                **_row(_scores(None, focal_subset), model_config.FOCAL_LEAD_TIME),
            )
        )
    by_lead = _scores(["lead_time"])
    for lt in by_lead["n"].lead_time.values:
        rows.append(
            dict(
                scale="domain_by_lead",
                **_row(by_lead, int(lt / np.timedelta64(1, "h")), lead_time=lt),
            )
        )
    rows.append(dict(scale="domain", **_row(_scores(None), pd.NA)))
    if by_cell:
        cell = _scores(["y", "x"])
        for cy in cell["n"].y.values:
            for cx in cell["n"].x.values:
                rows.append(dict(scale="cell", y=float(cy), x=float(cx), **_row(cell, pd.NA, y=cy, x=cx)))
    return pd.DataFrame(rows).astype({"lead_time_h": "Int64"})


TAIL_COUNT_THRESHOLDS_MM = (7.6, 15, 25)


def tail_table(pred: Dataset[Predictions], y: Dataset[Observations]) -> pd.DataFrame:
    """Heavy-rain calibration of a model's draws at each lead time.

    - obs > t / model > t: observed hours above t mm, and the model's mean count across draws.
    - obs > q95 / q99: among observed wet hours, the share above the model's 95th / 99th
      percentile of its wet draws for that hour. A calibrated amount tail gives 0.05 / 0.01;
      more means the tail is too light, less that it is too heavy.
    """
    fcst, obs, valid = _pair_with_observations(model_forecast(pred), y)
    rain = model_config.RAIN_THRESHOLD_MM
    rows = []
    for lead in fcst.lead_time.values:
        f = fcst.sel(lead_time=lead).values.reshape(fcst.sizes[MEMBER_DIM], -1)
        o = obs.sel(lead_time=lead).values.ravel()
        ok = valid.sel(lead_time=lead).values.ravel()
        f, o = f[:, ok], o[ok]
        row = {"lead (h)": int(lead / np.timedelta64(1, "h"))}
        for t in TAIL_COUNT_THRESHOLDS_MM:
            row[f"obs > {t:g}"] = int((o > t).sum())
            row[f"model > {t:g}"] = round(float((f > t).sum(axis=1).mean()), 1)
        wet = o >= rain
        wet_draws = np.where(f[:, wet] >= rain, f[:, wet], np.nan)
        for q in (95, 99):
            # Hours where no draw is wet have no wet percentile; they count as above it.
            with np.errstate(all="ignore"):
                pct = np.nanpercentile(wet_draws, q, axis=0)
            row[f"obs > q{q}"] = round(float(np.mean(~(o[wet] <= pct))), 3)
        rows.append(row)
    return pd.DataFrame(rows)


ACCUMULATION_HOURS = (3, 6)


def _consecutive_leads(fcst: xr.DataArray) -> np.ndarray:
    """The forecast's lead times in hours, or an empty array unless they are consecutive."""
    hours = (fcst.lead_time.values / np.timedelta64(1, "h")).astype(int)
    return hours if len(hours) >= 3 and np.all(np.diff(hours) == 1) else np.array([], int)


def path_tables(
    pred: Dataset[Predictions], X: Dataset[ForecastVariables], y: Dataset[Observations]
) -> dict:
    """How the draws behave across consecutive lead times (one forecast run's hours in a row),
    which per-hour scores can't see. Empty unless the leads are consecutive.

    - Persistence: correlation of log1p amounts between consecutive hours of the same run, and
      the chance the next hour is wet given this one is, for the observations and the draws.
    - Totals: CRPS of non-overlapping 3 h and 6 h totals over the run's hours, for raw HRRR and
      the model. Draws that jump independently from hour to hour make totals too narrow.
    """
    # 1000 draws are plenty for these and keep memory down
    fcst, obs, valid = _pair_with_observations(model_forecast(pred).isel({MEMBER_DIM: slice(0, 1000)}), y)
    if len(_consecutive_leads(fcst)) == 0:
        return {}
    hrrr = baseline_forecast(match_baseline(X, pred)).sel(lead_time=fcst.lead_time).where(valid)
    rain = model_config.RAIN_THRESHOLD_MM
    a, b = slice(None, -1), slice(1, None)

    def persistence(da):
        now, nxt = da.isel(lead_time=a).values, da.isel(lead_time=b).values
        both = ~np.isnan(now) & ~np.isnan(nxt)
        # Pool over runs, cells and (for the model) draws
        corr = np.corrcoef(np.log1p(now[both]), np.log1p(nxt[both]))[0, 1]
        wet_now = (now >= rain) & both
        return corr, float(((nxt >= rain) & wet_now).sum() / wet_now.sum())

    rows = []
    for name, da in (("Observed", obs), ("Model draws", fcst)):
        corr, p_wet = persistence(da)
        rows.append({"": name, "lag-1 correlation": round(float(corr), 3), "P(wet next | wet)": round(p_wet, 3)})
    persist = pd.DataFrame(rows)

    rows = []
    for hours in ACCUMULATION_HOURS:
        n_blocks = fcst.sizes["lead_time"] // hours
        if n_blocks == 0:
            continue
        block = xr.DataArray(np.repeat(np.arange(n_blocks), hours), dims="lead_time")
        keep = slice(0, n_blocks * hours)

        def totals(da):
            da = da.isel(lead_time=keep)
            # A block counts only if every hour in it is valid
            return da.assign_coords(block=block).groupby("block").sum(skipna=False)

        o, f, h = totals(obs), totals(fcst), totals(hrrr)
        ok = o.notnull() & f.notnull().all(MEMBER_DIM)
        crps = lambda e: float(
            crps_for_ensemble(e.where(ok), o.where(ok), ensemble_member_dim=MEMBER_DIM, method="ecdf")
        )
        rows.append(
            {
                "total": f"{hours} h",
                "blocks": int(ok.sum()),
                "obs > 25 mm": int((o.where(ok) > 25).sum()),
                "CRPS HRRR (mm)": round(crps(h), 4),
                "CRPS model (mm)": round(crps(f), 4),
            }
        )
    return {"persistence": persist, "totals": pd.DataFrame(rows)}


def plot_example_paths(pred: Dataset[Predictions], y: Dataset[Observations], n_draws: int = 6):
    """A few of the model's draws across lead times for the run with the most observed rain at
    the focal cell, against the observations. None unless the leads are consecutive."""
    fcst, obs, _ = _pair_with_observations(
        PrecipitationForecastModel.filter_focal_cell(model_forecast(pred)), y
    )
    fcst, obs = (a.squeeze(["y", "x"], drop=True) for a in (fcst, obs))
    hours = _consecutive_leads(fcst)
    if len(hours) == 0:
        return None
    run = int(obs.sum("lead_time").argmax())
    o, f = obs.isel(init_time=run), fcst.isel(init_time=run)
    fig, ax = plt.subplots(figsize=(8, 3.5))
    rng = np.random.default_rng(0)
    for i, m in enumerate(rng.choice(f.sizes[MEMBER_DIM], n_draws, replace=False)):
        ax.plot(hours, f.isel({MEMBER_DIM: m}).values, color="tab:blue", alpha=0.5, lw=1,
                label="Model draws" if i == 0 else None)
    ax.plot(hours, f.median(MEMBER_DIM).values, color="tab:blue", lw=2.5, label="Model median")
    ax.plot(hours, o.values, color="black", lw=2, marker="o", ms=3, label="Observed")
    init = pd.Timestamp(fcst.init_time.values[run])
    ax.set(xlabel="Lead time (h)", ylabel="Hourly precipitation (mm)",
           title=f"Example draws across lead times, run {init:%Y-%m-%d %H}Z (focal cell)")
    ax.legend()
    fig.tight_layout()
    return fig


def baseline_forecast(X: Dataset[ForecastVariables]) -> xr.DataArray:
    """Raw HRRR as a one-member ensemble. Pass X matched to the predictions (see match_baseline)."""
    return X.total_precipitation_surface.expand_dims({MEMBER_DIM: 1})


def model_forecast(pred: Dataset[Predictions]) -> xr.DataArray:
    """A model's predictive draws as an ensemble, one member per draw."""
    return pred.precipitation_surface.rename(draw=MEMBER_DIM)


def climatology_forecast(
    y_train: Dataset[Observations], pred: Dataset[Predictions]
) -> xr.DataArray:
    """Climatology as an ensemble: every training-window hour observed at a cell is one member, and
    every forecast of that cell gets the same members. Shaped like pred and NaN wherever pred
    has no prediction, so it is scored on the same forecasts.

    Memory grows with training hours x forecasts; fine for one cell, revisit for many cells.
    """
    clim = y_train.precipitation_surface.sel(y=pred.y, x=pred.x)
    clim = clim.rename(time=MEMBER_DIM).drop_vars(MEMBER_DIM)
    predicted = pred.precipitation_surface.notnull().any("draw")
    return clim * xr.ones_like(predicted, dtype=float).where(predicted)


def match_baseline(
    X: Dataset[ForecastVariables], pred: Dataset[Predictions]
) -> Dataset[ForecastVariables]:
    """X subset to exactly the forecasts the model predicted: same runs, lead times and cells, and
    none of the rows the model dropped (NaN in every draw)."""
    X = X.sel(init_time=pred.init_time, lead_time=pred.lead_time, y=pred.y, x=pred.x)
    predicted = pred.precipitation_surface.notnull().any("draw")
    return X.assign(
        total_precipitation_surface=X.total_precipitation_surface.where(predicted)
    )


SCORE_LABELS = {
    "brier": "Brier",
    "crps_mm": "CRPS (mm)",
    "heavy_crps_mm": f"Heavy-rain CRPS, > {model_config.HEAVY_RAIN_THRESHOLD_MM:g} mm (mm)",
}


def score_table(scores: dict, scale: str = "domain") -> pd.DataFrame:
    """One row per score: climatology, raw HRRR and the model, then HRRR's and the model's skill
    against climatology (1 - score / climatology score; 0 = no better than climatology, 1 =
    perfect, negative = worse). scores maps "climatology", "hrrr" and "model" to the output of
    _score_ensemble; scale picks which of its rows to show."""
    row = {who: df[df.scale == scale].iloc[0] for who, df in scores.items()}
    out = []
    for key, label in SCORE_LABELS.items():
        clim, hrrr, model = (row[w][key] for w in ("climatology", "hrrr", "model"))
        out.append(
            {
                "score": label,
                "climatology": clim,
                "raw HRRR": hrrr,
                "model": model,
                "HRRR skill": 1 - hrrr / clim,
                "model skill": 1 - model / clim,
            }
        )
    return pd.DataFrame(out)


def max_table(scores: dict, scale: str = "domain") -> pd.DataFrame:
    """Largest hourly amounts: observed, then each forecast's typical largest value (median and
    5-95% range across members of each member's max) and its single largest value."""
    row = {who: df[df.scale == scale].iloc[0] for who, df in scores.items()}
    out = [{"": "Observed", "typical max (mm)": f"{row['model']['obs_max_mm']:.3g}", "largest (mm)": ""}]
    for who, label in (("hrrr", "Raw HRRR"), ("model", "Model"), ("climatology", "Climatology")):
        r = row[who]
        typical = (
            "" if who == "climatology"
            else f"{r['fcst_max_mm']:.3g} ({r['fcst_max_lo_mm']:.3g}-{r['fcst_max_hi_mm']:.3g})"
            if who == "model" else f"{r['fcst_max_mm']:.3g}"
        )
        out.append({"": label, "typical max (mm)": typical, "largest (mm)": f"{r['fcst_largest_mm']:.3g}"})
    return pd.DataFrame(out)


def _format_lat_lon(lat: float, lon: float) -> str:
    """e.g. 44.51°N, 72.81°W"""
    return (
        f"{abs(lat):.2f}°{'N' if lat >= 0 else 'S'}, "
        f"{abs(lon):.2f}°{'E' if lon >= 0 else 'W'}"
    )


def plot_focal_cell_predictions(
    pred: Dataset[Predictions], X: Dataset[ForecastVariables], y: Dataset[Observations]
):
    """Plot the predictive distribution against observed precipitation, over valid time, at
    model_config's focal cell and focal lead time only.

    Top panel: blue areas up to the predictive median (dark; of all draws, so mostly 0 mm) and
    up to the 95th percentile (light), with the raw HRRR forecast and the MRMS observation as
    hourly step lines on top. The y-axis is log and starts at the rain threshold, so values below
    it, including dry hours, drop off the bottom; the bottom panel covers them. Lines break at
    hours with no forecast.
    Bottom panel: the predictive probability of rain (>= the rain threshold) over grey bands for
    the hours observed wet, with a red strip along the top for the hours HRRR forecast wet.
    Only valid times from model_config's FOCAL_PLOT_START to FOCAL_PLOT_END are shown, unless
    none fall in that window, in which case everything is.

    pred is a model's predictive draws, with dims (draw, init_time, lead_time, y, x).
    X is the untransformed HRRR forecasts at the same cell, lead time and runs.
    y is the MRMS observations, with dims (time, y, x).
    Returns the figure, or None (with a message) if pred doesn't include the focal cell and
    lead time.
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
    in_window = (
        pred_cell.valid_time >= np.datetime64(model_config.FOCAL_PLOT_START)
    ) & (pred_cell.valid_time < np.datetime64(model_config.FOCAL_PLOT_END))
    if in_window.any():
        pred_cell = pred_cell.isel(init_time=in_window.values)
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
    rain = model_config.RAIN_THRESHOLD_MM
    p_rain = (pred_cell >= rain).mean("draw")
    obs = obs_cell.values
    obs_wet = obs >= rain

    # Reindex onto every hour so lines break (NaN) at missing forecasts instead of bridging them.
    hours = pd.date_range(valid_time.min(), valid_time.max(), freq="h")

    def hourly(values):
        return pd.Series(values, index=valid_time).reindex(hours).to_numpy()

    # Median of all draws, per hour. Mostly 0 mm, so mostly below the axis.
    median = pred_cell.median("draw").values
    p95 = pred_cell.quantile(0.95, dim="draw").values

    # Margins in inches, so the title fits above the panels.
    header_in, footer_in, panels_in = 0.5, 0.9, 5.6
    height = header_in + panels_in + footer_in
    fig, (ax, ax_p) = plt.subplots(
        2,
        1,
        figsize=(14, height),
        sharex=True,
        gridspec_kw={
            "height_ratios": [3, 1],
            "hspace": 0.06,
            "top": 1 - header_in / height,
            "bottom": footer_in / height,
            "left": 0.06,
            "right": 0.78,
        },
    )

    # Thin hourly steps. Values below the axis floor are clipped just under it, so the lines
    # drop off the bottom edge instead of being masked by the log scale.
    def floored(values):
        return np.where(values < rain, rain / 10, values)

    # Areas filled up from below the axis floor, so they read as "up to this amount".
    for values, alpha, label in [
        (p95, 0.2, "Predictive, up to 95th percentile"),
        (median, 0.5, "Predictive, up to median"),
    ]:
        ax.fill_between(
            hours,
            rain / 10,
            floored(hourly(values)),
            step="mid",
            color="tab:blue",
            alpha=alpha,
            linewidth=0,
            label=label,
        )
    for values, color, label in [
        (hrrr_cell.values, "tab:red", "HRRR forecast"),
        (obs, "black", "Observed (MRMS)"),
    ]:
        ax.step(
            hours,
            floored(hourly(values)),
            where="mid",
            color=color,
            linewidth=1.2,
            label=label,
        )
    ax.set_yscale("log")
    ax.set_ylim(bottom=rain)
    ax.set_ylabel("Hourly precipitation (mm, log)")
    ax.grid(axis="y", color="0.9", linewidth=0.8)

    # Bars, not fill_between(where=...), which gives a lone wet hour zero width.
    hour_bar = dict(
        width=1 / 24, linewidth=0
    )  # one hour, in matplotlib date units (days)
    ax_p.bar(
        valid_time[obs_wet],
        1,
        color="0.8",
        label=f"Observed wet hour (≥ {rain:g} mm)",
        **hour_bar,
    )
    ax_p.fill_between(
        hours,
        0,
        hourly(p_rain.values),
        step="mid",
        color="tab:blue",
        alpha=0.6,
        linewidth=0,
        label=f"P(rain ≥ {rain:g} mm)",
    )
    # HRRR's wet hours as a strip in headroom above P = 1.
    ax_p.bar(
        valid_time[hrrr_cell.values >= rain],
        0.08,
        bottom=1.04,
        color="tab:red",
        label=f"HRRR wet hour (≥ {rain:g} mm)",
        **hour_bar,
    )
    ax_p.set_ylim(0, 1.14)
    ax_p.set_yticks([0, 0.25, 0.5, 0.75, 1])
    ax_p.set_ylabel("P(rain)")
    ax_p.set_xlabel("Valid time (UTC)")
    ax_p.grid(axis="y", color="0.9", linewidth=0.8)
    for label in ax_p.get_xticklabels():
        label.set_rotation(30)
        label.set_horizontalalignment("right")

    watershed = model_config.TARGET_WATERSHED.replace("_", " ").title()
    where = ""
    if "latitude" in hrrr_cell.coords and "longitude" in hrrr_cell.coords:
        where = f" ({_format_lat_lon(float(hrrr_cell.latitude), float(hrrr_cell.longitude))})"
    fig.suptitle(
        f"{watershed} focal HRRR cell{where}, lead time {model_config.FOCAL_LEAD_TIME} h",
        y=1 - 0.15 / height,
        va="top",
    )
    # Each panel's legend sits beside it.
    for a in (ax, ax_p):
        a.legend(loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False, fontsize=9)
    return fig


HEAVY_RAIN_COUNT_THRESHOLDS_MM = (1, 2, 5, 7.6, 10, 20)
# Bottom of the log count axis; smaller counts (including 0) only show as a label.
COUNTS_AXIS_FLOOR = 0.1
FORECAST_COLORS = {
    "Model": "tab:blue",
    "Raw HRRR": "tab:red",
    "Climatology": "tab:grey",
}


def plot_heavy_rain_counts(windows: dict, thresholds_mm=HEAVY_RAIN_COUNT_THRESHOLDS_MM):
    """Observed vs expected number of hours above each threshold, one panel per window.

    windows maps a panel title to (forecasts, y), where forecasts maps "Model", "Raw HRRR" and
    "Climatology" to ensembles with dims (MEMBER_DIM, init_time, lead_time, y, x), all scored on
    the same forecasts. A forecast's expected count is the sum of its exceedance probabilities
    (the fraction of members above the threshold). Bars taller than the observed count mean the
    forecast overpredicts how often that amount is exceeded; the gap growing at higher thresholds
    means it overpredicts how much rain falls, too. Counts are printed on the bars.
    """
    n_panels = len(windows)
    fig, axes = plt.subplots(1, n_panels, figsize=(8 * n_panels, 4.5), squeeze=False)
    t = np.asarray(thresholds_mm)
    labels = ["Observed"] + list(FORECAST_COLORS)
    width = 0.8 / len(labels)
    for ax, (title, (forecasts, y)) in zip(axes[0], windows.items()):
        counts = {}
        for name in FORECAST_COLORS:
            f, obs, valid = _pair_with_observations(forecasts[name], y)
            counts[name] = [
                float((f > ti).mean(MEMBER_DIM).where(valid).sum()) for ti in t
            ]
        # Every forecast is scored on the same pairs, so the last one gives the observed counts.
        counts["Observed"] = [int((obs > ti).sum()) for ti in t]
        for i, name in enumerate(labels):
            x = np.arange(len(t)) + (i - (len(labels) - 1) / 2) * width
            bars = ax.bar(
                x,
                counts[name],
                width,
                label=name,
                color=FORECAST_COLORS.get(name, "black"),
            )
            # Labels drawn by hand so bars below the axis floor (e.g. 0 observed) still get one.
            for xi, c in zip(x, counts[name]):
                ax.annotate(
                    (
                        f"{c:.0f}"
                        if name == "Observed"
                        else f"{c:.1f}" if c >= 0.1 else f"{c:.1g}"
                    ),
                    (xi, max(c, COUNTS_AXIS_FLOOR)),
                    xytext=(0, 1),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=7,
                )
        ax.set_xticks(np.arange(len(t)), [f"> {ti:g} mm" for ti in t])
        ax.set_yscale("log")
        # Headroom on the log axis for the labels.
        ax.set_ylim(COUNTS_AXIS_FLOOR, 3 * max(max(c) for c in counts.values()))
        ax.set_title(title)
        ax.set_xlabel("Hourly precipitation")
        ax.set_ylabel("Hours (log)")
    axes[0][0].legend(loc="upper right")
    fig.suptitle("Hours above each amount: observed vs expected by each forecast")
    fig.tight_layout()
    return fig


def _wilson_bins(prob: np.ndarray, event: np.ndarray, edges: np.ndarray) -> np.ndarray:
    """Per non-empty bin: mean forecast chance, observed frequency, 95% Wilson interval, count."""
    idx = np.clip(np.digitize(prob, edges[1:-1]), 0, len(edges) - 2)
    stats = []
    for b in range(len(edges) - 1):
        in_bin = idx == b
        n = in_bin.sum()
        if n == 0:
            continue
        p_hat, z = event[in_bin].mean(), 1.96
        centre = (p_hat + z**2 / (2 * n)) / (1 + z**2 / n)
        half = z * np.sqrt(p_hat * (1 - p_hat) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
        # Clamp: at p_hat of 0 or 1, rounding can put a bound ~1e-17 past p_hat
        lo, hi = min(centre - half, p_hat), max(centre + half, p_hat)
        stats.append((prob[in_bin].mean(), p_hat, lo, hi, n))
    return np.array(stats).T


def plot_reliability(
    pred: Dataset[Predictions],
    X: Dataset[ForecastVariables],
    y: Dataset[Observations],
    rain_threshold_mm: float = model_config.RAIN_THRESHOLD_MM,
    heavy_threshold_mm: float = model_config.HEAVY_RAIN_THRESHOLD_MM,
):
    """Reliability diagrams for the chance of rain (left) and of heavy rain (right), pooled over
    every scored cell and lead time.

    A forecast's chance is the fraction of draws at or above rain_threshold_mm (left) or above
    heavy_threshold_mm (right). Forecasts are binned by that chance; each point is a bin's mean
    forecast chance against the fraction of its hours where the event happened, with a 95% Wilson
    interval, so a reliable model sits on the diagonal. Heavy rain is rare, so its bins are few
    and concentrated at low chances. Raw HRRR (X, matched to pred) is shown in red: its chance is
    0 or 1, so it gives two points. The lower panels count forecasts per bin (log scale).
    """
    events = [
        (
            f"rain (>= {rain_threshold_mm:g} mm)",
            lambda a: a >= rain_threshold_mm,
            np.linspace(0, 1, 11),
        ),
        (
            f"heavy rain (> {heavy_threshold_mm:g} mm)",
            lambda a: a > heavy_threshold_mm,
            np.array([0, 0.05, 0.15, 0.3, 1]),
        ),
    ]
    forecasts = {
        "Model": (model_forecast(pred), "tab:blue", "o", "-"),
        "Raw HRRR": (baseline_forecast(X), "tab:red", "s", "none"),
    }
    fig, axes = plt.subplots(
        2, 2, figsize=(12, 7.5), sharex=True, gridspec_kw={"height_ratios": [3, 1]}
    )
    for col, (label, happened, edges) in enumerate(events):
        ax, ax_n = axes[0, col], axes[1, col]
        ax.plot(
            [0, 1],
            [0, 1],
            color="grey",
            linestyle="--",
            linewidth=1,
            label="Perfectly reliable",
        )
        for name, (fcst, color, marker, linestyle) in forecasts.items():
            f, obs, valid = _pair_with_observations(fcst, y)
            prob = happened(f).mean(MEMBER_DIM).values[valid.values]
            event = happened(obs.values[valid.values])
            x, freq, lo, hi, _ = _wilson_bins(prob, event, edges)
            ax.errorbar(
                x,
                freq,
                yerr=[freq - lo, hi - freq],
                color=color,
                marker=marker,
                linestyle=linestyle,
                capsize=3,
                label=name,
            )
            if name == "Model":
                model_prob, base_rate = prob, event.mean()
        ax.axhline(
            base_rate,
            color="black",
            linewidth=0.8,
            linestyle=":",
            label=f"Observed rate ({base_rate:.1%})",
        )
        ax.set_xlim(-0.03, 1.03)  # room for raw HRRR's points at exactly 0 and 1
        ax.set_ylim(0, 1)
        ax.set_ylabel("Observed fraction of hours")
        ax.set_title(f"Chance of {label}, {len(model_prob)} forecasts")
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
        ax_n.set_xlabel(f"Forecast chance of {label.split(' (')[0]}")
        ax_n.set_ylabel("Forecasts")
    fig.tight_layout()
    return fig


def _pit_bounds(
    fcst: xr.DataArray, y: Dataset[Observations]
) -> Tuple[np.ndarray, np.ndarray]:
    """F(obs-) and F(obs) for every scored (forecast, observation) pair, with F the forecast
    members' empirical CDF.

    Each hour's PIT is taken as spread evenly between the two (the non-randomized PIT of Czado,
    Gneiting & Held 2009). They differ on ties, mostly a dry hour with dry members, which is how
    the point mass at 0 mm is handled fairly. For a calibrated forecast the PITs are Uniform(0, 1).
    """
    fcst, obs, valid = _pair_with_observations(fcst, y)
    below = (fcst < obs).mean(MEMBER_DIM).values[valid.values]
    at_or_below = (fcst <= obs).mean(MEMBER_DIM).values[valid.values]
    return below, at_or_below


def _pit_cdf(u, below: np.ndarray, at_or_below: np.ndarray) -> np.ndarray:
    """Fraction of hours with PIT <= u, each hour's PIT uniform on [below, at_or_below]."""
    u = np.asarray(u, dtype=float)[:, None]
    width = at_or_below - below
    ramp = np.clip((u - below) / np.where(width > 0, width, 1), 0, 1)
    point = (u >= below).astype(float)  # no tie: all the hour's mass sits at `below`
    return np.where(width > 0, ramp, point).mean(axis=1)


def plot_exceedance_calibration(
    pred: Dataset[Predictions],
    X: Dataset[ForecastVariables],
    y: Dataset[Observations],
):
    """Calibration of the full amount forecast, pooled over every scored cell and lead time.

    Dry and light hours dominate it, so it shows bias in typical amounts well but hides tail
    problems; read it with plot_heavy_rain_counts.

    For each exceedance probability p, the forecast's (1 - p) quantile is an amount the forecast
    says is exceeded with probability p; the curve is the fraction of hours whose observed amount
    actually exceeded it, so a calibrated forecast sits on the diagonal. Computed from
    non-randomized PITs (see _pit_bounds): the fraction is P(PIT > 1 - p).

    Raw HRRR (X, matched to pred) is one value with no spread, so it has no real exceedance
    curve: it's drawn as its only two points, p = 0 (how often it rained more than forecast)
    and p = 1 (how often it rained less).

    Above the diagonal: amounts are exceeded more often than forecast (too low / too narrow in the
    upper tail); below it, less often. The grey band is the 95% range for a calibrated forecast
    with independent hours; neighbouring hours are correlated, so treat it as too narrow.
    The lower panel is the model's PIT histogram: flat when calibrated, U-shaped when
    overconfident, hump-shaped when underconfident, sloped when biased.
    """
    model_lo, model_hi = _pit_bounds(
        pred.precipitation_surface.rename(draw=MEMBER_DIM), y
    )
    hrrr_lo, hrrr_hi = _pit_bounds(
        X.total_precipitation_surface.expand_dims({MEMBER_DIM: 1}), y
    )
    rained_more = np.mean(hrrr_lo == 1)  # observed above HRRR
    rained_less = np.mean(hrrr_hi == 0)  # observed below HRRR

    p = np.linspace(0, 1, 201)
    exceeded = 1 - _pit_cdf(1 - p, model_lo, model_hi)
    n = len(model_lo)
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
    ax.plot(p, exceeded, color="tab:blue", linewidth=1.8, label="Model")
    # HRRR only says "exceeded with probability 0" (above its value) or "1" (below it).
    hrrr_p = np.array([0.0, 1.0])
    hrrr_y = np.array([rained_more, 1 - rained_less])
    ax.scatter(
        hrrr_p,
        hrrr_y,
        color="tab:red",
        marker="s",
        s=36,
        zorder=3,
        clip_on=False,
        label=f"Raw HRRR, only defined at p = 0 and 1:\n"
        f"{rained_more:.1%} rained more, {rained_less:.1%} rained less",
    )
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Forecast exceedance probability")
    ax.set_ylabel("Observed fraction of hours exceeding")
    ax.set_title(f"Calibration of the amount forecast, {n} forecasts")
    ax.legend(loc="upper left")

    bins = np.linspace(0, 1, 21)
    density = np.diff(_pit_cdf(bins, model_lo, model_hi)) / np.diff(bins)
    ax_h.bar(
        bins[:-1],
        density,
        width=np.diff(bins),
        align="edge",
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


def plot_parameter_posteriors(fit, param_names, ncols: int = 4):
    """Histogram of the posterior draws of each parameter, one panel per element of a vector
    parameter, with dashed lines at the 2.5% and 97.5% quantiles."""
    panels = []
    for name in param_names:
        draws = fit.stan_variable(name)
        if draws.ndim == 1:
            panels.append((name, draws))
        else:
            draws = draws.reshape(len(draws), -1)
            panels += [(f"{name}[{i + 1}]", draws[:, i]) for i in range(draws.shape[1])]
    nrows = -(-len(panels) // ncols)
    fig, axes = plt.subplots(
        nrows, ncols, figsize=(3.4 * ncols, 2.7 * nrows), squeeze=False
    )
    for ax, (label, d) in zip(axes.flat, panels):
        ax.hist(d, bins=40, color="tab:blue", alpha=0.7, edgecolor="white")
        lo, hi = np.quantile(d, [0.025, 0.975])
        for q in (lo, hi):
            ax.axvline(q, color="black", linestyle="--", linewidth=0.8)
        ax.set_title(
            f"{label}\nmean {d.mean():.3g}, sd {d.std():.2g}\n95% [{lo:.3g}, {hi:.3g}]",
            fontsize=9,
        )
        ax.set_yticks([])
    for ax in axes.flat[len(panels) :]:
        ax.axis("off")
    fig.suptitle("Posterior draws of each parameter (dashed: 95% interval)")
    fig.tight_layout()
    return fig


def plot_parameters_by_lead(fit, param_names, lead_hours):
    """Posterior median and 90% interval of each per-lead parameter against lead time. A parameter
    is per-lead when its first dimension has one entry per lead; a matrix parameter (lead, k) gets
    one line per column. Returns None if no parameter is per-lead."""
    series = []
    for name in param_names:
        draws = fit.stan_variable(name)
        if draws.ndim < 2 or draws.shape[1] != len(lead_hours):
            continue
        cols = draws.reshape(len(draws), len(lead_hours), -1)
        for k in range(cols.shape[2]):
            label = name if cols.shape[2] == 1 else f"{name}[, {k + 1}]"
            series.append((label, cols[:, :, k]))
    if not series:
        return None
    ncols = min(3, len(series))
    nrows = -(-len(series) // ncols)
    fig, axes = plt.subplots(
        nrows, ncols, figsize=(4 * ncols, 2.8 * nrows), squeeze=False
    )
    for ax, (label, d) in zip(axes.flat, series):
        lo, med, hi = np.quantile(d, [0.05, 0.5, 0.95], axis=0)
        ax.fill_between(lead_hours, lo, hi, color="tab:blue", alpha=0.25)
        ax.plot(lead_hours, med, "o-", color="tab:blue")
        ax.set_title(label, fontsize=10)
        ax.set_xlabel("Lead time (h)")
        ax.set_xticks(lead_hours)
    for ax in axes.flat[len(series) :]:
        ax.axis("off")
    fig.suptitle("Per-lead parameters: posterior median and 90% interval")
    fig.tight_layout()
    return fig


def by_lead_table(scores: dict) -> pd.DataFrame:
    """One row per lead time: observed wet and heavy hours, each score for climatology, raw HRRR
    and the model, and the model's typical max against the observed max."""
    by = {w: df[df.scale == "domain_by_lead"].set_index("lead_time_h") for w, df in scores.items()}
    out = pd.DataFrame(index=by["model"].index)
    out["wet h"] = by["model"]["n_wet"]
    out["heavy h"] = by["model"]["n_heavy"]
    for key, label in (("brier", "Brier"), ("crps_mm", "CRPS"), ("heavy_crps_mm", "heavy CRPS")):
        for who, short in (("climatology", "clim"), ("hrrr", "HRRR"), ("model", "model")):
            out[f"{label} {short}"] = by[who][key].map(lambda v: f"{v:.3g}")
    m = by["model"]
    out["obs max"] = m["obs_max_mm"].map(lambda v: f"{v:.3g}")
    out["model max"] = [
        f"{a:.3g} ({b:.3g}-{c:.3g})"
        for a, b, c in zip(m["fcst_max_mm"], m["fcst_max_lo_mm"], m["fcst_max_hi_mm"])
    ]
    return out.rename_axis("lead (h)").reset_index()


def _parameter_summary(fit, params) -> pd.DataFrame:
    """fit.summary() restricted to the model parameters and lp__.

    stansummary over every column (including Y_rep for each row) is slow, so only the parameter
    columns are summarized.
    """
    columns = [c for c in fit.column_names if c.split("[")[0] in params]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "summary.csv"
        subprocess.run(
            [str(Path(cmdstanpy.cmdstan_path()) / "bin" / "stansummary")]
            + fit.runset.csv_files
            + ["--percentiles=5,50,95", "--sig_figs=6", f"--csv_filename={out}"]
            + ["-i"]
            + columns,
            check=True,
            capture_output=True,
        )
        summary = pd.read_csv(out, index_col=0, comment="#", float_precision="high")
    summary.index.name = None
    # Drop sampler columns (accept_stat__, etc.) but keep lp__, as fit.summary() does
    return summary[[i == "lp__" or not i.endswith("__") for i in summary.index]]


def run_fit_diagnostics(fit, params):
    """Check the fit diagnostics of a CmdStanPy fit object over the model parameters.

    Raises an AssertionError if any of the following conditions are not met:
    - R-hat < 1.01 for all parameters
    - ESS_bulk > 400 for all parameters
    - ESS_tail > 400 for all parameters
    """
    summary = _parameter_summary(fit, params)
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


def _fmt_windows(windows) -> str:
    return ", ".join(
        f"{pd.Timestamp(s):%Y-%m-%d} to {pd.Timestamp(e):%Y-%m-%d}" for s, e in windows
    )


def sampler_stats(fit, timings: dict) -> dict:
    """Sampler cost and health: leapfrog steps per draw (a jump flags bad geometry), divergences,
    draws at the max tree depth, CmdStan's slowest chain time and the run's wall-clock steps."""
    mv = fit.method_variables()
    stats = {
        "leapfrog_per_draw": round(float(mv["n_leapfrog__"].mean()), 1),
        "divergences": int(mv["divergent__"].sum()),
        "max_treedepth_draws": int(np.sum(fit.max_treedepths))
        if fit.max_treedepths is not None
        else 0,
        "chain_seconds": round(max(t["total"] for t in fit.time)),
    }
    stats.update({f"{k}_seconds": round(v) for k, v in timings.items()})
    return stats


def save_report(
    model: PrecipitationForecastModel,
    fit_diagnostics: pd.DataFrame,
    scores: dict,
    figures: dict,
    kind: str,
    scored_windows: list,
    stats: dict,
    tail_tables: dict,
    paths: dict,
) -> Path:
    """Write the fit diagnostics, scores and figures to results/<version>/<kind>.md, plus the
    scores to results/<version>/scores_<kind>.json, so results can be reviewed without refitting.

    scores maps "climatology", "hrrr" and "model" to the output of _score_ensemble. The report
    shows the pooled "domain" table, plus the focal cell and lead time when the domain is bigger.

    The diagnostics table lists only lp__ and the parameters block (not transformed parameters or
    generated quantities, which have a row per data point), preceded by the worst R-hat and ESS
    across every quantity. kind names the report ("prior", "validation" or "test") and
    scored_windows lists the (start, end) windows of the data the scores and plots use. figures maps a short name (e.g. "focal_cell") to a matplotlib figure, or
    None to note that it was skipped; each becomes a section with images/<name>_<kind>.png.
    Overwrites earlier runs of the same kind.
    Returns the report's path.
    """
    version = model.model_dir().name
    out_dir = results.version_dir(version)
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / f"{kind}.md"
    params = set(model.stan_model().src_info()["parameters"]) | {"lp__"}
    param_rows = fit_diagnostics[
        fit_diagnostics.index.str.split("[").str[0].isin(params)
    ]
    worst = (
        f"Across all {len(fit_diagnostics) - 1} parameters and lp__: max R-hat {fit_diagnostics['R_hat'].max():.4f}, "
        f"min ESS_bulk {fit_diagnostics['ESS_bulk'].min():.0f}, min ESS_tail {fit_diagnostics['ESS_tail'].min():.0f}."
    )
    generated = pd.Timestamp.now()
    sections = [
        f"# {version} {kind} report",
        "[← All results](../README.md)",
        f"Generated {generated:%Y-%m-%d %H:%M}, watershed {model_config.TARGET_WATERSHED}. "
        f"Fitted on {_fmt_windows(model_config.TRAIN_WINDOWS)}; "
        f"scores and plots on {_fmt_windows(scored_windows)}.",
        "## Fit diagnostics",
        worst,
        f"Sampler: {stats['leapfrog_per_draw']:g} leapfrog steps per draw on average, "
        f"{stats['divergences']} divergences, {stats['max_treedepth_draws']} draws at the max "
        f"tree depth. Slowest chain {stats['chain_seconds']} s. Wall clock "
        + ", ".join(
            f"{k.removesuffix('_seconds').replace('_', ' ')} {v} s"
            for k, v in stats.items()
            if k.endswith("_seconds") and k != "chain_seconds"
        )
        + ".",
        _markdown_table(param_rows.rename_axis("quantity"), index=True),
        "## Scores",
        "Lower scores are better. Skill is against climatology (every training hour at the cell as "
        "the forecast): 0 is no better than climatology, 1 is perfect, negative is worse. Brier "
        "scores the chance of rain; CRPS the whole amount forecast; heavy-rain CRPS only the part "
        f"above {model_config.HEAVY_RAIN_THRESHOLD_MM:g} mm/h.",
    ]
    model_scores = scores["model"].set_index("scale")
    scales = ["domain"]
    if model_scores.loc["focal", "n"] != model_scores.loc["domain", "n"]:
        scales.append("focal")
    for scale in scales:
        row = model_scores.loc[scale]
        if len(scales) > 1:
            sections.append(
                f"### {'All cells and lead times' if scale == 'domain' else 'Focal cell and lead time'}"
            )
        sections += [
            f"{row['n']:.0f} forecasts: {row['n_wet']:.0f} wet hours (>= {model_config.RAIN_THRESHOLD_MM:g} mm), "
            f"{row['n_heavy']:.0f} heavy-rain hours (> {model_config.HEAVY_RAIN_THRESHOLD_MM:g} mm).",
            _markdown_table(score_table(scores, scale), float_format="{:.3g}"),
            "Largest hourly amounts. Typical max is the median (and 5-95% range) of each draw's "
            "largest hour, comparable to the observed max; largest is the biggest value in any draw "
            "(for climatology, the wettest training hour).",
            _markdown_table(max_table(scores, scale)),
        ]
    if kind != "prior":
        sections += model.report_sections()
    by_lead = scores["model"][scores["model"].scale == "domain_by_lead"]
    if len(by_lead) > 1:
        sections += [
            "### By lead time",
            "Scores at each lead time (lower is better; CRPS in mm). Model max is the median "
            "(5-95% range) of each draw's largest hour, to compare with the observed max.",
            _markdown_table(by_lead_table(scores)),
        ]
    if paths:
        sections += [
            "### Across lead times",
            "How the draws behave across one run's consecutive hours, which the per-hour scores "
            "above can't see. Persistence compares how strongly consecutive hours are linked in the "
            "draws and in the observations; totals scores non-overlapping 3 h and 6 h totals.",
            _markdown_table(paths["persistence"]),
            _markdown_table(paths["totals"]),
        ]
    if tail_tables:
        sections += [
            "### Heavy-rain calibration by lead time",
            "Observed hours above each threshold against the model's mean count across draws, "
            "and the share of observed wet hours above the model's 95th and 99th percentile of "
            "its wet draws (0.05 and 0.01 if the amount tail is calibrated; more means too light, "
            "less too heavy).",
        ]
        for window, table in tail_tables.items():
            sections += [f"**{window}**", _markdown_table(table)]
    for name, fig in figures.items():
        title = name.replace("_", " ").capitalize()
        sections.append(f"## {title}")
        if fig is None:
            sections.append("Skipped (see the run's output).")
            continue
        plot_name = f"{IMAGES_DIR}/{name}_{kind}.png"
        (out_dir / IMAGES_DIR).mkdir(exist_ok=True)
        fig.savefig(out_dir / plot_name, dpi=150, bbox_inches="tight")
        sections.append(f"![{title}]({plot_name})")
    report_path.write_text("\n\n".join(sections) + "\n")
    results.write_scores(
        version,
        kind,
        scores,
        {
            "generated": f"{generated:%Y-%m-%d %H:%M}",
            "watershed": model_config.TARGET_WATERSHED,
            "train_windows": [
                [f"{pd.Timestamp(t):%Y-%m-%d}" for t in w] for w in model_config.TRAIN_WINDOWS
            ],
            "scored_windows": [
                [f"{pd.Timestamp(t):%Y-%m-%d}" for t in w] for w in scored_windows
            ],
            "sampler": stats,
            "tail": {w: t.to_dict("records") for w, t in tail_tables.items()},
            "paths": {k: t.to_dict("records") for k, t in paths.items()},
        },
    )
    print(f"Saved report to {report_path}")
    return report_path


def main(
    model_name: str,
    use_prior_predictive: bool = False,
    test: bool = False,
    assume_downloaded: bool = True,
    quick: bool = False,
):
    """Fit the model on the training window, write a report to results/<version>/ and rebuild
    the results index.

    Posterior (default): fit on the training windows, then predict the validation windows from
    the fit without refitting; scores and plots use the validation windows (validation.md).
    test=True scores the held-out test windows instead (test.md); run it only for final models.
    Prior predictive (use_prior_predictive=True): sample the priors alone; scores and plots use
    the training window (report_prior.md), since there is no fit to validate.
    """
    model = PrecipitationForecastModel.from_version(model_name)
    if quick:
        # v1: exact for models with no pooling across leads. v2: a smaller block.
        model.restrict_quick()
        model.is_quick = True
    if report_basin.uses_basin_report(model.model_dir().name):
        if use_prior_predictive or quick or test:
            raise NotImplementedError("The basin version only has the validation workflow")
        report_basin.run()
        return
    if report_v3.uses_v3_report(model.model_dir().name):
        if use_prior_predictive:
            raise NotImplementedError("v3 runs have no prior predictive workflow yet")
        kind = "test" if test else "quick" if quick else "validation"
        windows = model_config.TEST_WINDOWS if test else model_config.VALIDATION_WINDOWS
        report_v3.run(model, kind, windows)
        return
    t_start = time.perf_counter()
    timings = {}
    X_train, y_train = model.load_data(assume_downloaded=assume_downloaded)
    t = time.perf_counter()
    if use_prior_predictive:
        fit, pred = model.run_prior_predictive(X_train, y_train, seed=model_config.SEED)
        timings["fit"] = time.perf_counter() - t
        X, y, kind = X_train, y_train, "prior"
        scored_windows = model_config.TRAIN_WINDOWS
    else:
        fit, pred_train = model.run_posterior_predictive(
            X_train, y_train, seed=model_config.SEED
        )
        # Fit includes any starting-value search, sampling and the in-sample predictive draws.
        timings["fit"] = time.perf_counter() - t
        kind = "test" if test else "quick" if quick else "validation"
        scored_windows = (
            model_config.TEST_WINDOWS if test else model_config.VALIDATION_WINDOWS
        )
        X, y = model.load_data(scored_windows, assume_downloaded=assume_downloaded)
        t = time.perf_counter()
        pred = model.predict(fit, X_train, X, y, seed=model_config.SEED)
        timings["predict"] = time.perf_counter() - t

    fit_diagnostics = run_fit_diagnostics(
        fit, model.stan_model().src_info()["parameters"]
    )

    def forecasts(pred, X):
        # All three on exactly the forecasts the model predicted.
        return {
            "Model": model_forecast(pred),
            "Raw HRRR": baseline_forecast(match_baseline(X, pred)),
            "Climatology": climatology_forecast(y_train, pred),
        }

    scored = forecasts(pred, X)
    by_cell = report_v2.uses_v2_report(model.model_dir().name)
    scores = {
        "model": _score_ensemble(scored["Model"], y, by_cell=by_cell),
        "hrrr": _score_ensemble(scored["Raw HRRR"], y, by_cell=by_cell),
        "climatology": _score_ensemble(scored["Climatology"], y, by_cell=by_cell),
    }
    if by_cell and kind != "prior":
        del scored
        # Same fit, new predictive draws: is the largest draw stable or luck?
        t = time.perf_counter()
        pred_seed2 = model.predict(fit, X_train, X, y, seed=report_v1.SECOND_SEED)
        timings["seed_check"] = time.perf_counter() - t
        timings["total"] = time.perf_counter() - t_start
        report_v2.save_run(
            model, fit, fit_diagnostics, scores, kind, scored_windows, sampler_stats(fit, timings),
            pred, pred_seed2, pred_train, X, y, X_train, y_train,
        )
        report_v2.write_report(model.model_dir().name, kind)
        results.build_index()
        return
    if report_v1.uses_v1_report(model.model_dir().name) and kind != "prior":
        del scored
        _run_v1_report(model, fit, fit_diagnostics, scores, pred, pred_train, X, y, X_train, y_train,
                       kind, scored_windows, timings, t_start)
        results.build_index()
        return

    count_windows = {f"{kind.capitalize()} window": (scored, y)}
    if kind != "prior":
        # In-sample counts too: overprediction there as well points at the model's shape, not
        # at a difference between years.
        count_windows["Training window (in-sample)"] = (
            forecasts(pred_train, X_train),
            y_train,
        )

    figures = {
        "focal_cell_predictions": plot_focal_cell_predictions(pred, X, y),
        "reliability": plot_reliability(pred, match_baseline(X, pred), y),
        "exceedance_calibration": plot_exceedance_calibration(
            pred, match_baseline(X, pred), y
        ),
        "heavy_rain_counts": plot_heavy_rain_counts(count_windows),
    }
    if (example := plot_example_paths(pred, y)) is not None:
        figures["example_paths"] = example
    if kind != "prior":
        params = model.stan_model().src_info()["parameters"]
        figures["parameter_posteriors"] = plot_parameter_posteriors(fit, params)
        lead_hours = (pred.lead_time.values / np.timedelta64(1, "h")).astype(int)
        if len(lead_hours) > 1:
            figures["parameters_by_lead"] = plot_parameters_by_lead(
                fit, params, lead_hours
            )
    tail_tables = {f"{kind.capitalize()} window": tail_table(pred, y)}
    if kind != "prior":
        tail_tables["Training window (in-sample)"] = tail_table(pred_train, y_train)
    timings["total"] = time.perf_counter() - t_start
    save_report(
        model, fit_diagnostics, scores, figures, kind, scored_windows,
        sampler_stats(fit, timings), tail_tables, path_tables(pred, X, y),
    )
    results.build_index()


def _run_v1_report(model, fit, fit_diagnostics, scores, pred, pred_train, X, y, X_train, y_train,
                   kind, scored_windows, timings, t_start):
    """The v1 layout (report_v1): fewer plots, extremes on a second seed, thinned draws saved."""
    obs_max = float(scores["model"].set_index("scale").loc["domain", "obs_max_mm"])
    threshold = 2 * obs_max
    extremes = {"threshold_mm": threshold, "by_lead": report_v1.lead_extremes(pred, y, threshold)}
    lags = report_v1.lag_correlations(pred, y)
    out_dir = results.version_dir(model.model_dir().name)
    out_dir.mkdir(parents=True, exist_ok=True)
    report_v1.save_draws(pred, X, y, out_dir / f"draws_{kind}.npz", model_config.SEED)
    figures = {
        "reliability": plot_reliability(pred, match_baseline(X, pred), y),
        "exceedance_calibration": plot_exceedance_calibration(pred, match_baseline(X, pred), y),
        "example_paths": plot_example_paths(pred, y),
    }
    tail_tables = {
        f"{kind.capitalize()} window": tail_table(pred, y),
        "Training window (in-sample)": tail_table(pred_train, y_train),
    }
    paths = path_tables(pred, X, y)
    lead_hours = [int(h) for h in pred.lead_time.values / np.timedelta64(1, "h")]
    # Same fit, new predictive draws: is the largest draw stable or luck?
    t = time.perf_counter()
    pred2 = model.predict(fit, X_train, X, y, seed=report_v1.SECOND_SEED)
    extremes["second_seed"] = {
        "seed": report_v1.SECOND_SEED,
        "by_lead": report_v1.lead_extremes(pred2, y, threshold),
    }
    del pred2
    timings["seed_check"] = time.perf_counter() - t
    timings["total"] = time.perf_counter() - t_start
    report_v1.save_report(
        model, fit, fit_diagnostics, scores, figures, kind, scored_windows,
        sampler_stats(fit, timings), tail_tables, paths, extremes, lags, lead_hours,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Run the Bayesian workflow on the provided model"
    )
    parser.add_argument(
        "--model",
        "-m",
        type=str,
        default=None,
        help="Model directory under models/ to run through the Bayesian workflow (e.g. v0.0)",
    )
    parser.add_argument(
        "--index-only",
        action="store_true",
        help="Only rebuild results/README.md, the comparison pages and the README table",
    )
    parser.add_argument(
        "--use-prior-predictive",
        "-p",
        action="store_true",
        help="Run the prior predictive workflow instead of the posterior predictive workflow",
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Score the held-out test windows instead of validation (final models only)",
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download any data missing from the cache for the windows used first",
    )
    parser.add_argument(
        "--report-only",
        action="store_true",
        help="Rebuild a v2 version's report from its saved files without refitting (with --test "
        "for the test report)",
    )
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Fit only model_config.QUICK_LEAD_TIMES (v1) or a QUICK_BLOCK_CELLS block (v2) and "
        "score validation (quick.md, kept off the leaderboard)",
    )
    args = parser.parse_args()
    if args.quick and (args.test or args.use_prior_predictive):
        parser.error("--quick only applies to the validation run")
    if args.index_only:
        results.build_index()
        raise SystemExit
    if args.model is None:
        parser.error("--model is required unless --index-only is given")
    if args.report_only and report_basin.uses_basin_report(args.model):
        if args.test:
            parser.error("The basin version has no test report")
        report_basin.write_report()
        raise SystemExit
    if args.report_only and report_v3.uses_v3_report(args.model):
        report_v3.write_report(args.model, "test" if args.test else "validation")
        raise SystemExit
    if args.report_only:
        if not report_v2.uses_v2_report(args.model):
            parser.error("--report-only applies to v2 and v3 versions, which save what their report needs")
        report_v2.write_report(args.model, "test" if args.test else "validation")
        results.build_index()
        raise SystemExit
    main(
        args.model,
        use_prior_predictive=args.use_prior_predictive,
        test=args.test,
        assume_downloaded=not args.download,
        quick=args.quick,
    )
