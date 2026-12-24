"""v3 runs (all cells at all lead times): fit each lead on its own, then make, score and save the
predictive draws one lead at a time, so only one lead's draws are ever in memory.

Saves to results/<version>/: by_lead_<kind>.json (scores, fit health and timings by lead), thinned
draws per lead (draws_<kind>_lead<h>.npz, plus _train), the fits (fit/ or fit_quick/, one folder
per lead) and the <kind>.md report. write_report rebuilds the report from those files alone, with
the same sections, leads and axes for every v3 version (harness --report-only).
"""

import json
import os
import re
import warnings
import time
import textwrap
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cmdstanpy
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import model_config
import report_v1
import report_v2
import results
from report_v2 import _crps, _crps_members, _end_labels, _range_frame, _slim_bar
from models.base_model import PrecipitationForecastModel

SCORE_KEYS = ["brier", "crps_mm", "heavy_crps_mm"]


def uses_v3_report(version: str) -> bool:
    return results.group_of(version) == "v3"


def heavy_ratio(pred, y) -> float:
    """Mean number of hours above the heavy-rain threshold per draw over the observed number."""
    import model_harness as mh

    heavy = model_config.HEAVY_RAIN_THRESHOLD_MM
    f, o, valid = mh._pair_with_observations(mh.model_forecast(pred), y)
    observed = float((o > heavy).where(valid).sum())
    drawn = (f > heavy).where(valid).sum([d for d in f.dims if d != mh.MEMBER_DIM]).mean()
    return float(drawn) / observed if observed else float("nan")


def _max_summary(pred) -> dict:
    import model_harness as mh

    member_max = mh.model_forecast(pred).max([d for d in ("init_time", "lead_time", "y", "x")])
    return {"fcst_max_mm": float(member_max.median()), "fcst_largest_mm": float(member_max.max())}


def _score_lead(pred, Xh, y, y_train) -> dict:
    """Block and focal-cell scores of one lead for the model, raw HRRR and climatology."""
    import model_harness as mh

    forecasts = {
        "model": mh.model_forecast(pred),
        "hrrr": mh.baseline_forecast(mh.match_baseline(Xh, pred)),
        "climatology": mh.climatology_forecast(y_train, pred),
    }
    out = {}
    for who, f in forecasts.items():
        block = mh._score_ensemble(f, y, by_cell=True)
        focal = mh._score_ensemble(PrecipitationForecastModel.filter_focal_cell(f), y)
        out[who] = {
            "block": block[block.scale == "domain"].iloc[0].drop(["scale"], errors="ignore").to_dict(),
            "focal": focal[focal.scale == "domain"].iloc[0].drop(["scale"], errors="ignore").to_dict(),
            "cell": block[block.scale == "cell"][["y", "x", *SCORE_KEYS]].to_dict("records"),
        }
    return out


def _fit_health(fit, summary, seconds) -> dict:
    return {
        "max_rhat": float(summary["R_hat"].max()),
        "min_ess_bulk": float(summary["ESS_bulk"].min()),
        "min_ess_tail": float(summary["ESS_tail"].min()),
        "divergences": int(fit.divergences.sum()),
        "treedepth_hits": int(fit.max_treedepths.sum()),
        "leapfrog_per_draw": float(fit.draws_pd()["n_leapfrog__"].mean()),
        "fit_min": seconds / 60,
    }


# Every lead is scored on the same number of draws (4 chains x 500)
DRAWS_PER_CHAIN = 500


def _thinned(csvs, lead_dir) -> list:
    """The chains' CSVs cut to DRAWS_PER_CHAIN draws each, keeping every k-th draw so the subset
    spans the whole run. Leads fitted with more draws (leads 1-6 of the first v3.0 full fit)
    get thinned copies in thinned/; the originals are kept."""
    lines = [Path(c).read_text().splitlines() for c in csvs]
    n = sum(not l.startswith("#") for l in lines[0]) - 1
    if n <= DRAWS_PER_CHAIN:
        return [str(c) for c in csvs]
    k = n // DRAWS_PER_CHAIN
    out_dir = lead_dir / "thinned"
    out_dir.mkdir(exist_ok=True)
    out = []
    for c, ls in zip(csvs, lines):
        rows, i = [], 0
        for l in ls:
            if l.startswith("#"):
                rows.append(l.replace(f"num_samples = {n}", f"num_samples = {DRAWS_PER_CHAIN}"))
            elif i == 0:
                rows.append(l)  # header
                i = 1
            else:
                if (i - 1) % k == k - 1 and (i - 1) // k < DRAWS_PER_CHAIN:
                    rows.append(l)
                i += 1
        path = out_dir / Path(c).name
        path.write_text("\n".join(rows) + "\n")
        out.append(str(path))
    return out


def run(model, kind: str, scored_windows, **sample_kwargs) -> dict:
    import model_harness as mh

    version = model.model_dir().name
    out_dir = results.version_dir(version)
    out_dir.mkdir(parents=True, exist_ok=True)
    fit_root = out_dir / ("fit_quick" if kind == "quick" else "fit")
    # A version that only changes how draws are made reuses an earlier version's fits
    source = None if kind == "quick" else getattr(model, "fits_from", None)
    if source:
        fit_root = results.version_dir(source) / "fit"
        missing = [h for h in model.lead_hours if not (fit_root / f"lead{h}" / "seconds.json").exists()]
        if missing:
            raise FileNotFoundError(f"{version} reuses {source}'s fits, but leads {missing} are missing")
    t0 = time.perf_counter()
    X_train, y_train = model.load_data()
    X_train = model.select_forecasts(X_train)
    X, y = model.load_data(scored_windows)
    X = model.select_forecasts(X)
    t_data = time.perf_counter() - t0
    print(f"Data ready in {t_data / 60:.1f} min", flush=True)

    # One lead at a time, 4 chains: more at once oversubscribes the 8 physical cores and runs
    # far slower. V3_THREADS sets threads per chain (1 is the light, safe load).
    leads = list(model.lead_hours)
    at_once = 1
    threads = int(os.environ.get("V3_THREADS", 1))
    sample_kwargs.setdefault("iter_sampling", DRAWS_PER_CHAIN)

    def fit_one(h):
        lead_dir = fit_root / f"lead{h}"
        done = lead_dir / "seconds.json"
        # Reuse a lead finished before an interruption
        if done.exists():
            csvs = sorted(lead_dir.glob("*_[0-9].csv"))
            print(f"Lead {h} h reusing saved fit", flush=True)
            return cmdstanpy.from_csv(_thinned(csvs, lead_dir)), json.loads(done.read_text())["seconds"]
        _, _, data = model.lead_inputs(X_train, X_train, y_train, h)
        fit, seconds = model.fit_lead(data, h, lead_dir, threads, **sample_kwargs)
        done.write_text(json.dumps({"seconds": seconds}))
        print(f"Lead {h} h fitted in {seconds / 60:.1f} min", flush=True)
        return fit, seconds

    with ThreadPoolExecutor(at_once) as pool:
        fitted = dict(zip(leads, pool.map(fit_one, leads)))
    # Sum of the leads' own fit times, so leads reused from an earlier run still count
    t_fit = sum(seconds for _, seconds in fitted.values())

    dependence = None
    if hasattr(model, "fit_dependence_by_lead"):
        t = time.perf_counter()
        dependence = model.fit_dependence_by_lead(
            ((h, model._params(fitted[h][0]), model.lead_inputs(X_train, X_train, y_train, h)[2])
             for h in leads), np.random.default_rng(model_config.SEED))
        print(f"Dependence fitted in {(time.perf_counter() - t) / 60:.1f} min", flush=True)

    def simulate(stream, params, data, seed):
        # Each stream's draws carry on from its previous lead when the model links leads
        model.stream = stream
        return model.simulate(params, data, np.random.default_rng(seed))

    names = model.stan_model().src_info()["parameters"]
    by_lead = []
    for h in leads:
        fit, seconds = fitted[h]
        summary = mh._parameter_summary(fit, names)
        params = model._params(fit)

        Xh_t, flat_t, data_t = model.lead_inputs(X_train, X_train, y_train, h)
        pred_train = model.unflatten(
            simulate("train", params, data_t, model_config.SEED + h), flat_t, Xh_t)
        train_ratio = heavy_ratio(pred_train, y_train)
        report_v1.save_draws(pred_train, Xh_t, y_train, out_dir / f"draws_{kind}_train_lead{h}.npz",
                             model_config.SEED)
        del pred_train

        Xh, flat, data = model.lead_inputs(X, X_train, y, h)
        pred = model.unflatten(
            simulate("scored", params, data, model_config.SEED + h), flat, Xh)
        scores = _score_lead(pred, Xh, y, y_train)
        record = {
            "lead_time_h": h,
            "fit_health": _fit_health(fit, summary, seconds),
            "heavy_ratio": {"scored": heavy_ratio(pred, y), "train": train_ratio},
            "scores": scores,
        }
        report_v1.save_draws(pred, Xh, y, out_dir / f"draws_{kind}_lead{h}.npz", model_config.SEED)
        del pred
        # Same fit, new predictive draws: is the largest draw stable or luck?
        pred2 = model.unflatten(
            simulate("second seed", params, data, report_v1.SECOND_SEED + h), flat, Xh)
        record["second_seed"] = _max_summary(pred2)
        del pred2
        if not source:
            summary.to_csv(fit_root / f"lead{h}" / "summary.csv")
        by_lead.append(record)
        print(f"Lead {h} h scored", flush=True)

    meta = {
        "version": version,
        "kind": kind,
        "generated": f"{pd.Timestamp.now():%Y-%m-%d %H:%M}",
        "block_side": int(model.block_cells),
        "scored_windows": [[f"{pd.Timestamp(t):%Y-%m-%d}" for t in w] for w in scored_windows],
        "timings_min": {"data": t_data / 60, "fit": t_fit / 60,
                        "total": (time.perf_counter() - t0) / 60},
        "fits_from": source,
        "dependence": dependence,
        "by_lead": by_lead,
    }
    # Not scores_<kind>.json, so the v0-v2 results index doesn't pick it up
    (out_dir / f"by_lead_{kind}.json").write_text(json.dumps(meta, indent=2, default=float) + "\n")
    (out_dir / f"{kind}.md").write_text(markdown(meta))
    try:
        write_report(version, kind)
    except Exception as e:  # the fits and scores are saved, so a broken report never costs a refit
        print(f"Full report failed, kept the plain table: {e!r}", flush=True)
    return meta


def lead_table(meta: dict) -> pd.DataFrame:
    rows = []
    for r in meta["by_lead"]:
        s, fh = r["scores"], r["fit_health"]
        rows.append({
            "lead (h)": r["lead_time_h"],
            "block Brier": s["model"]["block"]["brier"],
            "HRRR Brier": s["hrrr"]["block"]["brier"],
            "block CRPS": s["model"]["block"]["crps_mm"],
            "HRRR CRPS": s["hrrr"]["block"]["crps_mm"],
            "clim CRPS": s["climatology"]["block"]["crps_mm"],
            "focal CRPS": s["model"]["focal"]["crps_mm"],
            "heavy CRPS": s["model"]["block"]["heavy_crps_mm"],
            "heavy ratio": r["heavy_ratio"]["scored"],
            "heavy ratio (train)": r["heavy_ratio"]["train"],
            "typical max": s["model"]["block"]["fcst_max_mm"],
            "obs max": s["model"]["block"]["obs_max_mm"],
            "R-hat": fh["max_rhat"],
            "min ESS": min(fh["min_ess_bulk"], fh["min_ess_tail"]),
            "div": fh["divergences"],
            "leapfrog": fh["leapfrog_per_draw"],
            "fit min": fh["fit_min"],
        })
    return pd.DataFrame(rows)


def markdown(meta: dict) -> str:
    import model_harness as mh

    table = lead_table(meta)
    t = meta["timings_min"]
    return (
        f"# {meta['version']} ({meta['kind']})\n\n"
        f"{meta['block_side']} x {meta['block_side']} block, generated {meta['generated']}. "
        f"Fits {t['fit']:.1f} min summed over leads (some may come from an earlier run). "
        f"This run took {t['total']:.1f} min, {t['data']:.1f} min of it loading data.\n\n"
        + mh._markdown_table(table) + "\n"
    )


# Report, written from the saved files alone (by_lead_<kind>.json, the draws and the fits), so it
# can be rebuilt without refitting. Every v3 version gets the same sections, leads and axes. The
# layout follows scratch/report_spec.md.

SHOW_LEADS = [1, 6, 12, 18]
# Reference models that already link draws, across cells (v2.8, 12 h only) and across leads (v1.8)
SPACE_REF, TIME_REF = "v2.8", "v1.8"
# Leads of the previous version above this R-hat are drawn hollow and left out of comparisons
CONVERGED_RHAT = 1.05
RULE_RHAT, RULE_ESS = 1.01, 400
WET = model_config.RAIN_THRESHOLD_MM
HEAVY = model_config.HEAVY_RAIN_THRESHOLD_MM
CELL_KM = report_v2.CELL_KM
INK, NEW_COLOR, OLD_COLOR = report_v2.INK, report_v2.NEW_COLOR, report_v2.OLD_COLOR
HRRR_COLOR = report_v1.HRRR_COLOR
REF_COLOR = "#b0b0b0"
CLIM_COLOR = "#f2a600"
FAIL_COLOR = "#d6336c"
STYLE = report_v2.STYLE
THRESHOLDS = [WET, 1.0, 5.0, 10.0]
PROB_EDGES = np.array([0, 0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0001])
MIN_BIN = 30
SKILL_YLIM = (-0.8, 0.6)
HRRR_SKILL_YLIM = (-0.2, 0.8)
LAGS = [1, 2, 3, 6]
SPELLS = np.arange(1, 11)
EXCEED = np.geomspace(1, 50, 40)
PIT_BINS = 10
# Draws used for the persistence section, which loads every lead at once
TIME_DRAWS = 50
# Lead ranges summed for the multi-hour totals
TOTALS_H = [(1, 3), (1, 6), (7, 12), (13, 18)]
# Bump when what the stats cache holds changes
STATS_VERSION = 5
FEATURE_LABELS = {
    "hrrr_near_rain_distance": "distance to HRRR rain", "storm_size": "storm size",
    "storm_intensity": "storm intensity", "storm_kernel": "30 km total",
}
# Square windows for area means, in km. Only scales that fit inside the domain are scored, and
# AREA_REF is the one the summary and coverage tables use.
AREA_SCALES_KM = [3, 15, 45, 135]
AREA_REF_KM = 15
# Variogram score pairs, per pair and within this distance, so domains of any size compare
VARIO_MAX_KM = 30
# Window for storm size, rain anywhere and the wettest hour, and the farthest correlation distance
WINDOW_KM = 15
CORR_MAX_KM = 30
# Per-cell maps drop their value labels past this many cells a side
LABEL_MAX_SIDE = 10
CLIM, HRRR, OBS = "climatology", "raw HRRR", "observed"
OBS_FOCAL = "observed, focal cell"


def _previous(version: str, kind: str) -> str | None:
    """The latest earlier v3 version with saved results of this kind."""
    key = results._version_key
    found = [p.name for p in results.RESULTS_DIR.glob("v3.*")
             if (p / f"by_lead_{kind}.json").exists() and key(p.name) < key(version)]
    return max(found, key=key) if found else None


def _day_index(times):
    """The forecast's start day, for resampling whole days (shared by every lead)."""
    return np.unique(times.astype("datetime64[D]"), return_inverse=True)[1]


def _corr_by_distance(a, side, wet=False):
    """Correlation between cells by distance out to CORR_MAX_KM, of log1p amounts or of wet/dry,
    over hours with rain in the domain. a is (time, cell)."""
    iu = np.triu_indices(side * side, 1)
    dist = np.round(report_v2._distances(side)[iu], 2)
    near = dist <= CORR_MAX_KM
    iu, dist = (iu[0][near], iu[1][near]), dist[near]
    ds = np.unique(dist)
    a = a[(a >= WET).any(1)]
    x = (a >= WET).astype(float) if wet else np.log1p(a)
    with np.errstate(invalid="ignore", divide="ignore"):
        c = np.corrcoef(x.T)[iu]
    return ds, np.array([np.nanmean(c[dist == d]) for d in ds])


def _decorr(ds, c, level=0.5):
    """Distance where the correlation first falls to level, by straight lines between distances.
    0 if it starts below, inf if it never gets there."""
    below = np.nonzero(c < level)[0]
    if not len(below):
        return np.inf
    i = below[0]
    if i == 0:
        return 0.0
    return float(ds[i - 1] + (c[i - 1] - level) / (c[i - 1] - c[i]) * (ds[i] - ds[i - 1]))


def _storm_counts(a, side, w):
    """Hours with at least k of a w x w window's cells wet and heavy, for k = 1..w*w, averaged over
    every placement of the window. a is (..., time, cell)."""
    k = np.arange(1, w * w + 1)
    out = {}
    for name, ev in (("wet", a >= WET), ("heavy", a > HEAVY)):
        c = np.rint(_window_means(ev.astype(np.float32), side, w) * w * w)
        n = np.stack([(c >= i).sum(-2) for i in k], -1).astype(float).mean(-2)
        out[name] = n.reshape(-1, len(k)).mean(0)
    return k, out


def _wet_areas(a, side):
    """Areas (km²) of the connected wet regions, side by side cells joined, each hour on its own.
    a is (time, cell)."""
    from scipy import ndimage

    st = np.zeros((3, 3, 3), bool)
    st[1] = ndimage.generate_binary_structure(2, 1)
    lab, _ = ndimage.label((a >= WET).reshape(-1, side, side), st)
    return np.bincount(lab.ravel())[1:] * CELL_KM ** 2


def _window_max(a, side, w):
    """The season's wettest cell-hour in each placement of a w x w window. a is (..., time, cell)."""
    from numpy.lib.stride_tricks import sliding_window_view

    g = a.max(-2).reshape(*a.shape[:-2], side, side)
    return sliding_window_view(g, (w, w), axis=(-2, -1)).max((-2, -1)).reshape(*a.shape[:-2], -1)


def _vario(ens, obs, w, p=0.5, chunk=128):
    """Variogram score per hour, averaged over the pairs with weight above 0. ens is (member,
    time, cell), or (member, cell) for a fixed ensemble such as climatology; obs is (time, cell)."""
    iu = np.triu_indices(obs.shape[1], 1)
    keep = w[iu] > 0
    iu = (iu[0][keep], iu[1][keep])
    wp = w[iu]
    vo = np.abs(obs[:, iu[0]] - obs[:, iu[1]]) ** p
    if ens.ndim == 2:
        ve = (np.abs(ens[:, iu[0]] - ens[:, iu[1]]) ** p).mean(0)
        return ((vo - ve) ** 2 * wp).sum(1) / len(wp)
    out = np.empty(len(obs))
    for s in range(0, len(obs), chunk):
        e = ens[:, s:s + chunk]
        ve = (np.abs(e[..., iu[0]] - e[..., iu[1]]) ** p).mean(0)
        out[s:s + chunk] = ((vo[s:s + chunk] - ve) ** 2 * wp).sum(1)
    return out / len(wp)


def _scales(side):
    """(km, cells across) for each AREA_SCALES_KM window that fits in a side x side domain."""
    out = []
    for km in AREA_SCALES_KM:
        w = int(round(km / CELL_KM))
        if w * CELL_KM == km and w <= side:
            out.append((km, w))
    return out


def _window_means(a, side, w):
    """Means over every w x w window that fits inside a side x side domain. a is (..., cell) with
    cells row-major; returns (..., placement)."""
    if w == 1:
        return a
    g = a.reshape(*a.shape[:-1], side, side).astype(np.float64)
    c = np.zeros((*g.shape[:-2], side + 1, side + 1))
    c[..., 1:, 1:] = g.cumsum(-2).cumsum(-1)
    t = c[..., w:, w:] - c[..., :-w, w:] - c[..., w:, :-w] + c[..., :-w, :-w]
    return (t / (w * w)).reshape(*a.shape[:-1], -1)


def _exceed(values):
    """Share of wet values above each amount in EXCEED."""
    v = np.sort(values[values >= WET])
    return 1 - np.searchsorted(v, EXCEED, side="right") / max(len(v), 1)


def _coverage(lo, hi, obs, area_lo, area_hi, area_obs):
    """Share of observations inside, below and above the 90% range, for single cells and for the
    AREA_REF window means."""
    out = {}
    for name, o, a, b in (("cell", obs, lo, hi), ("area", area_obs, area_lo, area_hi)):
        out[name] = {"in": ((o >= a) & (o <= b)).mean(), "below": (o < a).mean(), "above": (o > b).mean()}
    return out


def _skill_boot(score, clim, day, rng):
    """Skill against climatology from per-hour scores, with a 90% interval resampling whole days."""
    r, (lo, hi) = report_v2._boot_ratio(score, clim, day, rng)
    return 1 - r, (1 - hi, 1 - lo)


def _path_stats(a):
    """Persistence along each run's lead path. a is (time, lead, cell) with leads 1..L in order,
    NaN where missing. Returns lag correlations, the chance of a wet hour after a wet hour at each
    lead, the share of wet spells at least SPELLS long, the lag-1 correlation from each lead to the
    next, and the share of each lead's wet hours that sit in a spell of 3 h or more."""
    L = a.shape[1]
    lag = {}
    for k in LAGS:
        x, y = np.log1p(a[:, :-k]).ravel(), np.log1p(a[:, k:]).ravel()
        ok = ~np.isnan(x) & ~np.isnan(y)
        lag[k] = np.corrcoef(x[ok], y[ok])[0, 1] if ok.sum() > 2 and L > k else np.nan
    lag1 = np.full(L - 1, np.nan)
    for i in range(L - 1):
        x, y = np.log1p(a[:, i]).ravel(), np.log1p(a[:, i + 1]).ravel()
        ok = ~np.isnan(x) & ~np.isnan(y)
        if ok.sum() > 2 and x[ok].std() > 0 and y[ok].std() > 0:
            lag1[i] = np.corrcoef(x[ok], y[ok])[0, 1]
    wet = a >= WET
    avail = ~np.isnan(a).all((0, 2))
    with np.errstate(invalid="ignore", divide="ignore"):
        both = (wet[:, :-1] & wet[:, 1:]).sum((0, 2))
        after = both / wet[:, :-1].sum((0, 2))
    # Leads without a fit give NaN, not zero
    after[~(avail[:-1] & avail[1:])] = np.nan
    # Spells along the path, at every start and cell
    w = np.moveaxis(wet, 1, -1).reshape(-1, L)
    d = np.diff(np.pad(w.astype(int), ((0, 0), (1, 1))), axis=1)
    rs, s = np.where(d == 1)
    re, e = np.where(d == -1)
    lengths = e - s
    spells = np.array([(lengths >= x).mean() for x in SPELLS]) if len(lengths) else np.full(len(SPELLS), np.nan)
    long = lengths >= 3
    delta = np.zeros((len(w), L + 1), int)
    np.add.at(delta, (rs[long], s[long]), 1)
    np.add.at(delta, (re[long], e[long]), -1)
    in3 = np.cumsum(delta, 1)[:, :L] > 0
    with np.errstate(invalid="ignore", divide="ignore"):
        share3 = (in3 & w).sum(0) / w.sum(0)
    share3[~avail] = np.nan
    return {"lag": lag, "after": after, "spells": spells, "lag1": lag1, "share3": share3}


def _mean_stats(stats):
    """Average _path_stats over draws."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return {"lag": {k: np.nanmean([s["lag"][k] for s in stats]) for k in LAGS},
                **{key: np.nanmean([s[key] for s in stats], 0) for key in ("after", "spells", "lag1", "share3")}}


def _at_lead(ps, key, h):
    """A per-lead path stat at lead h. lag1 at the last lead is the pair before it."""
    x = ps[key]
    i = min(h - 1, len(x) - 1)
    return x[i]


def _square(name, color):
    return f"$\\color{{{color}}}{{\\blacksquare}}$ {name}"


def _fail(text):
    return f"$\\color{{{FAIL_COLOR}}}{{\\textsf{{\\textbf{{{text}}}}}}}$"


def _ratio(a, b, fmt="{:.2f}"):
    if a is None or b is None or not np.isfinite(a) or not np.isfinite(b) or b == 0:
        return ""
    return fmt.format(a / b)


def _words(xs):
    """1, 2 and 3"""
    xs = [str(x) for x in xs]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _details(summary, *parts):
    return "\n\n".join([f"<details><summary>{summary}</summary>", *parts, "</details>"])


def _f(x, fmt="{:.2f}"):
    return "" if x is None or not np.isfinite(x) else fmt.format(x)


class _V3Report:
    def __init__(self, version, kind):
        self.version, self.kind = version, kind
        self.out_dir = results.version_dir(version)
        self.meta = {version: json.loads((self.out_dir / f"by_lead_{kind}.json").read_text())}
        self.old = _previous(version, kind)
        self.versions = [version]
        if self.old:
            self.versions.insert(0, self.old)
            self.meta[self.old] = json.loads(
                (results.version_dir(self.old) / f"by_lead_{kind}.json").read_text())
        self.rec = {v: {r["lead_time_h"]: r for r in m["by_lead"]} for v, m in self.meta.items()}
        self.leads = sorted(self.rec[version])
        self.show = [h for h in SHOW_LEADS if h in self.leads]
        self.side = self.meta[version]["block_side"]
        self.n = self.side**2
        self.focal = self.n // 2
        self.season = self.meta[version]["scored_windows"][0][0][:4]
        self.colors = {version: NEW_COLOR, self.old: OLD_COLOR, SPACE_REF: REF_COLOR, TIME_REF: REF_COLOR,
                       OBS: INK, OBS_FOCAL: INK, HRRR: HRRR_COLOR, CLIM: CLIM_COLOR}
        self.rng = np.random.default_rng(model_config.SEED)
        dist = report_v2._distances(self.side)
        self.w = np.where((dist > 0) & (dist <= VARIO_MAX_KM), CELL_KM / np.where(dist > 0, dist, 1), 0)
        self.scales = _scales(self.side)
        self.ref_w = dict(self.scales)[AREA_REF_KM]
        self.win = int(round(WINDOW_KM / CELL_KM))
        self._draws, self._stats = {}, {}
        self._cache_path = self.out_dir / f"report_stats_{kind}.pkl"
        self._cache = {}
        if self._cache_path.exists():
            try:
                self._cache = pd.read_pickle(self._cache_path)
            except Exception:
                self._cache = {}

    # Data

    def converged(self, v, h):
        r = self.rec[v].get(h)
        return r is not None and r["fit_health"]["max_rhat"] <= CONVERGED_RHAT

    def has(self, v, h):
        return h in self.rec.get(v, {})

    def usable(self, v, h):
        return v is not None and self.has(v, h) and self.converged(v, h)

    def draws_path(self, v, h):
        return results.version_dir(v) / (f"draws_{self.kind}_lead{h}.npz" if h else f"draws_{self.kind}.npz")

    def draws(self, v, h, keep=False):
        if (v, h) in self._draws:
            return self._draws[(v, h)]
        d = report_v2._load_draws(self.draws_path(v, h))
        ok = ~np.isnan(d["obs"]).any(1) & ~np.isnan(d["draws"][0]).any(1)
        d = {"draws": d["draws"][:, ok], "obs": d["obs"][ok], "hrrr": d["hrrr"][ok], "time": d["time"][ok]}
        if keep:
            self._draws[(v, h)] = d
        return d

    def train_obs(self, h):
        """Training observations as (time, cell), hours with every cell observed."""
        o = np.load(self.out_dir / f"draws_{self.kind}_train_lead{h}.npz")["observed"]
        o = o[:, 0].reshape(o.shape[0], -1)
        return o[~np.isnan(o).any(1)]

    def cached(self, key, src, fn):
        """fn() cached in memory and on disk, redone when src (a draws file) changes."""
        if key in self._stats:
            return self._stats[key]
        stamp = (STATS_VERSION, src.stat().st_mtime)
        hit = self._cache.get(key)
        if hit is not None and hit[0] == stamp:
            out = hit[1]
        else:
            out = fn()
            self._cache[key] = (stamp, out)
            pd.to_pickle(self._cache, self._cache_path)
        self._stats[key] = out
        return out

    def model_stats(self, v, h, d=None):
        """Scores and structure of a version's draws at one lead. Leads in SHOW_LEADS (and the
        12 h reference) get the full set, other leads only what the by-lead figures need."""
        full = h in SHOW_LEADS
        src = self.draws_path(v, 0 if v == SPACE_REF else h)

        def make():
            dd = d or self.draws(v, 0 if v == SPACE_REF else h)
            x, obs = dd["draws"], dd["obs"]
            wet = obs >= WET
            out = {
                "day": _day_index(dd["time"]),
                "date": dd["time"].astype("datetime64[D]"),
                "crps": _crps(x, obs).sum(1),
                "brier": (((x >= WET).mean(0) - wet) ** 2).sum(1),
                "heavy": _crps(np.maximum(x, HEAVY), np.maximum(obs, HEAVY)).sum(1),
                "heavy_num": (x > HEAVY).sum(2).mean(0),
                "heavy_den": (obs > HEAVY).sum(1).astype(float),
                "area": {km: _crps(_window_means(x, self.side, w), _window_means(obs, self.side, w)).sum(-1)
                         for km, w in self.scales},
                "vario": _vario(x, obs, self.w),
                "wmax": np.median(_window_max(x, self.side, self.win), -1),
            }
            if not full:
                return out
            sub = range(0, len(x), 10)
            ds, _ = _corr_by_distance(obs, self.side)
            lo, hi = np.quantile(x, [0.05, 0.95], axis=0)
            xa, oa = _window_means(x, self.side, self.ref_w), _window_means(obs, self.side, self.ref_w)
            alo, ahi = np.quantile(xa, [0.05, 0.95], axis=0)
            # PIT of each observed wet amount among the wet draws, so it tests the amount given rain
            wd = x >= WET
            n_wet = wd.sum(0)
            with np.errstate(invalid="ignore", divide="ignore"):
                u = (((x < obs) & wd).sum(0) + self.rng.uniform(size=obs.shape) * ((x == obs) & wd).sum(0)) / n_wet
            pit_rows = wet & (n_wet > 0)
            with np.errstate(invalid="ignore", divide="ignore"):
                cell_heavy = (x > HEAVY).sum(1).mean(0) / (obs > HEAVY).sum(0)
            out.update({
                "ds": ds,
                "corr": np.mean([_corr_by_distance(x[i], self.side)[1] for i in sub], 0),
                "corr_wet": np.mean([_corr_by_distance(x[i], self.side, wet=True)[1] for i in sub], 0),
                "storms": _storm_counts(x, self.side, self.win)[1],
                "wet_area": np.concatenate([_wet_areas(x[i], self.side) for i in sub]).mean(),
                "coverage": _coverage(lo, hi, obs, alo, ahi, oa),
                "pit": np.histogram(u[pit_rows], bins=PIT_BINS, range=(0, 1))[0] / pit_rows.sum(),
                "reliability": {t: self.reliability(x, obs, t) for t in THRESHOLDS},
                "exceed": _exceed(x),
                "cell_heavy": cell_heavy.reshape(self.side, self.side),
            })
            return out

        return self.cached(f"model:{v}:{h}", src, make)

    def base_stats(self, h):
        """Observed, raw HRRR and climatology at one lead, on this version's scored hours."""
        full = h in SHOW_LEADS

        def make():
            d = self.draws(self.version, h)
            obs, hr, tr = d["obs"], d["hrrr"], self.train_obs(h)
            wet = obs >= WET
            scale = len(obs) / len(tr)
            out = {
                "hrrr": {"area": {km: np.abs(_window_means(hr, self.side, w) - _window_means(obs, self.side, w)).sum(-1)
                                  for km, w in self.scales},
                         "vario": _vario(hr[None], obs, self.w),
                         "wmax": float(np.median(_window_max(hr, self.side, self.win))),
                         "heavy_ratio": (hr > HEAVY).sum() / max((obs > HEAVY).sum(), 1)},
                "clim": {
                    "crps": np.stack([_crps_members(tr[:, c], obs[:, c]) for c in range(self.n)], 1).sum(1),
                    "brier": (((tr >= WET).mean(0) - wet) ** 2).sum(1),
                    "heavy": np.stack([_crps_members(np.maximum(tr[:, c], HEAVY), np.maximum(obs[:, c], HEAVY))
                                       for c in range(self.n)], 1).sum(1),
                    "area": {km: self.clim_area(tr, obs, w) for km, w in self.scales},
                    "vario": _vario(tr, obs, self.w),
                    "heavy_ratio": (tr > HEAVY).mean() * obs.size / max((obs > HEAVY).sum(), 1)},
            }
            if not full:
                return out
            ds, oc = _corr_by_distance(obs, self.side)
            lo, hi = np.quantile(tr, [0.05, 0.95], axis=0)
            tra, oa = _window_means(tr, self.side, self.ref_w), _window_means(obs, self.side, self.ref_w)
            alo, ahi = np.quantile(tra, [0.05, 0.95], axis=0)
            ones = np.ones(len(obs))
            k, st_tr = _storm_counts(tr, self.side, self.win)
            out["obs"] = {"ds": ds, "corr": oc, "corr_wet": _corr_by_distance(obs, self.side, wet=True)[1],
                          "storms": _storm_counts(obs, self.side, self.win)[1], "exceed": _exceed(obs),
                          "wet_area": _wet_areas(obs, self.side).mean(),
                          "max": float(np.median(_window_max(obs, self.side, self.win)))}
            out["hrrr"].update({"corr": _corr_by_distance(hr, self.side)[1],
                                "corr_wet": _corr_by_distance(hr, self.side, wet=True)[1],
                                "storms": _storm_counts(hr, self.side, self.win)[1], "exceed": _exceed(hr),
                                "wet_area": _wet_areas(hr, self.side).mean()})
            rel = {}
            for t in THRESHOLDS:
                ev = (lambda a: a >= t) if t == WET else (lambda a: a > t)
                rel[t] = (float(ev(tr).mean()), float(ev(obs).mean()))
            out["clim"].update({
                "corr": _corr_by_distance(tr, self.side)[1],
                "corr_wet": _corr_by_distance(tr, self.side, wet=True)[1],
                "storms": {key: v * scale for key, v in st_tr.items()},
                "wet_area": _wet_areas(tr, self.side).mean(),
                "coverage": _coverage(lo * ones[:, None], hi * ones[:, None], obs, alo * ones[:, None],
                                      ahi * ones[:, None], oa),
                "reliability": rel, "exceed": _exceed(tr)})
            return out

        return self.cached(f"base:{h}", self.draws_path(self.version, h), make)

    def clim_area(self, tr, obs, w):
        """Climatology's CRPS per hour for the w x w window means, each placement with its own
        training members."""
        tra, oa = _window_means(tr, self.side, w), _window_means(obs, self.side, w)
        return np.stack([_crps_members(tra[:, i], oa[:, i]) for i in range(oa.shape[1])], 1).sum(1)

    def reliability(self, x, obs, t):
        p = (x >= t).mean(0).ravel() if t == WET else (x > t).mean(0).ravel()
        o = (obs >= t).ravel() if t == WET else (obs > t).ravel()
        b = np.digitize(p, PROB_EDGES) - 1
        n = np.bincount(b, minlength=len(PROB_EDGES) - 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            return (np.bincount(b, p, len(PROB_EDGES) - 1) / n,
                    np.bincount(b, o.astype(float), len(PROB_EDGES) - 1) / n, n, int(o.sum()))

    def skill(self, v, h, who="model", key="crps_mm", scale="block", against="climatology"):
        s = self.rec[v][h]["scores"]
        return 1 - s[who][scale][key] / s[against][scale][key]

    def save(self, fig, name):
        path = self.out_dir / "images" / f"{name}_{self.kind}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return f"images/{path.name}"

    def plot_line(self, ax, v, xs, ys, **kw):
        """A version's line by lead, hollow markers where its fit didn't converge."""
        xs, ys = np.asarray(xs), np.asarray(ys, float)
        c = self.colors[v]
        ax.plot(xs, ys, "-", color=c, lw=1.6, **kw)
        good = np.array([self.converged(v, h) if v in self.rec else True for h in xs])
        ax.plot(xs[good], ys[good], "o", ms=3.5, color=c)
        ax.plot(xs[~good], ys[~good], "o", ms=5, mfc="white", mec=c, mew=1.2)

    def name(self, n):
        return _square(n, self.colors[n])

    def lead_axis(self, ax, ylim=None):
        ax.set(xticks=[1, 6, 12, 18], xlim=(0.5, 18.5))
        if ylim:
            ax.set_ylim(*ylim)
        _range_frame(ax, x=[1, 18], y=ylim)

    # 2. Fit health

    def fit_root(self, v):
        """Where a version's fits are, which is another version's folder if it reused them."""
        source = self.meta[v].get("fits_from") or v
        return results.version_dir(source) / ("fit_quick" if self.kind == "quick" else "fit")

    def fit_extra(self, v):
        """The parameter with the worst R-hat, and the sampler settings, per lead. Read from the
        local fits once and cached, so the report rebuilds without them."""
        cache = results.version_dir(v) / f"fit_extra_{self.kind}.json"
        if cache.exists():
            return {int(h): x for h, x in json.loads(cache.read_text()).items()}
        root = self.fit_root(v)
        out = {}
        for h in sorted(self.rec[v]):
            lead_dir = root / f"lead{h}"
            if not (lead_dir / "summary.csv").exists():
                continue
            s = pd.read_csv(lead_dir / "summary.csv", index_col=0)
            csvs = sorted(lead_dir.glob("*_[0-9].csv"))
            found = re.search(r"num_warmup = (\d+)", csvs[0].read_text()) if csvs else None
            warmup = int(found.group(1)) if found else None
            out[h] = {"worst_param": str(s["R_hat"].idxmax()), "chains": len(csvs), "warmup": warmup}
        if out:
            cache.write_text(json.dumps(out, indent=1))
        return out

    def fit_table(self):
        extra = self.fit_extra(self.version)
        old_min = {h: r["fit_health"]["fit_min"] for h, r in self.rec.get(self.old, {}).items()}
        rows = []
        for h in self.leads:
            fh = self.rec[self.version][h]["fit_health"]
            bad_r = fh["max_rhat"] >= RULE_RHAT
            bad_b, bad_t = fh["min_ess_bulk"] <= RULE_ESS, fh["min_ess_tail"] <= RULE_ESS
            ok = not (bad_r or bad_b or bad_t)

            def cell(text, bad):
                return _fail(text) if bad else text

            rows.append([str(h), cell(f"{fh['max_rhat']:.3f}", bad_r), extra.get(h, {}).get("worst_param", ""),
                         cell(f"{fh['min_ess_bulk']:.0f}", bad_b), cell(f"{fh['min_ess_tail']:.0f}", bad_t),
                         str(fh["divergences"]), f"{fh['leapfrog_per_draw']:.0f}", f"{fh['fit_min']:.1f}",
                         f"{old_min[h]:.1f}" if h in old_min else "", "yes" if ok else _fail("no")])
        header = ["lead (h)", "worst R-hat", "parameter with the worst R-hat", "min bulk ESS", "min tail ESS",
                  "divergences", "leapfrog steps per draw", "fit (min)",
                  f"{self.old} fit (min)" if self.old else "previous fit (min)", "meets the rule"]
        return results._table(header, rows)

    def fit_intro(self):
        extra = self.fit_extra(self.version)
        e = next(iter(extra.values()), {})
        settings = (f" Each lead ran {e['chains']} chains of {e['warmup']:,} warmup and {DRAWS_PER_CHAIN} draws."
                    if e.get("chains") and e.get("warmup") else "")
        t = self.meta[self.version]["timings_min"]["fit"]
        old = ""
        if self.old:
            n_old = len(self.rec[self.old])
            old = f", against {self.meta[self.old]['timings_min']['fit']:.0f} min for {self.old}'s {n_old} leads"
        source = self.meta[self.version].get("fits_from")
        if source:
            old = f". They are {source}'s fits, reused, since {self.version} only changes how draws are made"
        return (f"The rule is R-hat below {RULE_RHAT} and ESS above {RULE_ESS} for every parameter.{settings} "
                f"The fits took {t:.0f} min summed over {len(self.leads)} leads{old}. Values that miss the rule "
                "are red and bold.")

    # 4. Skill by lead

    def plot_skill(self):
        panels = [("brier", "Brier skill"), ("crps_mm", "CRPS skill"), ("heavy_crps_mm", "Heavy-rain CRPS skill")]
        rows = [("climatology", SKILL_YLIM, "Skill against climatology"), ("hrrr", HRRR_SKILL_YLIM,
                                                                            "Skill against raw HRRR")]
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(2, 3, figsize=(15, 8), gridspec_kw={"wspace": 0.15, "hspace": 0.4})
            for i, (against, ylim, ylabel) in enumerate(rows):
                for j, (key, title) in enumerate(panels):
                    ax = axes[i, j]
                    items = []
                    zero = CLIM_COLOR if against == "climatology" else HRRR_COLOR
                    ax.axhline(0, color=zero, lw=1.4)
                    items.append((self.leads[-1], 0, CLIM if against == "climatology" else HRRR, zero))
                    # The other baseline, as a line
                    who, name, color = (("hrrr", HRRR, HRRR_COLOR) if against == "climatology"
                                        else ("climatology", CLIM, CLIM_COLOR))
                    ys = np.clip([self.skill(self.version, h, who, key, against=against) for h in self.leads], *ylim)
                    ax.plot(self.leads, ys, "-", color=color, lw=1.4)
                    items.append((self.leads[-1], ys[-1], name, color))
                    for v in self.versions:
                        ls = [h for h in self.leads if self.has(v, h)]
                        ys = np.clip([self.skill(v, h, key=key, against=against) for h in ls], *ylim)
                        self.plot_line(ax, v, ls, ys)
                        items.append((ls[-1], ys[-1], v, self.colors[v]))
                    ax.set_title(f"{title}, whole block, {self.season}", fontsize=10)
                    self.lead_axis(ax, ylim)
                    if j == 2:
                        _end_labels(ax, items)
                    if i == 1:
                        ax.set_xlabel("Lead (h)")
                axes[i, 0].set_ylabel(ylabel)
        return self.save(fig, "skill_by_lead")

    def change_table(self):
        """Change in skill from the previous version at shared converged leads, with 90% intervals
        from resampling whole days. Also pooled over those leads."""
        if not self.old:
            return None, []
        shared = [h for h in self.leads if self.usable(self.old, h)]
        if not shared:
            return None, []
        keys = [("crps", "CRPS"), ("brier", "Brier"), ("heavy", "heavy-rain CRPS")]
        rows, pool = [], {}
        self.changes = {}

        def show(word):
            return word if word == "within chance" else f"**{word}**"

        def verdict(lo, hi):
            return "better" if lo > 0 else "worse" if hi < 0 else "within chance"

        for h in shared:
            a, b, c = self.model_stats(self.version, h), self.model_stats(self.old, h), self.base_stats(h)["clim"]
            assert len(a["crps"]) == len(b["crps"]) == len(c["crps"]), f"scored hours differ at lead {h}"
            cells = [str(h)]
            for key, _ in keys:
                d, (lo, hi) = report_v2._boot_skill_change(a[key], b[key], c[key], a["day"], self.rng)
                self.changes.setdefault(h, {})[key] = verdict(lo, hi)
                cells.append(f"{d:+.3f} ({lo:+.3f} to {hi:+.3f})")
                cells.append(show(verdict(lo, hi)))
                for who, x in (("new", a[key]), ("old", b[key]), ("clim", c[key])):
                    pool.setdefault((who, key), []).append(x)
            pool.setdefault("date", []).append(a["date"])
            rows.append(cells)
        # The same start day at different leads is resampled together
        day = np.unique(np.concatenate(pool["date"]), return_inverse=True)[1]
        cells, self.pooled = [f"{_words(shared)} pooled"], {}
        for key, _ in keys:
            d, (lo, hi) = report_v2._boot_skill_change(*(np.concatenate(pool[(w, key)]) for w in ("new", "old", "clim")),
                                                       day, self.rng)
            self.pooled[key] = (d, (lo, hi))
            cells += [f"**{d:+.3f} ({lo:+.3f} to {hi:+.3f})**", show(verdict(lo, hi))]
        rows.append(cells)
        header = ["lead (h)", *[x for _, name in keys
                                for x in (f"change in {name} skill (90% interval)", "verdict")]]
        return results._table(header, rows), shared

    def score_table(self):
        rows = []
        for h in self.leads:
            s = self.rec[self.version][h]["scores"]
            m, hr, cl = s["model"]["block"], s["hrrr"]["block"], s["climatology"]["block"]
            rows.append([str(h), f"{m['brier']:.4f}", f"{hr['brier']:.4f}", f"{cl['brier']:.4f}",
                         f"{m['crps_mm']:.4f}", f"{hr['crps_mm']:.4f}", f"{cl['crps_mm']:.4f}",
                         f"{m['heavy_crps_mm']:.4f}", f"{hr['heavy_crps_mm']:.4f}", f"{cl['heavy_crps_mm']:.4f}",
                         f"{s['model']['focal']['crps_mm']:.4f}"])
        return results._table(["lead (h)", "Brier", "HRRR Brier", "climatology Brier", "CRPS (mm)", "HRRR CRPS",
                               "climatology CRPS", "heavy-rain CRPS", "HRRR heavy-rain CRPS",
                               "climatology heavy-rain CRPS", "focal-cell CRPS"], rows)

    # 5. Coefficients by lead

    def feature_names(self, v):
        import sys

        # A version built on another's fits inherits its feature lists too
        for cls in type(PrecipitationForecastModel.from_version(v)).__mro__:
            mod = sys.modules[cls.__module__]
            shared = getattr(mod, "NEIGHBOURHOOD", None)
            hurdle = getattr(mod, "HURDLE_FEATURES", shared)
            amount = getattr(mod, "AMOUNT_FEATURES", shared)
            if hurdle or amount:
                return {"hurdle": hurdle, "amount": amount}
        return {"hurdle": None, "amount": None}

    def label(self, col, names):
        """(plain label, group, per sd) for a fit CSV column such as nbhd_hurdle.1.2."""
        parts = col.split(".")
        name, idx = parts[0], [int(i) for i in parts[1:]]
        part = "chance" if name.endswith("hurdle") else "amount" if name.endswith("amount") else None
        stem = name.rsplit("_", 1)[0] if part else name
        base = {"alpha": "intercept", "beta": "moisture", "coef": "cell's own HRRR", "weight": "radar weight",
                "tau": "sd of cell offsets"}
        if stem == "nbhd":
            feats = names["hurdle" if part == "chance" else "amount"]
            j = idx[-1] - 1
            what = FEATURE_LABELS.get(feats[j], feats[j].replace("_", " ")) if feats else f"feature {j + 1}"
        elif stem == "beta" and len(idx) > 1 and idx[-1] > 1:
            what = f"moisture {idx[-1]}"
        else:
            what = base.get(stem, {"spread": "spread", "power": "power", "rho_cell": "cell offset correlation"}
                            .get(name, name))
        group = part if part and stem != "tau" else "other"
        return (f"{what} ({part})" if part else what), group, stem in ("nbhd", "beta")

    def day_resampling(self, v):
        """What coef_bootstrap.py saved for the version's fits, or {} if it wasn't run on them."""
        path = self.fit_root(v).parent / f"coef_intervals_{self.kind}.json"
        return json.loads(path.read_text()) if path.exists() else {}

    def day_intervals(self, v):
        """90% intervals from resampling days, as distances from the median."""
        return self.day_resampling(v).get("intervals", {})

    def change_test_table(self):
        """The largest change between neighbouring leads of each coefficient, against chance."""
        d, names, rows = self.day_resampling(self.version), self.feature_names(self.version), []
        for c, t in d["tests"].items():
            rows.append([self.label(c, names)[0], f"{t['change']:+.2f}", f"{t['lead']} to {t['lead'] + 1} h",
                         _f(t["sds"], "{:.1f}"), _f(t["p"]), f"{t['outside']} of {t['steps']}"])
        return results._table(["coefficient", "largest change", "between", "size in standard deviations",
                               "chance of one this large", "changes outside their 90% range"], rows)

    def change_claim(self):
        """What the test of changes between leads says, as (claim, detail)."""
        d, names = self.day_resampling(self.version), self.feature_names(self.version)
        tests, first = d["tests"], d["first_lead"]
        ps = d["part_p"]
        real = [p for p in ("hurdle", "amount") if ps[p] < 0.05]
        words = {"hurdle": "chance", "amount": "amount"}
        claim = (f"From {first} h on, the coefficients change from lead to lead by no more than chance would explain"
                 if not real else f"From {first} h on, the {_words(words[p] for p in real)} part's coefficients "
                 "change from lead to lead by more than chance would explain")
        detail = (f"Taking each part's coefficients together, chance alone gives a change as large as the largest one "
                  f"seen {100 * ps['hurdle']:.0f}% of the time in the chance part and {100 * ps['amount']:.0f}% in the "
                  "amount part.")
        near = [self.label(c, names)[0] for c, t in tests.items() if t["p"] < 0.1]
        if near:
            detail += f" The closest calls are {_words(near)}."
        return claim, detail

    def coefs(self, v):
        """Median and 5-95% of every per-lead scalar parameter, by lead, read from the fits and
        cached by column name. The interval comes from resampling days where there is one. Returns
        {label: {lead: [q05, q50, q95]}} plus each label's group."""
        root = self.fit_root(v)
        cache = results.version_dir(v) / f"coefs_{self.kind}.json"
        raw = None
        if cache.exists():
            raw = json.loads(cache.read_text())
            stale = root.exists() and cache.stat().st_mtime < max(
                p.stat().st_mtime for p in root.glob("lead*/seconds.json"))
            if stale or not all("." in k for k in raw):
                raw = None
        if raw is None:
            if not root.exists():
                return {}, {}
            raw = {}
            for h in sorted(self.rec[v]):
                csvs = sorted((root / f"lead{h}").glob("*_[0-9].csv"))
                if not csvs:
                    continue
                header = next(l for l in csvs[0].read_text().splitlines() if not l.startswith("#")).split(",")
                keep = [c for c in header if not c.endswith("__") and not c.startswith(("theta", "cell", "z_"))]
                df = pd.concat(pd.read_csv(c, comment="#", usecols=keep) for c in csvs)
                for c in keep:
                    raw.setdefault(c, {})[str(h)] = [float(x) for x in df[c].quantile([0.05, 0.5, 0.95])]
            cache.write_text(json.dumps(raw))
        names = self.feature_names(v)
        wide = self.day_intervals(v)
        out, info = {}, {}
        for c, d in raw.items():
            lab, group, per_sd = self.label(c, names)
            out[lab] = {int(h): [q[1] + wide[c][h][0], q[1], q[1] + wide[c][h][1]] if h in wide.get(c, {}) else q
                        for h, q in d.items()}
            info[lab] = (group, per_sd)
        return out, info

    def coef_order(self):
        co, info = self.coefs(self.version)
        groups = {"chance": [], "amount": [], "other": []}
        for lab in co:
            groups[info[lab][0]].append(lab)
        return co, info, groups

    def jump(self, q, ok=None, min_steps=6):
        """Back-and-forth movement of the median from lead to lead: the total movement between
        neighbouring leads minus the net movement, per step, over the mean width of the 90%
        interval. 0 is moving one way only, above 1 a zigzag. Only runs of neighbouring usable
        leads count, and too few steps give NaN."""
        ls = sorted(h for h in q if ok is None or ok(h))
        runs, cur = [], ls[:1]
        for a, b in zip(ls, ls[1:]):
            if b == a + 1:
                cur.append(b)
            else:
                runs.append(cur)
                cur = [b]
        runs.append(cur)
        steps = sum(len(r) - 1 for r in runs)
        width = np.mean([q[h][2] - q[h][0] for h in ls]) if ls else 0
        if steps < min_steps or width <= 0:
            return np.nan
        back = sum(sum(abs(q[b][1] - q[a][1]) for a, b in zip(r, r[1:])) - abs(q[r[-1]][1] - q[r[0]][1])
                   for r in runs)
        return back / (steps * width)

    def plot_coefs(self):
        co, info, groups = self.coef_order()
        old = self.coefs(self.old)[0] if self.old else {}
        sources = [(self.old, old), (self.version, co)] if self.old else [(self.version, co)]
        ncol = min(6, max(len(g) for g in groups.values()))
        layout = []
        for g in ("chance", "amount", "other"):
            labs = groups[g]
            for i in range(0, len(labs), ncol):
                layout.append((g, labs[i:i + ncol]))
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(len(layout), ncol, figsize=(3.2 * ncol, 2.6 * len(layout)), squeeze=False,
                                     gridspec_kw={"wspace": 0.35, "hspace": 0.65})
            for r, (g, labs) in enumerate(layout):
                shared = []
                for c, lab in enumerate(labs):
                    ax = axes[r, c]
                    for v, cv in sources:
                        if lab not in cv:
                            continue
                        ls = sorted(cv[lab])
                        q = np.array([cv[lab][h] for h in ls])
                        ax.fill_between(ls, q[:, 0], q[:, 2], color=self.colors[v], alpha=0.18, lw=0)
                        self.plot_line(ax, v, ls, q[:, 1])
                    ax.axhline(0, color="#8a8a8a", lw=0.6)
                    ax.set_title(lab, fontsize=9.5)
                    ax.set(xticks=[1, 6, 12, 18], xlim=(0.5, 18.5))
                    if info[lab][1]:
                        shared.append(ax)
                    if r == len(layout) - 1 or c >= len(layout[r + 1][1]):
                        ax.set_xlabel("Lead (h)")
                if shared:
                    lo = min(a.get_ylim()[0] for a in shared)
                    hi = max(a.get_ylim()[1] for a in shared)
                    for a in shared:
                        a.set_ylim(lo, hi)
                for ax in axes[r, :]:
                    if ax.lines:
                        _range_frame(ax, x=[1, 18])
                for ax in axes[r, len(labs):]:
                    ax.set_visible(False)
                axes[r, 0].set_ylabel({"chance": "Chance of rain", "amount": "Amount",
                                       "other": "Spread and cell offsets"}[g])
        return self.save(fig, "coefficients")

    def steadiness(self):
        co, info, groups = self.coef_order()
        old = self.coefs(self.old)[0] if self.old else {}
        if self.old and bool(self.day_intervals(self.old)) != bool(self.day_intervals(self.version)):
            old = {}  # different kinds of interval, so not comparable
        rows, jumps = [], {}
        for g in ("chance", "amount", "other"):
            for lab in groups[g]:
                q = co[lab]
                j = self.jump(q, lambda h: self.converged(self.version, h))
                jo = self.jump(old[lab], lambda h: self.converged(self.old, h)) if lab in old else np.nan
                jumps[lab] = (g, j, jo)
                rows.append([lab, *[_f(q[h][1], "{:+.2f}") if h in q else "" for h in self.show], _f(j), _f(jo)])
        header = ["coefficient", *[f"median at {h} h" for h in self.show], "back-and-forth",
                  f"{self.old} back-and-forth" if self.old else "previous back-and-forth"]
        return results._table(header, rows), jumps

    def coef_text(self, steady_table):
        """The coefficients section below its result line."""
        last_row = ("The last row isn't effects of inputs. Spread and power set how "
                    "wide the amount distribution is, with a standard deviation of spread times the mean raised to the "
                    "power, and the cell offset panels show how much cells differ from the block average and whether "
                    "cells that are wet more often also get more rain.")
        figure = f"![Coefficients by lead]({self.plot_coefs()})"
        if not self.day_resampling(self.version):
            return [
                "Each panel is one coefficient's posterior median (line) and 90% interval (band), per standard deviation "
                "for storm features and moisture. A steady effect is a smooth line, and one that jumps by more than its "
                f"band is a coefficient the data can't pin down. {last_row}", figure,
                _details("Coefficient medians and steadiness",
                         "Back-and-forth is how far the median moves between neighbouring leads beyond its net change, "
                         "per step, in widths of the 90% interval. 0 means it moves one way only and above 1 is a "
                         "zigzag. It is blank with fewer than 6 steps between neighbouring converged leads.",
                         steady_table)]
        n = len(model_config.TRAIN_WINDOWS)
        old_bands = (f", and so does {self.old} everywhere, so its bands look narrower than they should"
                     if self.old and not self.day_resampling(self.old) else "")
        return [
            "Each panel is one coefficient, per standard deviation for storm features and moisture. The line is the "
            "posterior median from Stan. The band is a 90% bootstrap confidence interval from resampling the training "
            "days in 3-day blocks, not a posterior interval. Stan's own intervals are several times narrower, because "
            "the model treats every cell and hour as independent when one storm often wets most of the block for hours. "
            f"The cell offset panels keep Stan's intervals{old_bands}. {last_row}", figure,
            "The bands show how uncertain each lead is on its own. They aren't a test of changes between leads, since "
            "the leads share the same storms. The table tests the changes directly, with the same days drawn at every "
            "lead.", self.change_test_table(),
            f"The test starts at {self.day_resampling(self.version)['first_lead']} h, chosen after seeing that some "
            "effects clearly change in the first hours. The chance column is for each coefficient on its own, so with "
            "several coefficients one low value isn't strong evidence. Finding no more than chance also doesn't show "
            "that the effects are constant.",
            f"There are only {n} training summers and days were resampled within each one, so the bands don't fully "
            "cover how much one summer differs from another and may still be too narrow. The forecasts still use Stan's "
            "narrower coefficient uncertainty.",
            _details("Coefficient medians", "Back-and-forth is how far the median moves between neighbouring leads "
                     "beyond its net change, per step, in widths of the 90% interval. It describes the lines and isn't a "
                     "test.", steady_table)]

    # 6. Tail

    def plot_tail(self):
        with plt.rc_context(STYLE):
            fig = plt.figure(figsize=(17, 8.5))
            gs = fig.add_gridspec(2, 4, wspace=0.35, hspace=0.45)
            top = gs[0, :].subgridspec(1, 2, wspace=0.42)
            a1, a2 = fig.add_subplot(top[0]), fig.add_subplot(top[1])
            a1.axhline(1, color="#8a8a8a", lw=0.6)
            items = []
            for v in self.versions:
                ls = [h for h in self.leads if self.has(v, h)]
                ratios = [report_v2._boot_ratio(self.model_stats(v, h)["heavy_num"], self.model_stats(v, h)["heavy_den"],
                                                self.model_stats(v, h)["day"], self.rng) for h in ls]
                a1.fill_between(ls, [r[1][0] for r in ratios], [r[1][1] for r in ratios], color=self.colors[v],
                                alpha=0.15, lw=0)
                self.plot_line(a1, v, ls, [r[0] for r in ratios])
                a1.plot(ls, [self.rec[v][h]["heavy_ratio"]["train"] for h in ls], "--", color=self.colors[v], lw=1.2)
                items.append((ls[-1], ratios[-1][0], v, self.colors[v]))
            for who, name in (("hrrr", HRRR), ("clim", CLIM)):
                ys = np.clip([self.base_stats(h)[who]["heavy_ratio"] for h in self.leads], 0, 1.6)
                a1.plot(self.leads, ys, "-", color=self.colors[name], lw=1.3)
                items.append((self.leads[-1], ys[-1], name, self.colors[name]))
            self.lead_axis(a1, (0, 1.6))
            a1.set(xlabel="Lead (h)", ylabel=f"Hours above {HEAVY:g} mm, model / observed")
            a1.set_title(f"Heavy-rain frequency, {self.season} (solid, 90% band) and training (dashed)", fontsize=10)
            _end_labels(a1, items)
            items = []
            for v in self.versions:
                ls = [h for h in self.leads if self.has(v, h)]
                b = np.array([np.quantile(self.model_stats(v, h)["wmax"], [0.05, 0.5, 0.95]) for h in ls])
                a2.fill_between(ls, b[:, 0], b[:, 2], color=self.colors[v], alpha=0.15, lw=0)
                self.plot_line(a2, v, ls, b[:, 1])
                items.append((ls[-1], b[-1, 1], v, self.colors[v]))
            hr = [self.base_stats(h)["hrrr"]["wmax"] for h in self.leads]
            obs = self.base_stats(self.show[0])["obs"]["max"]
            a2.plot(self.leads, hr, "-", color=HRRR_COLOR, lw=1.3)
            a2.axhline(obs, color=INK, lw=1.2)
            items += [(self.leads[-1], hr[-1], HRRR, HRRR_COLOR), (self.leads[-1], obs, OBS, INK)]
            self.lead_axis(a2, (0, 140))
            a2.set(xlabel="Lead (h)", ylabel=f"Wettest cell-hour in a {WINDOW_KM} km window (mm)")
            a2.set_title(f"Wettest hour of {self.season} in a {WINDOW_KM} km window, draws' median and 90% band",
                         fontsize=10)
            _end_labels(a2, items)
            for j, h in enumerate(self.show):
                ax = fig.add_subplot(gs[1, j])
                base = self.base_stats(h)
                lines = [(OBS, base["obs"]["exceed"]), (HRRR, base["hrrr"]["exceed"])]
                lines += [(v, self.model_stats(v, h)["exceed"]) for v in self.versions if self.usable(v, h)]
                for n, y in lines:
                    ax.plot(EXCEED, np.where(y > 0, y, np.nan), "-", color=self.colors[n], lw=1.5,
                            label=n)
                ax.set(xscale="log", yscale="log", ylim=(1e-4, 1), xlim=(1, 50), xticks=[1, 5, 10, 50],
                       xticklabels=["1", "5", "10", "50"], xlabel="Amount (mm)")
                ax.set_title(f"{h} h, share of wet hours above an amount", fontsize=9.5)
                if j == 0:
                    ax.set_ylabel("Share of wet cell-hours (log)")
                if j == 0:
                    ax.legend(frameon=False, fontsize=8.5, loc="lower left")
        return self.save(fig, "tail")

    # 7. Calibration

    def hrrr_reliability(self, h):
        """Raw HRRR's chance is 0 or 1, so each threshold gives up to two points."""
        def make():
            d = self.draws(self.version, h)
            return {t: self.reliability(d["hrrr"][None], d["obs"], t) for t in THRESHOLDS}

        return self.cached(f"hrrr reliability:{h}", self.draws_path(self.version, h), make)

    def plot_calibration(self):
        centres = (PROB_EDGES[:-1] + np.minimum(PROB_EDGES[1:], 1)) / 2
        widths = np.diff(np.minimum(PROB_EDGES, 1))
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(len(THRESHOLDS), len(self.show), figsize=(3.25 * len(self.show), 13), sharex=True, sharey=True,
                                     gridspec_kw={"wspace": 0.12, "hspace": 0.35})
            for i, t in enumerate(THRESHOLDS):
                for j, h in enumerate(self.show):
                    ax = axes[i, j]
                    ax.plot([0, 1], [0, 1], color="#8a8a8a", lw=0.6)
                    events = None
                    for v in self.versions:
                        if not self.usable(v, h):
                            continue
                        px, ox, n, ev = self.model_stats(v, h)["reliability"][t]
                        keep = n >= MIN_BIN
                        ax.plot(px[keep], ox[keep], "-o", ms=3.5, lw=1.4, color=self.colors[v])
                        if v == self.version:
                            events = ev
                            share = np.where(n > 0, np.log10(np.maximum(n, 1)) / np.log10(max(n.max(), 10)), 0)
                            ax.bar(centres, 0.08 * share, width=widths * 0.85, bottom=0, color="#d0d0d0", lw=0)
                    cx, cy = self.base_stats(h)["clim"]["reliability"][t]
                    ax.plot([cx], [cy], "o", ms=5, color=CLIM_COLOR, clip_on=False, zorder=5)
                    px, ox, n, _ = self.hrrr_reliability(h)[t]
                    keep = n >= MIN_BIN
                    ax.plot(px[keep], ox[keep], "s", ms=7, color=HRRR_COLOR, clip_on=False, zorder=4)
                    name = "rain (0.1 mm or more)" if t == WET else f"more than {t:g} mm"
                    ax.set_title(f"{h} h, {name}\n{events:,} observed cell-hours", fontsize=9)
                    ax.set(xlim=(0, 1), ylim=(0, 1), xticks=[0, 0.5, 1], yticks=[0, 0.5, 1])
                    _range_frame(ax, x=[0, 1], y=[0, 1])
            for ax in axes[-1]:
                ax.set_xlabel("Forecast chance")
            for ax in axes[:, 0]:
                ax.set_ylabel("Observed frequency")
        return self.save(fig, "calibration")

    def plot_pit(self):
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(1, len(self.show), figsize=(3.75 * len(self.show), 3.6), sharey=True, gridspec_kw={"wspace": 0.12})
            edges = np.linspace(0, 1, PIT_BINS + 1)
            for ax, h in zip(axes, self.show):
                ax.axhline(1 / PIT_BINS, color=INK, lw=1)
                for v in self.versions:
                    if self.usable(v, h):
                        ax.stairs(self.model_stats(v, h)["pit"], edges, color=self.colors[v], lw=1.6)
                ax.set(xlim=(0, 1), ylim=(0, 0.3), xticks=[0, 0.5, 1], xlabel="Where the observed amount falls")
                ax.set_title(f"{h} h, wet hours", fontsize=9.5)
                _range_frame(ax, x=[0, 1], y=[0, 0.3])
            axes[0].set_ylabel("Share of wet hours")
        return self.save(fig, "pit")

    # 8. Per cell

    def cell_grid(self, v, h, who="model"):
        s = self.rec[v][h]["scores"]
        clim = {(r["y"], r["x"]): r["crps_mm"] for r in s["climatology"]["cell"]}
        ys = sorted({r["y"] for r in s[who]["cell"]}, reverse=True)
        xs = sorted({r["x"] for r in s[who]["cell"]})
        g = np.full((len(ys), len(xs)), np.nan)
        for r in s[who]["cell"]:
            g[ys.index(r["y"]), xs.index(r["x"])] = 1 - r["crps_mm"] / clim[(r["y"], r["x"])]
        return g

    def heat(self, ax, g, lim, title, fmt="{:.2f}", centre=0):
        im = ax.imshow(g, cmap=report_v2.DIVERGING, vmin=centre - lim, vmax=centre + lim)
        for (i, j), v in np.ndenumerate(g if self.side <= LABEL_MAX_SIDE else []):
            ax.text(j, i, "" if not np.isfinite(v) else "0" if abs(v) < 0.005 else fmt.format(v), ha="center",
                    va="center", fontsize=7.5, color="white" if abs(v - centre) > 0.6 * lim else INK)
        half = self.side // 2
        ax.plot(half, half, marker="s", ms=17, mfc="none", mec=INK, mew=1)
        ax.set_title(title, fontsize=9.5)
        ax.set(xticks=[], yticks=[])
        for sp in ax.spines.values():
            sp.set_visible(False)
        return im

    def plot_cells(self):
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(3, len(self.show), figsize=(3.3 * len(self.show), 10),
                                     gridspec_kw={"wspace": 0.15, "hspace": 0.3})
            im2 = None
            for j, h in enumerate(self.show):
                im = self.heat(axes[0, j], self.cell_grid(self.version, h), report_v2.SKILL_LIM,
                               f"{self.version}, {h} h")
                ax = axes[1, j]
                if self.usable(self.old, h):
                    diff = self.cell_grid(self.version, h) - self.cell_grid(self.old, h)
                    im2 = self.heat(ax, diff, report_v2.DIFF_LIM, f"Change from {self.old}, {h} h", "{:+.2f}")
                else:
                    ax.axis("off")
                    why = f"no converged {self.old} fit" if self.old else "no earlier v3 version"
                    ax.text(0.5, 0.5, f"{why}\nat {h} h", ha="center", va="center", color="#8a8a8a",
                            transform=ax.transAxes, fontsize=9)
                im3 = self.heat(axes[2, j], self.model_stats(self.version, h)["cell_heavy"], 0.5,
                                f"Heavy-rain frequency, {h} h", centre=1)
            _slim_bar(fig, im, list(axes[0]), "CRPS skill vs climatology", [-0.5, 0, 0.5])
            if im2 is not None:
                _slim_bar(fig, im2, list(axes[1]), "Change in skill", [-0.05, 0, 0.05])
            _slim_bar(fig, im3, list(axes[2]), "Model / observed", [0.5, 1, 1.5])
        return self.save(fig, "cell_skill")

    # 9-10. Across cells

    def space_sources(self, h):
        """(name, stats) for each forecast drawn at this lead, references last."""
        base = self.base_stats(h)
        out = [(v, self.model_stats(v, h)) for v in self.versions if self.usable(v, h)]
        out += [(HRRR, base["hrrr"]), (CLIM, base["clim"])]
        if h == model_config.FOCAL_LEAD_TIME and self.draws_path(SPACE_REF, 0).exists():
            ref = self.model_stats(SPACE_REF, h)
            if len(ref["storms"]["wet"]) == self.win ** 2:
                out.append((SPACE_REF, ref))
        return out

    def plot_corr(self):
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(2, len(self.show), figsize=(4 * len(self.show), 7.6), sharey=True,
                                     gridspec_kw={"wspace": 0.45, "hspace": 0.4})
            for i, (key, what) in enumerate((("corr", "log1p amounts"), ("corr_wet", "wet or dry"))):
                for j, h in enumerate(self.show):
                    ax = axes[i, j]
                    base = self.base_stats(h)
                    ds = base["obs"]["ds"]
                    lines = self.space_sources(h) + [(OBS, base["obs"])]
                    for n, s in lines:
                        ax.plot(ds, s[key], "--" if n == SPACE_REF else "-", color=self.colors[n], lw=1.6)
                    ax.axhline(0.5, color="#8a8a8a", lw=0.6, ls=":")
                    ax.set(ylim=(0, 1), yticks=[0, 0.5, 1])
                    ax.set_title(f"{h} h, {what}", fontsize=10)
                    if i == 1:
                        ax.set_xlabel("Distance between cells (km)")
                    _range_frame(ax, x=[ds[0], ds[-1]], y=[0, 1])
                    _end_labels(ax, [(ds[-1], s[key][-1], n, self.colors[n]) for n, s in lines], gap=0.08)
                axes[i, 0].set_ylabel(f"Correlation of {what}")
        return self.save(fig, "correlation")

    def plot_storms(self):
        k = np.arange(1, self.win ** 2 + 1) / self.win ** 2
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(2, len(self.show), figsize=(3.75 * len(self.show), 7), sharey=True, sharex=True,
                                     gridspec_kw={"wspace": 0.12, "hspace": 0.35})
            names = []
            for i, (kind, what) in enumerate([("wet", "wet"), ("heavy", f"above {HEAVY:g} mm")]):
                for j, h in enumerate(self.show):
                    ax = axes[i, j]
                    base = self.base_stats(h)
                    for n, s in self.space_sources(h) + [(OBS, base["obs"])]:
                        y = s["storms"][kind]
                        ax.step(k, np.where(y > 0.05, y, np.nan), where="mid", lw=1.6, color=self.colors[n],
                                ls="--" if n == SPACE_REF else "-")
                        names.append(n)
                    ax.set(yscale="log", ylim=(0.1, 5000))
                    ax.set_title(f"{h} h, at least this share {what}", fontsize=9.5)
                    ax.set(xlim=(0, 1), xticks=[0, 0.5, 1])
                    _range_frame(ax, x=[k[0], 1])
            for ax in axes[-1]:
                ax.set_xlabel(f"Share of a {WINDOW_KM} km window")
            for ax in axes[:, 0]:
                ax.set_ylabel("Hours (log scale)")
            names = list(dict.fromkeys(names))
            handles = [plt.Line2D([], [], color=self.colors[n], lw=1.6, ls="--" if n == SPACE_REF else "-")
                       for n in names]
            axes[1, -1].legend(handles, names, frameon=False, fontsize=8.5, loc="upper right")
        return self.save(fig, "storm_size")

    # 11. Persistence along each run's leads

    def path_array(self, v):
        """(draw, time, lead, cell) for leads 1..18 from the per-lead files, NaN for leads without a
        fit, thinned to TIME_DRAWS draws. Also the observed and raw HRRR (time, lead, cell)."""
        leads = range(1, max(self.leads) + 1)
        a = obs = hr = None
        for i, h in enumerate(leads):
            if not self.has(v, h):
                continue
            d = report_v2._load_draws(self.draws_path(v, h))
            if a is None:
                n_t = d["obs"].shape[0]
                keep = np.linspace(0, d["draws"].shape[0] - 1, TIME_DRAWS).astype(int)
                a = np.full((TIME_DRAWS, n_t, len(leads), self.n), np.nan, np.float32)
                obs, hr = (np.full((n_t, len(leads), self.n), np.nan, np.float32) for _ in range(2))
            a[:, :, i] = d["draws"][keep]
            obs[:, i], hr[:, i] = d["obs"], d["hrrr"]
        return a, obs, hr

    def time_stats(self):
        src = self.draws_path(self.version, self.leads[-1])

        def make():
            out = {}
            for v in self.versions:
                a, obs, hr = self.path_array(v)
                if v == self.version:
                    out[OBS] = _path_stats(obs)
                    out[HRRR] = _path_stats(hr)
                out[v] = _mean_stats([_path_stats(a[i]) for i in range(len(a))])
                if v == self.version:
                    f = self.focal
                    out[f"{v}, focal"] = _mean_stats([_path_stats(a[i][..., f:f + 1]) for i in range(len(a))])
                if not all(self.has(v, h) for h in range(1, 19)):
                    cut = [v] + ([OBS, HRRR, f"{v}, focal"] if v == self.version else [])
                    for n in cut:
                        out[n]["spells"] = None
                        out[n]["share3"] = np.full_like(out[n]["share3"], np.nan)
                del a
            path = self.draws_path(TIME_REF, 0)
            if path.exists():
                d = np.load(path)
                x = d["draws"][:, :, :, 0, 0][..., None]  # (draw, time, lead, 1)
                keep = np.linspace(0, x.shape[0] - 1, TIME_DRAWS).astype(int)
                out[TIME_REF] = _mean_stats([_path_stats(x[i]) for i in keep])
                out[OBS_FOCAL] = _path_stats(d["observed"][:, :, 0, 0][..., None])
            return out

        return self.cached("time", src, make)

    def plot_time(self, ts):
        names = [n for n in (self.old, self.version, HRRR, TIME_REF, OBS_FOCAL, OBS) if n in ts]
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(1, 3, figsize=(17, 4), gridspec_kw={"wspace": 0.75})
            for n in names:
                p = ts[n]
                c = self.colors[n]
                ls = "--" if n in (TIME_REF, OBS_FOCAL) else "-"
                axes[0].plot(LAGS, [p["lag"][k] for k in LAGS], ls, marker="o", ms=3.5, color=c, lw=1.6)
                axes[1].plot(np.arange(1, len(p["after"]) + 1), p["after"], ls, color=c, lw=1.6)
                if p["spells"] is not None:
                    axes[2].step(SPELLS, np.where(p["spells"] > 0, p["spells"], np.nan), where="mid", ls=ls, color=c,
                                 lw=1.6)
            axes[0].set(xticks=LAGS, xlabel="Hours apart (same HRRR run)", ylabel="Correlation of log1p amounts",
                        ylim=(0, 0.8))
            axes[0].set_title(f"How long rain persists along a run, {self.season}", fontsize=10)
            _range_frame(axes[0], x=[1, 6], y=[0, 0.8])
            _end_labels(axes[0], [(6, ts[n]["lag"][6], n, self.colors[n]) for n in names
                                  if np.isfinite(ts[n]["lag"][6])])
            axes[1].set(xticks=[1, 6, 12, 17], xlabel="Lead h (wet at h, then at h + 1)",
                        ylabel="Chance the next hour is wet", ylim=(0, 0.8))
            axes[1].set_title("Wet hour followed by a wet hour", fontsize=10)
            _range_frame(axes[1], x=[1, 17], y=[0, 0.8])
            axes[2].set(yscale="log", xticks=SPELLS, xlabel="Wet spell length within the 18 h run (hours)",
                        ylabel="Share of spells this long or longer")
            axes[2].set_title("Wet spells along a run", fontsize=10)
            _range_frame(axes[2], x=[1, 10])
            last = {n: ts[n]["spells"][ts[n]["spells"] > 0][-1] for n in names if ts[n]["spells"] is not None}
            _end_labels(axes[2], [(10, last[n], n, self.colors[n]) for n in last])
        return self.save(fig, "persistence")

    # 12. Skill by area and variogram score

    def area_skill(self, stats, h, km):
        return 1 - stats["area"][km].sum() / self.base_stats(h)["clim"]["area"][km].sum()

    def plot_area(self):
        areas = [km ** 2 for km, _ in self.scales]
        with plt.rc_context(STYLE):
            fig = plt.figure(figsize=(16, 8))
            gs = fig.add_gridspec(2, len(self.show), wspace=0.3, hspace=0.5)
            for j, h in enumerate(self.show):
                ax = fig.add_subplot(gs[0, j])
                ax.axhline(0, color=CLIM_COLOR, lw=1.4)
                base = self.base_stats(h)
                lines = [(HRRR, base["hrrr"])] + [(n, s) for n, s in self.space_sources(h) if n not in (HRRR, CLIM)]
                for n, st in lines:
                    ys = np.clip([self.area_skill(st, h, km) for km, _ in self.scales], *SKILL_YLIM)
                    ax.plot(areas, ys, "--o" if n == SPACE_REF else "-o", ms=4, color=self.colors[n], lw=1.6,
                            label=n)
                ax.set(xscale="log", ylim=SKILL_YLIM, xticks=areas,
                       xticklabels=[f"{km} km\n({km ** 2:g} km²)" for km, _ in self.scales])
                ax.set_title(f"{h} h, area-mean CRPS skill", fontsize=10)
                ax.set_xlabel("Window (side and area)")
                _range_frame(ax, y=SKILL_YLIM)
                if j == 0:
                    ax.set_ylabel("Skill against climatology")
                    if model_config.FOCAL_LEAD_TIME in self.show:
                        ax.plot([], [], "--o", ms=4, color=REF_COLOR, lw=1.6, label=f"{SPACE_REF} (12 h only)")
                    ax.legend(frameon=False, fontsize=8.5, loc="lower left")
            bottom = gs[1, :].subgridspec(1, 2, wspace=0.35)
            for k, (key, title) in enumerate(((AREA_REF_KM, f"{AREA_REF_KM} km mean CRPS skill"),
                                              ("vario", "Variogram skill"))):
                ax = fig.add_subplot(bottom[k])

                def sk(st, h):
                    c = self.base_stats(h)["clim"]
                    return (1 - st["vario"].sum() / c["vario"].sum() if key == "vario"
                            else self.area_skill(st, h, key))

                ax.axhline(0, color=CLIM_COLOR, lw=1.4)
                items = [(self.leads[-1], 0, CLIM, CLIM_COLOR)]
                hr = np.clip([sk(self.base_stats(h)["hrrr"], h) for h in self.leads], *SKILL_YLIM)
                ax.plot(self.leads, hr, "-", color=HRRR_COLOR, lw=1.4)
                items.append((self.leads[-1], hr[-1], HRRR, HRRR_COLOR))
                for v in self.versions:
                    ls = [h for h in self.leads if self.has(v, h)]
                    ys = np.clip([sk(self.model_stats(v, h), h) for h in ls], *SKILL_YLIM)
                    self.plot_line(ax, v, ls, ys)
                    items.append((ls[-1], ys[-1], v, self.colors[v]))
                h12 = model_config.FOCAL_LEAD_TIME
                if self.draws_path(SPACE_REF, 0).exists() and h12 in self.leads:
                    y = sk(self.model_stats(SPACE_REF, h12), h12)
                    ax.plot([h12], [y], "D", ms=6, color=REF_COLOR)
                    ax.annotate(SPACE_REF, (h12, y), textcoords="offset points", xytext=(6, 6), color="#8a8a8a",
                                fontsize=9)
                ax.set_title(f"{title}, {self.season}", fontsize=10)
                ax.set_xlabel("Lead (h)")
                self.lead_axis(ax, SKILL_YLIM)
                _end_labels(ax, items)
                if k == 0:
                    ax.set_ylabel("Skill against climatology")
        return self.save(fig, "area_skill")

    # Compact tables: one row per lead, each cell every forecast's value in a fixed order, coloured
    # as in the figures, with the best in bold

    def legend(self, names):
        return ("Each cell reads " + " | ".join(self.name(n) for n in names)
                + ". ★ marks the value closest to the target, and nothing is marked when they all tie.")

    def best(self, vals, rule, fmt):
        """Names whose value is best under rule: "high", "low", ("ratio", t), ("near", t), or a
        function of (name, value) giving the distance from that name's target."""
        shown = {n: float(fmt.format(v)) if isinstance(fmt, str) else v for n, v in vals.items()
                 if v is not None and np.isfinite(v)}
        if rule is None or len(shown) < 2:
            return set()
        if rule == "high":
            d = {n: -v for n, v in shown.items()}
        elif rule == "low":
            d = shown
        elif callable(rule):
            d = {n: rule(n, v) for n, v in shown.items()}
        elif rule[0] == "ratio":
            d = {n: abs(np.log(v / rule[1])) if v > 0 else np.inf for n, v in shown.items()}
        else:
            d = {n: abs(v - rule[1]) for n, v in shown.items()}
        d = {n: x for n, x in d.items() if x is not None and np.isfinite(x)}
        if len(d) < 2 or np.allclose(list(d.values()), min(d.values())):
            return set()
        top = min(d.values())
        return {n for n, x in d.items() if np.isclose(x, top)}

    def totals_stats(self, v, first, last):
        """CRPS skill and 90% coverage of a version's totals over leads first..last, for single
        cells and the AREA_REF mean, over runs with every lead. None if a lead isn't fitted."""
        hours = range(first, last + 1)
        if not all(self.usable(v, h) for h in hours):
            return None

        def make():
            draws = obs = 0
            train = 0
            for h in hours:
                # Missing hours are NaN, so they drop the whole run
                d = report_v2._load_draws(self.draws_path(v, h))
                draws, obs = draws + d["draws"], obs + d["obs"]
                o = np.load(self.out_dir / f"draws_{self.kind}_train_lead{h}.npz")["observed"]
                train = train + o[:, 0].reshape(o.shape[0], -1)
            ok = ~np.isnan(obs).any(1) & ~np.isnan(draws[0]).any(1)
            draws, obs, train = draws[:, ok], obs[ok], train[~np.isnan(train).any(1)]
            out = {}
            for name, w in (("cell", 1), ("area", self.ref_w)):
                x, o, t = (_window_means(a, self.side, w) for a in (draws, obs, train))
                clim = np.mean([_crps_members(t[:, i], o[:, i]).mean() for i in range(o.shape[1])])
                lo, hi = np.quantile(x, [0.05, 0.95], axis=0)
                clo, chi = np.quantile(t, [0.05, 0.95], axis=0)
                out[name] = {"skill": 1 - _crps(x, o).mean() / clim,
                             "cover": ((o >= lo) & (o <= hi)).mean(),
                             "clim_cover": ((o >= clo) & (o <= chi)).mean()}
            return out

        return self.cached(f"totals:{v}:{first}-{last}", self.draws_path(v, last), make)

    def totals_table(self):
        """Totals over several hours, and the Result line. None unless every lead is fitted."""
        rows, new, old = [], {}, {}
        for first, last in TOTALS_H:
            s = self.totals_stats(self.version, first, last)
            if s is None:
                continue
            p = self.totals_stats(self.old, first, last) if self.old else None
            vals = {}
            for name in ("cell", "area"):
                vals[name] = {self.version: s[name]["skill"], CLIM: 0.0}
                vals[f"{name} cover"] = {self.version: s[name]["cover"], CLIM: s[name]["clim_cover"]}
                if p:
                    vals[name][self.old] = p[name]["skill"]
                    vals[f"{name} cover"][self.old] = p[name]["cover"]
            new[(first, last)], old[(first, last)] = s, p
            rows.append((f"{first} to {last} h", vals))
        if not rows:
            return None, None
        names = [n for n in (self.version, self.old, CLIM) if n]
        cols = [("cell", "CRPS skill, single cells (target 1)", "high", "{:+.3f}"),
                ("area", f"CRPS skill, {AREA_REF_KM} km mean (target 1)", "high", "{:+.3f}"),
                ("cell cover", "inside 90% range, single cells (target 0.90)", ("near", 0.9), "{:.2f}"),
                ("area cover", f"inside 90% range, {AREA_REF_KM} km mean (target 0.90)", ("near", 0.9), "{:.2f}")]

        def span(d, key, fmt):
            xs = [x["area"][key] for x in d.values() if x]
            if not xs:
                return None
            lo, hi = fmt.format(min(xs)), fmt.format(max(xs))
            return lo if lo == hi else f"{lo} to {hi}"

        res = (f"**Result.** For totals of the {AREA_REF_KM} km mean, CRPS skill is {span(new, 'skill', '{:+.2f}')} and "
               f"the 90% range holds {span(new, 'cover', '{:.2f}')} of observations")
        if span(old, "skill", "{:+.2f}"):
            res += f", against {span(old, 'skill', '{:+.2f}')} and {span(old, 'cover', '{:.2f}')} for {self.old}"
            had = [f"{a} to {b} h" for (a, b), x in old.items() if x]
            if len(had) < len(old):
                res += f", which only has {_words(had)}"
        return res + ".", self.picture("table_totals", "Totals table", rows, names, cols)

    def dependence_section(self):
        """The copula's settings and how its training draws compare with the observations."""
        dep = self.meta[self.version].get("dependence")
        if not dep:
            return []

        def table(rows):
            head = list(rows[0])
            return results._table(head, [[f"{r[c]:g}" if i == 0 else f"{r[c]:.3f}" for i, c in enumerate(head)]
                                         for r in rows])

        return [
            "## How the draws are linked",
            f"**Result.** Cells d km apart correlate at exp(-(d / {dep['range_km']:g} km)^{dep['power']:g}) in the latent "
            f"field, which carries over to the next hour with correlation {dep['rho']:.2f}.",
            "These were chosen on the training summers, the first two so the draws match the observed correlation at "
            "every distance and the last so they match it one hour apart. The longer lags weren't fitted, so they "
            "check the form.",
            _details("Training correlation between cells", table(dep["space"])),
            _details("Training correlation between hours", table(dep["time"])),
        ]

    def cell(self, vals, names, rule, fmt="{:.2f}"):
        best = self.best({n: vals.get(n) for n in names}, rule, fmt)
        parts = []
        for n in names:
            v = vals.get(n)
            if v is None or not np.isfinite(v):
                parts.append("–")
                continue
            t = fmt.format(v) if isinstance(fmt, str) else fmt(v)
            if n in best:
                # A plain star, since GitHub's math renders neither colorbox nor boxed
                parts.append(f"★ $\\color{{{self.colors[n]}}}{{\\textsf{{\\textbf{{{t}}}}}}}$")
            else:
                parts.append(f"$\\color{{{self.colors[n]}}}{{\\textsf{{{t}}}}}$")
        return " \\| ".join(parts)

    def compact(self, first, rows, names, cols):
        """One row per measure and one column per lead. rows is [(lead text, {col: {name: value}})],
        cols is [(col, measure, rule, fmt)]."""
        out = [[label, *[self.cell(v.get(c, {}), names, rule, fmt) for _, v in rows]] for c, label, rule, fmt in cols]
        heads = [f"{r} h" if r.isdigit() else r for r, _ in rows]
        return results._table(["measure", *heads], out)

    def picture(self, name, title, rows, names, cols):
        """The compact table drawn as an image, with one column per forecast under each lead and the best
        value filled in. GitHub can't shade table cells. The text version is folded below."""
        label_w, col_w, gap, row_h, head_h = 3.35, 0.47, 0.13, 0.3, 0.56
        group_w = col_w * len(names)
        width = label_w + len(rows) * (group_w + gap)
        height = head_h + row_h * len(cols)
        short = {HRRR: "HRRR", CLIM: "clim."}
        with plt.rc_context(STYLE):
            fig = plt.figure(figsize=(width, height))
            ax = fig.add_axes([0, 0, 1, 1])
            ax.set(xlim=(0, width), ylim=(height, 0))
            ax.axis("off")
            lefts = [label_w + gap + i * (group_w + gap) for i in range(len(rows))]
            for (lead, _), x0 in zip(rows, lefts):
                ax.text(x0 + group_w / 2, 0.14, f"{lead} h" if lead.isdigit() else lead, ha="center", va="center", fontsize=9.5,
                        fontweight="bold", color=INK)
                ax.plot([x0, x0 + group_w], [0.27, 0.27], color=INK, lw=0.7)
                for j, n in enumerate(names):
                    ax.text(x0 + (j + 0.5) * col_w, 0.41, short.get(n, n), ha="center", va="center", fontsize=8.5,
                            fontweight="bold", color=self.text_color(n))
            for i, (c, label, rule, fmt) in enumerate(cols):
                top = head_h + i * row_h
                y = top + row_h / 2
                ax.plot([0, width], [top, top], color="#dddddd", lw=0.6, zorder=0)
                ax.text(0.02, y, textwrap.fill(label, 60), ha="left", va="center", fontsize=8, linespacing=1.0,
                        color=INK)
                for (_, v), x0 in zip(rows, lefts):
                    vals = {n: v.get(c, {}).get(n) for n in names}
                    best = self.best(vals, rule, fmt)
                    for j, n in enumerate(names):
                        x = vals[n]
                        there = x is not None and np.isfinite(x)
                        if n in best:
                            ax.add_patch(plt.Rectangle((x0 + j * col_w + 0.01, top + 0.02), col_w - 0.02,
                                                       row_h - 0.04, color=self.colors[n], lw=0))
                        ax.text(x0 + (j + 0.5) * col_w, y, fmt.format(x).lstrip("+") if there else "–", ha="center",
                                va="center", fontsize=8.5, fontweight="bold" if n in best else "normal",
                                color=self.on_fill(n) if n in best else self.text_color(n) if there else "#999999")
            ax.plot([0, width], [height, height], color="#dddddd", lw=0.6)
            path = self.save(fig, name)
        # Same display scale for every table, whatever its number of columns
        img = f'<img src="{path}" alt="{title}" width="{round(width * 90)}">'
        return "\n\n".join([
            "The filled block is the value closest to the target, and nothing is filled when they all tie.", img,
            _details(f"{title} as text", self.legend(names), self.compact("lead (h)", rows, names, cols))])

    def text_color(self, n):
        """The forecast's colour, darkened where it is too pale to read as text."""
        return {CLIM_COLOR: "#a87300", REF_COLOR: "#777777"}.get(self.colors[n], self.colors[n])

    def on_fill(self, n):
        return INK if self.colors[n] in (CLIM_COLOR, REF_COLOR) else "white"

    def ratio(self, a, b):
        return None if a is None or b is None or not np.isfinite(a) or not np.isfinite(b) or b == 0 else a / b

    # 6. Tail table

    def tail_table(self):
        names = [v for v in (self.version, self.old) if v]
        obs_max = self.base_stats(self.show[0])["obs"]["max"]
        rows = []
        for h in self.show:
            vals = {}
            for v in names:
                if not self.usable(v, h):
                    continue
                s = self.model_stats(v, h)
                vals.setdefault("heavy", {})[v] = s["heavy_num"].sum() / s["heavy_den"].sum()
                vals.setdefault("train", {})[v] = self.rec[v][h]["heavy_ratio"]["train"]
                vals.setdefault("max", {})[v] = np.median(s["wmax"])
                vals.setdefault("skill", {})[v] = self.skill(v, h, key="heavy_crps_mm")
            rows.append((str(h), vals))
        cols = [("heavy", f"heavy-rain frequency, {self.season} (target 1)", ("ratio", 1), "{:.2f}"),
                ("train", "heavy-rain frequency, training (target 1)", ("ratio", 1), "{:.2f}"),
                ("max", f"wettest hour in a {WINDOW_KM} km window, mm (target {obs_max:.0f})", ("ratio", obs_max),
                 "{:.0f}"),
                ("skill", "heavy-rain CRPS skill (target 1)", "high", "{:+.3f}")]
        return self.legend(names) + "\n\n" + self.compact("lead (h)", rows, names, cols)

    # 7. Coverage table

    def coverage_table(self):
        names = [v for v in (self.version, self.old, CLIM) if v]
        rows = []
        for h in self.show:
            vals = {}
            for v in names:
                if v == CLIM:
                    c = self.base_stats(h)["clim"]["coverage"]
                elif self.usable(v, h):
                    c = self.model_stats(v, h)["coverage"]
                else:
                    continue
                for x in ("in", "below", "above"):
                    vals.setdefault(x, {})[v] = c["area"][x]
            rows.append((str(h), vals))
        what = f"{AREA_REF_KM} km mean"
        cols = [("in", f"{what}, inside (target 0.90)", ("near", 0.9), "{:.2f}"),
                ("below", f"{what}, below (target 0.05)", ("near", 0.05), "{:.2f}"),
                ("above", f"{what}, above (target 0.05)", ("near", 0.05), "{:.2f}")]
        return self.picture("table_coverage", "Coverage table", rows, names, cols)

    # 9-10. Correlation and storm tables

    def space_names(self, with_obs=False):
        names = [v for v in (self.version, self.old) if v] + [HRRR, CLIM]
        if self.draws_path(SPACE_REF, 0).exists() and model_config.FOCAL_LEAD_TIME in self.show:
            names.append(SPACE_REF)
        return names + ([OBS] if with_obs else [])

    def corr_table(self):
        names = self.space_names(with_obs=True)
        rows = []
        for h in self.show:
            base = self.base_stats(h)
            srcs = dict(self.space_sources(h) + [(OBS, base["obs"])])
            ds = base["obs"]["ds"]
            vals = {f"{k} {i}": {n: s[k][i] for n, s in srcs.items()} for k in ("corr", "corr_wet") for i in (0, -1)}
            for k in ("corr", "corr_wet"):
                # past the last distance is stored as twice it, so it still ranks
                vals[f"{k} len"] = {n: min(_decorr(ds, s[k]), 2 * ds[-1]) for n, s in srcs.items()}
            rows.append((str(h), vals))
        ds = self.base_stats(self.show[0])["obs"]["ds"]

        def length(v):
            return f"> {ds[-1]:.0f}" if v > ds[-1] else f"< {ds[0]:g}" if v < ds[0] else f"{v:.1f}"

        labels = {"corr 0": f"amounts, {ds[0]:g} km", "corr -1": f"amounts, {ds[-1]:.0f} km",
                  "corr len": "amounts, distance where correlation falls to 0.5 (km)",
                  "corr_wet 0": f"wet or dry, {ds[0]:g} km", "corr_wet -1": f"wet or dry, {ds[-1]:.0f} km",
                  "corr_wet len": "wet or dry, distance where correlation falls to 0.5 (km)"}
        out_rows = []
        for key, label in labels.items():
            cells = [label]
            for _, vals in rows:
                # closest to the observed value at the same lead, observed itself not marked
                o = vals[key][OBS]
                cells.append(self.cell(vals[key], names, lambda n, v, o=o: None if n == OBS else abs(v - o),
                                       length if key.endswith("len") else "{:.2f}"))
            out_rows.append(cells)
        header = ["measure", *[f"{r} h" for r, _ in rows]]
        return (self.legend(names) + " The last value is the observed, the target.\n\n"
                + results._table(header, out_rows))

    def storm_table(self):
        half, fifth = -(-self.win ** 2 // 2), -(-self.win ** 2 // 5)
        names = self.space_names()
        rows = []
        for h in self.show:
            o = self.base_stats(h)["obs"]["storms"]
            vals = {}
            for n, s in self.space_sources(h):
                st = s["storms"]
                for key, kind, i in (("wet1", "wet", 0), ("wet13", "wet", half - 1), ("wetall", "wet", -1),
                                     ("heavy1", "heavy", 0), ("heavy5", "heavy", fifth - 1)):
                    vals.setdefault(key, {})[n] = self.ratio(st[kind][i], o[kind][i])
                vals.setdefault("area", {})[n] = self.ratio(s["wet_area"], self.base_stats(h)["obs"]["wet_area"])
            rows.append((str(h), vals))
        win = f"a {WINDOW_KM} km window"
        cols = [("wet1", f"hours with rain anywhere in {win}"), ("wet13", f"hours with half or more of {win} wet"),
                ("wetall", f"hours with all of {win} wet"),
                ("heavy1", f"hours with any of {win} above {HEAVY:g} mm"),
                ("heavy5", f"hours with a fifth or more of {win} above {HEAVY:g} mm"),
                ("area", "mean area of a connected wet region")]
        return self.legend(names) + "\n\n" + self.compact(
            "lead (h)", rows, names, [(c, f"{h} (target 1)", ("ratio", 1), "{:.2f}") for c, h in cols])

    # 11. Persistence table

    def time_table(self, ts):
        names = [n for n in (self.version, self.old, HRRR, TIME_REF) if n in ts]
        target = {n: OBS_FOCAL if n == TIME_REF else OBS for n in names}
        # Not measured on the same cells or leads as the rest, so not ranked with them
        apart = [n for n in names if n == TIME_REF
                 or (n == self.old and not set(self.leads) <= set(self.rec[self.old]))]
        keys = [("lag1", "lag-1 correlation", lambda p: p["lag"][1]),
                ("lag3", "lag-3 correlation", lambda p: p["lag"][3]),
                ("lag6", "lag-6 correlation", lambda p: p["lag"][6]),
                ("after", "chance the next hour is wet, after a wet hour", lambda p: np.nanmean(p["after"])),
                ("sp3", "share of wet spells of 3 h or more", lambda p: p["spells"][2] if p["spells"] is not None else None),
                ("sp6", "share of wet spells of 6 h or more", lambda p: p["spells"][5] if p["spells"] is not None else None)]
        out = []
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            for key, label, get in keys:
                vals = {n: get(ts[n]) for n in names}
                obs = {n: get(ts[target[n]]) for n in names}
                out.append([label, self.cell(vals, names, lambda n, v: None if n in apart else abs(v - obs[n])),
                            _f(obs[self.version], "{:.2f}") if obs[self.version] is not None else "–",
                            _f(get(ts[OBS_FOCAL])) if OBS_FOCAL in ts else "–"])
        why = [f"{n} ({'focal cell only' if n == TIME_REF else 'fewer leads'})" for n in apart]
        note = f" {_words(why)} {'is' if len(why) == 1 else 'are'} never marked, since the target differs." if why else ""
        return (self.legend(names) + note + "\n\n"
                + results._table(["measure", "whole run", "observed", "observed, focal cell"], out))

    # 12. Block table

    def area_table(self):
        names = self.space_names()
        rows = []
        for h in self.show:
            c = self.base_stats(h)["clim"]
            vals = {}
            for n, st in self.space_sources(h):
                for km, _ in self.scales:
                    vals.setdefault(km, {})[n] = self.area_skill(st, h, km)
                vals.setdefault("vario", {})[n] = st["vario"].mean()
                vals.setdefault("vario skill", {})[n] = 1 - st["vario"].sum() / c["vario"].sum()
            rows.append((str(h), vals))
        cols = [(km, f"{km} km mean CRPS skill (target 1)", "high", "{:+.3f}") for km, _ in self.scales]
        cols += [("vario", "variogram score per pair (target 0)", "low", "{:.3f}"),
                 ("vario skill", "variogram skill (target 1)", "high", "{:+.3f}")]
        return self.legend(names) + "\n\n" + self.compact("lead (h)", rows, names, cols)

    # 2. Summary tables

    def focal_stats(self, x, obs, tr):
        """Focal-cell CRPS skill, heavy-rain frequency and 90% coverage. x is (draw, time)."""
        lo, hi = np.quantile(x, [0.05, 0.95], axis=0)
        return {"skill": 1 - _crps(x, obs).mean() / _crps_members(tr, obs).mean(),
                "heavy": (x > HEAVY).sum(1).mean() / max((obs > HEAVY).sum(), 1),
                "in": ((obs >= lo) & (obs <= hi)).mean()}

    def focal_table_stats(self):
        def make():
            out = {}
            ref = np.load(self.draws_path(TIME_REF, 0)) if self.draws_path(TIME_REF, 0).exists() else None
            for h in self.show:
                tr = self.train_obs(h)[:, self.focal]
                d = self.draws(self.version, h, keep=True)
                out[(self.version, h)] = self.focal_stats(d["draws"][:, :, self.focal], d["obs"][:, self.focal], tr)
                if ref is not None:
                    o = ref["observed"][:, h - 1, 0, 0]
                    x = ref["draws"][:, :, h - 1, 0, 0]
                    ok = ~np.isnan(o) & ~np.isnan(x[0])
                    out[(TIME_REF, h)] = self.focal_stats(x[:, ok], o[ok], tr)
            return out

        return self.cached("focal", self.draws_path(self.version, self.show[-1]), make)

    def table_main(self, ts):
        half = -(-self.win ** 2 // 2)
        names = [n for n in (self.version, self.old, HRRR, CLIM) if n]
        rows = []
        for h in self.show:
            base = self.base_stats(h)
            o = base["obs"]
            vals = {}

            def put(key, n, v):
                vals.setdefault(key, {})[n] = v

            for n in names:
                if n in self.rec and not self.usable(n, h):
                    continue
                s = self.model_stats(n, h) if n in self.rec else base["hrrr" if n == HRRR else "clim"]
                if n in self.rec:
                    put("heavy", n, s["heavy_num"].sum() / s["heavy_den"].sum())
                    put("max", n, np.median(s["wmax"]) / o["max"])
                else:
                    put("heavy", n, s["heavy_ratio"])
                    if n == HRRR:
                        put("max", n, s["wmax"] / o["max"])
                for km in (CELL_KM, AREA_REF_KM):
                    put(f"skill {km:g}", n, self.area_skill(s, h, km))
                put("rain", n, self.ratio(s["storms"]["wet"][0], o["storms"]["wet"][0]))
                put("n13", n, self.ratio(s["storms"]["wet"][half - 1], o["storms"]["wet"][half - 1]))
                put("corr", n, self.ratio(s["corr"][0], o["corr"][0]))
                p = ts.get(n) if n != CLIM else None
                if p:
                    put("lag1", n, self.ratio(_at_lead(p, "lag1", h), _at_lead(ts[OBS], "lag1", h)))
                    put("spell", n, self.ratio(_at_lead(p, "share3", h), _at_lead(ts[OBS], "share3", h)))
                if s.get("coverage"):
                    put("area", n, s["coverage"]["area"]["in"])
            rows.append((str(h), vals))
        r1 = ("ratio", 1)
        cols = [(f"skill {CELL_KM:g}", "CRPS skill, single cells (target 1)", "high", "{:+.3f}"),
                (f"skill {AREA_REF_KM:g}", f"CRPS skill, {AREA_REF_KM} km mean (target 1)", "high", "{:+.3f}"),
                ("heavy", f"hours > {HEAVY:g} mm (target 1)", r1, "{:.2f}"),
                ("max", f"wettest hour in a {WINDOW_KM} km window (target 1)", r1, "{:.2f}"),
                ("rain", f"hours with rain anywhere in a {WINDOW_KM} km window (target 1)", r1, "{:.2f}"),
                ("n13", f"hours with half or more of a {WINDOW_KM} km window wet (target 1)", r1, "{:.2f}"),
                ("corr", f"correlation at {CELL_KM:g} km (target 1)", r1, "{:.2f}"), ("lag1", "lag-1 correlation (target 1)", r1, "{:.2f}"),
                ("spell", "wet hours in spells of 3 h or more (target 1)", r1, "{:.2f}"),
                ("area", f"inside 90% range, {AREA_REF_KM} km mean (target 0.90)", ("near", 0.9), "{:.2f}")]
        return self.picture("table_1", "Table 1", rows, names, cols)

    def table_space(self):
        h = model_config.FOCAL_LEAD_TIME
        if not self.draws_path(SPACE_REF, 0).exists() or h not in self.leads:
            return None
        half = -(-self.win ** 2 // 2)
        base = self.base_stats(h)
        o, c = base["obs"], base["clim"]
        names = [self.version, SPACE_REF]
        vals = {}
        for n in names:
            s = self.model_stats(n, h)
            for k in ("crps", "vario"):
                vals.setdefault(k, {})[n] = 1 - s[k].sum() / c[k].sum()
            vals.setdefault("area", {})[n] = self.area_skill(s, h, AREA_REF_KM)
            vals.setdefault("rain", {})[n] = self.ratio(s["storms"]["wet"][0], o["storms"]["wet"][0])
            vals.setdefault("n13", {})[n] = self.ratio(s["storms"]["wet"][half - 1], o["storms"]["wet"][half - 1])
            vals.setdefault("corr", {})[n] = self.ratio(s["corr"][0], o["corr"][0])
            vals.setdefault("cov", {})[n] = s["coverage"]["area"]["in"]
        r1 = ("ratio", 1)
        cols = [("crps", "CRPS skill, single cells (target 1)", "high", "{:+.3f}"),
                ("area", f"{AREA_REF_KM} km mean CRPS skill (target 1)", "high", "{:+.3f}"),
                ("vario", "variogram skill (target 1)", "high", "{:+.3f}"),
                ("rain", f"hours with rain anywhere in a {WINDOW_KM} km window (target 1)", r1, "{:.2f}"),
                ("n13", f"hours with half or more of a {WINDOW_KM} km window wet (target 1)", r1, "{:.2f}"),
                ("corr", f"correlation at {CELL_KM:g} km (target 1)", r1, "{:.2f}"),
                ("cov", f"inside 90% range, {AREA_REF_KM} km mean (target 0.90)", ("near", 0.9), "{:.2f}")]
        return self.picture("table_2", "Table 2", [(str(h), vals)], names, cols)

    def table_time(self, ts):
        if TIME_REF not in ts:
            return None
        fs = self.focal_table_stats()
        names = [self.version, TIME_REF]
        path = {self.version: ts[f"{self.version}, focal"], TIME_REF: ts[TIME_REF]}
        obs = ts[OBS_FOCAL]
        rows = []
        for h in self.show:
            vals = {}
            for n in names:
                s = fs[(n, h)]
                vals.setdefault("skill", {})[n] = s["skill"]
                vals.setdefault("heavy", {})[n] = s["heavy"]
                vals.setdefault("lag1", {})[n] = self.ratio(_at_lead(path[n], "lag1", h), _at_lead(obs, "lag1", h))
                vals.setdefault("spell", {})[n] = self.ratio(_at_lead(path[n], "share3", h), _at_lead(obs, "share3", h))
            rows.append((str(h), vals))
        r1 = ("ratio", 1)
        cols = [("skill", "focal-cell CRPS skill (target 1)", "high", "{:+.3f}"), ("heavy", f"hours > {HEAVY:g} mm (target 1)", r1, "{:.2f}"),
                ("lag1", "lag-1 correlation (target 1)", r1, "{:.2f}"), ("spell", "wet hours in spells of 3 h or more (target 1)", r1, "{:.2f}")]
        return self.picture("table_3", "Table 3", rows, names, cols)

    # Findings, used by the bullets and by each section's Result line

    def meets_rule(self, v, h):
        fh = self.rec[v][h]["fit_health"]
        return (fh["max_rhat"] < RULE_RHAT and fh["min_ess_bulk"] > RULE_ESS and fh["min_ess_tail"] > RULE_ESS)

    def heavy_by_lead(self, v):
        return {h: self.model_stats(v, h)["heavy_num"].sum() / self.model_stats(v, h)["heavy_den"].sum()
                for h in self.leads if self.usable(v, h)}

    def max_by_lead(self, v):
        return {h: np.median(self.model_stats(v, h)["wmax"]) for h in self.leads if self.usable(v, h)}

    def skill_by_lead(self, key):
        """Skill against climatology by lead, for a window mean in km or the variogram score."""
        out = {}
        for h in self.leads:
            s, c = self.model_stats(self.version, h), self.base_stats(h)["clim"]
            out[h] = (1 - s["vario"].sum() / c["vario"].sum() if key == "vario" else self.area_skill(s, h, key))
        return out

    @staticmethod
    def above_zero(sk):
        """Which leads a skill is above 0 at, in words."""
        up = [h for h, x in sk.items() if x > 0]
        if len(up) == len(sk):
            return "at every lead"
        if not up:
            return "at no lead"
        return f"at {len(up)} of {len(sk)} leads ({_words(up)} h)" if len(up) < 5 else f"at {len(up)} of {len(sk)} leads"

    def exceptions(self):
        """Leads where a score's change from the previous version is outside chance."""
        names = {"crps": "CRPS", "brier": "Brier", "heavy": "heavy-rain CRPS"}
        parts = []
        for h, ch in self.changes.items():
            for word in ("worse", "better"):
                ks = [names[k] for k, x in ch.items() if x == word]
                if ks:
                    parts.append(f"{_words(ks)} skill {'is' if len(ks) == 1 else 'are'} {word} at {h} h")
        return _words(parts) if parts else ""

    def steady_claim(self, jumps):
        """Which coefficients zigzag, or None when too few leads converged to tell."""
        if not any(np.isfinite(j) for _, j, _ in jumps.values()):
            return None

        def says(part):
            labs = [lab.rsplit(" (", 1)[0] for lab, (g, j, _) in jumps.items() if g == part and j >= 1]
            return (f"the {part} part's {_words(labs)} zigzag{'s' if len(labs) == 1 else ''}" if labs
                    else f"the {part} part's effects don't zigzag")

        text = f"{says('chance')} from lead to lead, and {says('amount')}"
        return text[0].upper() + text[1:]

    def weak_edge(self):
        """The edge row or column with the fewest heavy hours, over observed, if it is the same one
        at every lead shown. Returns its name and its cells' lowest and highest ratio."""
        found = []
        for h in self.show:
            g = self.model_stats(self.version, h)["cell_heavy"]
            edges = {"northern row": g[0], "southern row": g[-1], "western column": g[:, 0], "eastern column": g[:, -1]}
            name = min(edges, key=lambda k: np.nanmean(edges[k]))
            found.append((name, edges[name]))
        if len({n for n, _ in found}) > 1 or max(np.nanmean(x) for _, x in found) >= 1:
            return None
        cells = np.concatenate([x for _, x in found])
        return found[0][0], np.nanmin(cells), np.nanmax(cells)

    def structure(self, ts):
        """Model over observed at the leads shown, for storm size and persistence."""
        half = -(-self.win ** 2 // 2)
        new = self.version
        pairs = [(self.model_stats(new, h), self.base_stats(h)["obs"]) for h in self.show]
        out = {"corr": [(s["corr"][0], o["corr"][0]) for s, o in pairs],
               "any": [s["storms"]["wet"][0] / o["storms"]["wet"][0] for s, o in pairs],
               "half": [s["storms"]["wet"][half - 1] / o["storms"]["wet"][half - 1] for s, o in pairs]}
        for key, name in (("lag1", "lag1"), ("share3", "spell")):
            r = [self.ratio(_at_lead(ts[new], key, h), _at_lead(ts[OBS], key, h)) for h in self.show]
            out[name] = [x for x in r if x is not None]
        return out

    def result_lines(self, shared, jumps, ts):
        """One bold Result line per section, in the same place in every report."""
        new, old = self.version, self.old
        last = self.show[-1]
        out = {}

        def span(xs, fmt="{:.2f}"):
            return f"{fmt.format(min(xs))} to {fmt.format(max(xs))}"

        fh = {h: self.rec[new][h]["fit_health"] for h in self.leads}
        worst = max(fh, key=lambda h: fh[h]["max_rhat"])
        ess = min(min(x["min_ess_bulk"], x["min_ess_tail"]) for x in fh.values())
        div = sum(x["divergences"] for x in fh.values())
        bad = [h for h in self.leads if not self.converged(new, h)]
        out["fit"] = (f"{sum(self.meets_rule(new, h) for h in self.leads)} of {len(self.leads)} leads meet the rule. The "
                      f"worst R-hat is {fh[worst]['max_rhat']:.3f} at {worst} h, the lowest ESS is {ess:.0f} and there "
                      f"are {div or 'no'} divergences.")
        if bad:
            out["fit"] += f" Leads {_words(bad)} didn't converge (R-hat above {CONVERGED_RHAT})."

        sc = [self.skill(new, h) for h in self.leads]
        both = min(sc) > 0 and min(self.skill(new, h, against="hrrr") for h in self.leads) > 0
        out["skill"] = (f"Single-cell CRPS skill goes from {sc[0]:.2f} at {self.leads[0]} h to {sc[-1]:.2f} at "
                        f"{self.leads[-1]} h, {'better than climatology and raw HRRR at every lead' if both else 'and is not better than both baselines at every lead'}.")
        if shared:
            lo, hi = self.pooled["crps"][1]
            word = "better" if lo > 0 else "worse" if hi < 0 else "within chance"
            out["skill"] += f" The pooled change in CRPS skill from {old} is {word}"
            out["skill"] += f", but {self.exceptions()}." if self.exceptions() else "."

        claim = self.steady_claim(jumps)
        tested = bool(self.day_resampling(new))
        out["coefs"] = "{}. {}".format(*self.change_claim()) if tested else f"{claim}." if claim else (
            "Too few neighbouring leads converged to measure how steady the coefficients are.")

        heavy, mx = self.heavy_by_lead(new), self.max_by_lead(new)
        obs_max = self.base_stats(self.show[0])["obs"]["max"]
        out["tail"] = (f"Hours above {HEAVY:g} mm, over observed, come out at " + _words(
            [f"{heavy[h]:.2f} at {h} h" for h in self.show if h in heavy])
            + f". The wettest hour is {span([mx[h] for h in mx if h <= 7], '{:.0f}')} mm up to 7 h against "
              f"{obs_max:.0f} mm observed")
        if shared:
            om = self.max_by_lead(old)
            out["tail"] += (f". At the leads both versions converged at it is {span([mx[h] for h in shared], '{:.0f}')} mm "
                            f"against {old}'s {span([om[h] for h in shared], '{:.0f}')} mm")
        out["tail"] += "."

        cov = [self.model_stats(new, h)["coverage"]["area"]["in"] for h in self.show]
        low = [self.model_stats(new, h)["pit"][0] for h in self.show]
        out["cal"] = (f"The 90% range of the {AREA_REF_KM} km mean holds {span(cov)} of observations, so it is "
                      f"{'too narrow' if max(cov) < 0.9 else 'close to the target or too wide'}. Given rain, "
                      f"{span(low)} of observed amounts fall in the lowest tenth of the draws, where 0.10 is right.")

        edge = self.weak_edge()
        n_heavy = np.mean([self.rec[new][h]["scores"]["model"]["block"]["n_heavy"] for h in self.show]) / self.n
        out["cells"] = (f"The {edge[0]} has the fewest heavy hours at every lead shown, at {edge[1]:.2f} to {edge[2]:.2f} "
                        "of observed" if edge else "No one edge of the block is short of heavy hours at every lead shown")
        out["cells"] += f". Each cell has only about {n_heavy:.0f} observed heavy hours, so single cells are noisy."

        st = self.structure(ts)
        c = st["corr"]
        out["corr"] = (f"Cells {CELL_KM:g} km apart correlate at {c[0][0]:.2f} at {self.show[0]} h and {c[-1][0]:.2f} at "
                       f"{last} h, against {c[-1][1]:.2f} observed.")
        out["storms"] = (f"Hours with rain anywhere in a {WINDOW_KM} km window come out at {span(st['any'])} times the "
                         f"observed count, and hours with half or more of it wet at {span(st['half'])}.")
        out["time"] = f"Lag-1 correlation along a run is {span(st['lag1'])} of observed"
        out["time"] += (f", and wet hours in spells of 3 h or more are {span(st['spell'])}." if st["spell"]
                        else ". Wet spells need all 18 leads, so they aren't measured here.")

        area, vario = self.skill_by_lead(AREA_REF_KM), self.skill_by_lead("vario")
        end = self.leads[-1]
        out["area"] = (f"Skill against climatology is above 0 {self.above_zero(area)} for the {AREA_REF_KM} km mean and "
                       f"{self.above_zero(vario)} for the variogram score. At {end} h they are {area[end]:+.2f} and "
                       f"{vario[end]:+.2f}.")
        return {k: f"**Result.** {x}" for k, x in out.items()}

    def bullets(self, shared, jumps, ts):
        new, old = self.version, self.old
        out = []

        def span(xs, fmt="{:.2f}"):
            return f"{fmt.format(min(xs))} to {fmt.format(max(xs))}"

        worst = max(self.leads, key=lambda h: self.rec[new][h]["fit_health"]["max_rhat"])
        wr = self.rec[new][worst]["fit_health"]["max_rhat"]
        n_ok = sum(self.meets_rule(new, h) for h in self.leads)
        bad = [h for h in self.leads if not self.converged(new, h)]
        claim = (f"All {n_ok} leads meet the fit rule" if n_ok == len(self.leads) else
                 f"{n_ok} of {len(self.leads)} leads meet the fit rule"
                 + (f", and leads {_words(bad)} didn't converge" if bad else " and the rest miss it narrowly"))
        line = f"- **{claim}.** The worst R-hat is {wr:.3f} at {worst} h"
        if old:
            ow = max(self.rec[old], key=lambda h: self.rec[old][h]["fit_health"]["max_rhat"])
            line += f", against {self.rec[old][ow]['fit_health']['max_rhat']:.3f} for {old} at {ow} h"
        out.append(line + ". *Shown by the worst R-hat column of the fit health table.*")

        def back(g, k=1):
            js = [x[k] for x in jumps.values() if x[0] == g and np.isfinite(x[k])]
            return span(js) if js else None

        claim = self.steady_claim(jumps)
        if self.day_resampling(new):
            out.append("- **{}.** {} *Shown by the coefficients figure and the change test table.*".format(
                *self.change_claim()))
        elif claim:
            line = (f"- **{claim}.** Back-and-forth movement is {back('chance')} in the chance part and "
                    f"{back('amount')} in the amount part, where 0 is moving one way only and above 1 a zigzag.")
            if old and back("chance", 2):
                line += f" {old} gives {back('chance', 2)} and {back('amount', 2)}."
            out.append(line + " *Shown by the coefficients figure and the steadiness table.*")
        if shared:
            (d, (lo, hi)), (db, (blo, bhi)) = self.pooled["crps"], self.pooled["brier"]
            verdict = ("better than" if lo > 0 else "worse than" if hi < 0 else "about the same as")
            line = (f"- **The pooled scores are {verdict} {old}'s"
                    + (", with exceptions at single leads" if self.exceptions() else "") + ".** Over leads "
                    f"{_words(shared)}, the change in single-cell CRPS skill is {d:+.3f} (90% interval {lo:+.3f} to "
                    f"{hi:+.3f}) and in Brier skill {db:+.3f} ({blo:+.3f} to {bhi:+.3f}).")
            if self.exceptions():
                line += f" {self.exceptions()}."
            out.append(line + " *Shown by the skill-by-lead figure and the change table.*")
        st = self.structure(ts)
        last = self.show[-1]
        patchy = max(a / b for a, b in st["corr"]) < 0.9 and max(st["half"]) < 0.9
        claim = ("too small and too patchy" if patchy else "close to the observed size and pattern"
                 if min(a / b for a, b in st["corr"]) >= 0.9 and min(st["half"]) >= 0.9
                 else "still partly off in size or pattern")
        line = (f"- **Forecast storms are {claim}.** Cells {CELL_KM:g} km apart correlate at "
                f"{st['corr'][-1][0]:.2f} against {st['corr'][-1][1]:.2f} observed at {last} h, and hours with half or "
                f"more of a {WINDOW_KM} km window wet come out at {span(st['half'])} of the observed count.")
        h12 = model_config.FOCAL_LEAD_TIME
        tables = "table 1"
        if self.draws_path(SPACE_REF, 0).exists() and h12 in self.show:
            half = -(-self.win ** 2 // 2)
            r, o12 = self.model_stats(SPACE_REF, h12), self.base_stats(h12)["obs"]
            line += (f" {SPACE_REF} at {h12} h reaches {r['corr'][0] / o12['corr'][0]:.2f} and "
                     f"{r['storms']['wet'][half - 1] / o12['storms']['wet'][half - 1]:.2f} of observed.")
            tables = "tables 1 and 2"
        out.append(line + f" *Shown by the correlation at {CELL_KM:g} km and half or more of a {WINDOW_KM} km window "
                          f"wet rows of {tables}, and by the correlation and storm size figures.*")
        lasting = st["lag1"] + st["spell"]
        claim = ("too short-lived" if max(lasting) < 0.9 else "about as long-lived as observed"
                 if min(lasting) >= 0.9 else "still partly off in how long they last")
        line = (f"- **Forecast storms are {claim}.** Lag-1 correlation along a run comes out at "
                f"{span(st['lag1'])} of observed")
        line += f", and wet hours in spells of 3 h or more at {span(st['spell'])}." if st["spell"] else "."
        tables = "table 1"
        if TIME_REF in ts:
            lr = [_at_lead(ts[TIME_REF], "lag1", h) / _at_lead(ts[OBS_FOCAL], "lag1", h) for h in self.show]
            line += f" {TIME_REF} reaches {span(lr)} on lag-1 at the focal cell."
            tables = "tables 1 and 3"
        rows = "lag-1 correlation and wet hours in spells rows" if st["spell"] else "lag-1 correlation row"
        out.append(line + f" *Shown by the {rows} of {tables}, and by the persistence figure.*")

        heavy, mx = self.heavy_by_lead(new), self.max_by_lead(new)
        obs_max = self.base_stats(self.show[0])["obs"]["max"]
        short, long = [h for h in heavy if h <= 6], [h for h in heavy if h >= 12]
        big = np.median([mx[h] for h in short]) > 1.25 * obs_max
        few = [name for name, ls in (("short", short), ("long", long)) if ls and np.median([heavy[h] for h in ls]) < 0.9]
        claims = ([f"too few heavy hours at {' and '.join(few)} leads"] if few else []) + (
            ["too large a wettest hour at short leads"] if big else [])
        claim = " and ".join(claims) or "the tail is close to observed at the leads fitted"
        line = f"- **{claim[0].upper() + claim[1:]}.** Hours above {HEAVY:g} mm come out at "
        if long:
            line += (f"{span([heavy[h] for h in long])} of the observed count from {long[0]} to {long[-1]} h, and at "
                     f"{span([heavy[h] for h in short])} up to 6 h.")
        else:
            line += f"{span([heavy[h] for h in short])} of the observed count up to 6 h."
        line += (f" The wettest hour in a {WINDOW_KM} km window is {span([mx[h] for h in short], '{:.0f}')} mm up to 6 h "
                 f"against {obs_max:.0f} mm observed.")
        if shared:
            om = self.max_by_lead(old)
            line += (f" Over leads {_words(shared)} it is {span([mx[h] for h in shared], '{:.0f}')} mm, against "
                     f"{span([om[h] for h in shared], '{:.0f}')} mm for {old}.")
        out.append(line + f" *Shown by the hours > {HEAVY:g} mm and wettest hour rows of table 1, and by the tail figure.*")

        edge = self.weak_edge()
        if edge:
            out.append(f"- **The block's {edge[0]} gets the fewest heavy hours.** Its cells come out at {edge[1]:.2f} to "
                       f"{edge[2]:.2f} of the observed count at the leads shown. *Shown by the bottom row of the per-cell "
                       "figure.*")

        sc = [self.skill(new, h) for h in self.leads]
        sh = [self.skill(new, h, against="hrrr") for h in self.leads]
        verdict = ("better than raw HRRR and climatology at every lead" if min(sc) > 0 and min(sh) > 0 else
                   "not better than both baselines at every lead")
        out.append(f"- **Single cells are {verdict}.** CRPS skill against climatology runs from {sc[0]:.3f} at "
                   f"{self.leads[0]} h to {sc[-1]:.3f} at {self.leads[-1]} h and averages {np.mean(sc):.3f}. Against "
                   f"raw HRRR it runs from {min(sh):.3f} at {self.leads[np.argmin(sh)]} h to {max(sh):.3f} at "
                   f"{self.leads[np.argmax(sh)]} h and averages {np.mean(sh):.3f}. *Shown by the "
                   "skill-by-lead figure.*")
        area, vario = self.skill_by_lead(AREA_REF_KM), self.skill_by_lead("vario")
        a, b = self.leads[0], self.leads[-1]

        def often(sk):
            n = sum(x > 0 for x in sk.values())
            return "every lead" if n == len(sk) else "most leads" if n > len(sk) / 2 else "few leads" if n else "no lead"

        claim = (f"The {AREA_REF_KM} km mean beats climatology at {often(area)} and the spatial pattern beats it at "
                 f"{often(vario)}")
        out.append(f"- **{claim}.** Skill of the {AREA_REF_KM} km mean goes from {area[a]:+.3f} at {a} h to "
                   f"{area[b]:+.3f} at {b} h and is above 0 {self.above_zero(area)}. Variogram skill is above 0 "
                   f"{self.above_zero(vario)}. *Shown by the {AREA_REF_KM} km mean row of table 1 and by the area skill "
                   "figure.*")
        return "\n".join(out)

    def about(self):
        path = self.out_dir / "about.md"
        train = sorted({f"{s:%Y}" for s, _ in model_config.TRAIN_WINDOWS})
        years = f"{train[0]} to {train[-1]}" if len(train) > 1 else train[0]
        run = (f"### How it was run\n\nEach lead was trained on the summers of {years} and scored on the summer "
               f"of {self.season}.")
        text = path.read_text().strip() if path.exists() else (
            f"*No about.md yet. Write one in results/{self.version}/ (see scratch/report_spec.md).*")
        return f"## About this model\n\n{text}\n\n{run}"

    def write(self):
        new, old, season = self.version, self.old, self.season
        h12 = model_config.FOCAL_LEAD_TIME
        change, shared = self.change_table()
        steady_table, jumps = self.steadiness()
        ts = self.time_stats()
        res = self.result_lines(shared, jumps, ts)
        m = self.meta[new]
        totals_line, totals = self.totals_table()
        space, time_ref = self.table_space(), self.table_time(ts)
        refs = ", ".join(n for n, t in ((SPACE_REF, space), (TIME_REF, time_ref)) if t)
        key = " · ".join(self.name(n) for n in (new, old, HRRR, CLIM, OBS) if n) + (
            f" · {_square(refs, REF_COLOR)}" if refs else "")
        dash = (f"A dash marks a lead {old} wasn't fitted or didn't converge at, or a measure that doesn't apply."
                if old else "A dash marks a measure that doesn't apply.")
        s = [
            f"# {new} {self.kind} report",
            "[← All results](../README.md)",
            f"Generated {pd.Timestamp.now():%Y-%m-%d %H:%M} from the run of {m['generated']}.",
            self.about(),
            "## Summary",
            f"Colours match the figures. {key}",
            f"### Table 1. Against {old} and the baselines" if old else "### Table 1. Against the baselines",
            "Skill is against climatology, where 0 is no better and 1 is perfect. The other rows are the forecast's "
            f"value over the observed value, so 1 is right, except coverage, where 0.90 is right. {dash} "
            "Tables use the saved subset of draws, so skill can differ from the figures in the third decimal."
            + (" Lag-1 correlation at 18 h is between 17 and 18 h." if 18 in self.show else ""),
            self.table_main(ts),
            f"### Table 2. Against {SPACE_REF} (linking across cells)",
            (f"{SPACE_REF} is fitted at {h12} h only and links its draws across cells with a spatial copula, so it "
             "shows what linking cells buys. Skills are against climatology, and the rest are over observed."
             if space else f"{SPACE_REF} is fitted at {h12} h only and {new} isn't, so there is nothing to compare."),
            space or "",
            f"### Table 3. Against {TIME_REF} (linking across hours)" if time_ref else "",
            (f"{TIME_REF} is the recommended v1 model. It forecasts the focal cell only and links its draws across "
             "leads with a copula, so it shows what linking hours buys. Both models are scored at the focal cell. "
             "CRPS skill is against climatology, and the rest are over observed." if time_ref else ""),
            time_ref or "",
            "### Supporting bullets",
            self.bullets(shared, jumps, ts),
            "## Fit health",
            res["fit"],
            self.fit_intro(),
            _details("Fit health by lead", self.fit_table()),
            *self.dependence_section(),
            "## Skill by lead",
            res["skill"],
            "Skill is 1 minus the forecast's score over the baseline's, so 0 is no better than the baseline and 1 is "
            "perfect. The baseline itself is always at 0 because it is compared with itself, which doesn't mean its "
            "error is 0. Lines past the fixed axes are clipped, and hollow points are leads whose fit didn't converge.",
            f"![Skill by lead]({self.plot_skill()})",
            (f"Change in skill against climatology from {old}, at the leads both fitted and converged, with 90% "
             f"intervals from resampling whole days of {season}. A verdict is better or worse when its interval "
             "excludes 0." if change else ""),
            change or "",
            _details("Scores by lead", self.score_table()),
            "## Coefficients by lead",
            res["coefs"],
            *self.coef_text(steady_table),
            "## Tail",
            res["tail"],
            f"In the top left 1 is right, and a solid line below its dashed training line means {season} had more "
            "heavy hours than training. In the top right the band should cover the black line, and in the bottom row "
            "a line above black passes that amount too often. Raw HRRR is clipped at the top of the first panel.",
            f"![Tail]({self.plot_tail()})",
            _details("Tail values", self.tail_table()),
            "## Calibration",
            res["cal"],
            "Forecast chance against how often the event happened. Points below the diagonal happened less often than "
            "forecast. The amber point is climatology, and the grey squares are raw HRRR, whose chance is always 0 or "
            "1. The light grey bars along the bottom show how many cell-hours the model gave each chance, on a log "
            "scale, so points over short bars rest on few hours.",
            f"![Calibration]({self.plot_calibration()})",
            "Where each observed wet amount falls among the wet draws. Flat is calibrated, a U means the range is too "
            "narrow, a hump too wide, and a slope down to the right means the forecast amounts are too high.",
            f"![Spread]({self.plot_pit()})",
            f"Share of observed {AREA_REF_KM} km means inside, below and above the draws' 90% range. Single cells are "
            "left out because most hours are dry, which puts them near the target whatever the model does.",
            self.coverage_table(),
            "## Per cell",
            res["cells"],
            "Each square is one 3 km cell, north up, with the focal cell outlined. Blue is better in the top "
            + (f"row and better than {old} in the middle row. " if old else "row. ")
            + "In the bottom row 1 is right, red is too few heavy hours and blue too many.",
            f"![Skill by cell]({self.plot_cells()})",
            "## Correlation between cells",
            res["corr"],
            "How alike two cells are by how far apart they are, over hours with rain somewhere in the domain. The "
            "black line is the target, and a line well below it means the draws rain on cells independently, giving "
            "patchy storms.",
            f"![Correlation by distance]({self.plot_corr()})",
            _details("Correlation values", self.corr_table()),
            "## Storm size",
            res["storms"],
            f"Hours in which at least a given share of a {WINDOW_KM} km window was wet (top) or above {HEAVY:g} mm "
            "(bottom) at once. A line above black at the left and below it at the right means too many small storms "
            "and too few covering the window.",
            f"![Storm size]({self.plot_storms()})",
            _details("Storm size values",
                     "Each value is over the observed value, so 1 is right. A connected wet region is a group of wet "
                     "cells that share a side, cut off at the domain's edge.", self.storm_table()),
            "## Persistence across hours",
            res["time"],
            "Persistence is measured along each run's leads, and the black line is the target. A line below it means "
            f"the draws forget the storm from one hour to the next. {TIME_REF} forecasts the focal cell only, so its "
            "target is the dashed black line.",
            f"![Persistence]({self.plot_time(ts)})",
            _details("Persistence values",
                     "A version fitted at fewer leads only counts the pairs of leads it has, and its wet spells are "
                     "left out because they would be cut short.", self.time_table(ts)),
            *(["## Totals over several hours", totals_line,
               "Rain summed over consecutive leads of the same run, which is closer to what drives flash floods than any "
               "one hour. Draws made for each cell and hour on their own give totals with too narrow a range.",
               totals] if totals else []),
            "## Skill by area and variogram score",
            res["area"],
            "The area panels score the mean over a square window, where draws made for each cell on its own lose skill "
            "as the window grows. The variogram score (Scheuerer and Hamill 2015) checks whether differences between "
            "pairs of cells match the observed ones.",
            f"![Skill by area and variogram score]({self.plot_area()})",
            _details("Area and variogram values", self.area_table()),
        ]
        path = self.out_dir / f"{self.kind}.md"
        path.write_text("\n\n".join(x for x in s if x) + "\n")
        print(f"Saved report to {path}", flush=True)
        return path


def write_report(version: str, kind: str = "validation"):
    """Write results/<version>/<kind>.md and its images from the run's saved files."""
    out_dir = results.version_dir(version)
    for old in (out_dir / "images").glob(f"*_{kind}.png"):
        old.unlink()
    return _V3Report(version, kind).write()
