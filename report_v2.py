"""Reports for v2 runs (a block of cells at one lead time).

A run saves everything the report needs (save_run), and the report is written from those saved
files alone (write_report), so it can be redesigned and rebuilt without refitting:

    results/<v>/scores_<kind>.json        scores (block, focal cell, each cell), fit summary
    results/<v>/draws_<kind>.npz          thinned draws over the scored window
    results/<v>/draws_<kind>_seed2.npz    the same with a second predictive seed (same fit)
    results/<v>/draws_train.npz           thinned in-sample draws over the training window
                                          (draws_quick_train.npz for a quick run)
    results/<v>/fit/                      the CmdStan output (one CSV per chain); load_fit reloads it
                                          as a fit, so new predictive draws need no refit (fit_quick/
                                          for a quick run)

The npz files and fit folders stay local (gitignored). Each report compares the version with the
one it modifies (named in its notes.yaml description), and the focal cell with v1.8 at the same lead.
v0 and v1 reports are written by the harness and report_v1, not here.
"""

import json
import re
import shutil

import cmdstanpy
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

import model_config
import report_v1
import results

# v1 version whose focal cell at the v2 lead is the baseline for v2
V1_BASELINE = "v1.8"
SCORE_KEYS = ["brier", "crps_mm", "heavy_crps_mm", "n", "n_wet", "n_heavy", "obs_max_mm",
              "fcst_max_mm", "fcst_max_lo_mm", "fcst_max_hi_mm", "fcst_largest_mm"]

WET = model_config.RAIN_THRESHOLD_MM
HEAVY = model_config.HEAVY_RAIN_THRESHOLD_MM
LEAD_H = model_config.FOCAL_LEAD_TIME
CELL_KM = 3.0
# Same colours as the v1 reports: observed black, the version reported teal, the one it modifies blue
INK = report_v1.OBS_COLOR
NEW_COLOR, OLD_COLOR = report_v1.PALETTE[3], report_v1.PALETTE[0]
# Fixed in every report, so skill maps compare across versions
SKILL_LIM = 0.5
DIFF_LIM = 0.05
DIVERGING = LinearSegmentedColormap.from_list("skill", ["#e03131", "#efefef", "#257de0"])
STYLE = {
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
    "axes.edgecolor": "#8a8a8a", "axes.linewidth": 0.6, "xtick.color": "#6b6b6b",
    "ytick.color": "#6b6b6b", "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.size": 3, "ytick.major.size": 3, "axes.labelcolor": "#4a4a4a",
    "font.size": 10, "axes.titlesize": 10.5, "axes.titlelocation": "left", "axes.titlepad": 10,
}
N_BOOT = 1000
# Diagnostics split HRRR-dry hours by the largest HRRR amount within this many cells (as in v2.4)
NBHD_CELLS = 5
NBHD_WET = 0.1


def uses_v2_report(version: str) -> bool:
    return results.group_of(version) == "v2"


def _cell_records(scores: dict) -> dict:
    x0, y0 = model_config.FOCAL_CELL_XY
    size = 3000.0
    out = {}
    for who, df in scores.items():
        d = df[df.scale == "cell"].copy()
        # Offsets from the focal cell in cells (east, north)
        d["east"] = np.rint((d["x"] - x0) / size).astype(int)
        d["north"] = np.rint((d["y"] - y0) / size).astype(int)
        out[who] = d[["east", "north", *SCORE_KEYS]].to_dict("records")
    return out


def _train_draws_path(out_dir, kind):
    return out_dir / ("draws_quick_train.npz" if kind == "quick" else "draws_train.npz")


def _fit_dir(out_dir, kind):
    return out_dir / ("fit_quick" if kind == "quick" else "fit")


def save_run(model, fit, fit_diagnostics, scores, kind, scored_windows, stats,
             pred, pred_seed2, pred_train, X, y, X_train, y_train) -> None:
    """Save a run's scores, fit summary, thinned draws and the fit itself. A quick run saves its
    training draws and fit apart, so it doesn't overwrite the full run's."""
    version = model.model_dir().name
    out_dir = results.version_dir(version)
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = fit_diagnostics.reset_index(names="parameter")
    meta = {
        "generated": f"{pd.Timestamp.now():%Y-%m-%d %H:%M}",
        "watershed": model_config.TARGET_WATERSHED,
        "train_windows": [[f"{pd.Timestamp(t):%Y-%m-%d}" for t in w] for w in model_config.TRAIN_WINDOWS],
        "scored_windows": [[f"{pd.Timestamp(t):%Y-%m-%d}" for t in w] for w in scored_windows],
        "sampler": stats,
        "fit_health": {
            "max_rhat": float(fit_diagnostics["R_hat"].max()),
            "min_ess_bulk": float(fit_diagnostics["ESS_bulk"].min()),
            "min_ess_tail": float(fit_diagnostics["ESS_tail"].min()),
        },
        "fit_summary": json.loads(summary.to_json(orient="records")),
        "block": {
            "cells": pred.sizes["x"] * pred.sizes["y"],
            "side": pred.sizes["x"],
            "lead_time_h": [int(h) for h in pred.lead_time.values / np.timedelta64(1, "h")],
        },
        "by_cell": _cell_records(scores),
        "second_seed": report_v1.SECOND_SEED,
        "report": "v2",
    }
    results.write_scores(version, kind, scores, meta)
    report_v1.save_draws(pred, X, y, out_dir / f"draws_{kind}.npz", model_config.SEED)
    report_v1.save_draws(pred_seed2, X, y, out_dir / f"draws_{kind}_seed2.npz", model_config.SEED)
    report_v1.save_draws(pred_train, X_train, y_train, _train_draws_path(out_dir, kind), model_config.SEED)
    fit_dir = _fit_dir(out_dir, kind)
    shutil.rmtree(fit_dir, ignore_errors=True)
    fit.save_csvfiles(str(fit_dir))


def load_fit(version: str, kind: str = "validation") -> cmdstanpy.CmdStanMCMC:
    """A saved run's fit, usable anywhere the harness takes a fit (e.g. model.predict)."""
    return cmdstanpy.from_csv(str(_fit_dir(results.version_dir(version), kind)))


def _v1_baseline(lead_h: int):
    """The v1 baseline's focal-cell scores at lead_h, or None if it hasn't been run."""
    path = results.version_dir(V1_BASELINE) / "scores_validation.json"
    if not path.exists():
        return None
    rows = json.loads(path.read_text()).get("by_lead", {}).get("model", [])
    return next((r for r in rows if r["lead_time_h"] == lead_h), None)


def _fmt_windows(windows) -> str:
    return ", ".join(f"{s} to {e}" for s, e in windows)


def parent_version(version: str) -> str | None:
    """The version this one modifies, from its notes.yaml description ("Modifies v2.3 ..."), or the
    previous v2 version with saved runs."""
    desc = results._load_notes()["versions"].get(version, {}).get("description", "")
    m = re.search(r"\bModifies (v2\.\d+)\b", desc)
    if m and m.group(1) != version and (results.version_dir(m.group(1)) / "scores_validation.json").exists():
        return m.group(1)
    older = sorted((p.parent.name for p in results.RESULTS_DIR.glob("v2.*/scores_validation.json")
                    if results._version_key(p.parent.name) < results._version_key(version)),
                   key=results._version_key)
    return older[-1] if older else None


# Data


def _load_draws(path):
    d = np.load(path)
    # (draw, time, y, x) -> (draw, time, cell), cells row-major from the north-west
    draws = d["draws"][:, :, 0].reshape(d["draws"].shape[0], d["draws"].shape[1], -1)
    obs = d["observed"][:, 0].reshape(d["observed"].shape[0], -1)
    return dict(draws=draws, obs=obs, hrrr=d["hrrr"][:, 0].reshape(obs.shape), time=d["init_time"])


def _crps(ens, obs):
    """CRPS per forecast; ens is (member, ...) and obs (...)."""
    m = ens.shape[0]
    s = np.sort(ens, axis=0)
    w = (2 * np.arange(1, m + 1) - m - 1).reshape(-1, *[1] * obs.ndim)
    return np.abs(ens - obs).mean(0) - (w * s).sum(0) / m**2


def _crps_members(members, obs):
    """CRPS of one fixed ensemble (e.g. climatology) against many observations."""
    s = np.sort(members)
    m = len(s)
    cum = np.r_[0, np.cumsum(s)]
    k = np.searchsorted(s, obs, side="right")
    e_abs = (obs * k - cum[k] + (cum[-1] - cum[k]) - obs * (m - k)) / m
    return e_abs - ((2 * np.arange(1, m + 1) - m - 1) * s).sum() / m**2


def _days(times):
    """The valid day of each forecast, as an index, for resampling whole days."""
    valid = (times + np.timedelta64(LEAD_H, "h")).astype("datetime64[D]")
    return np.unique(valid, return_inverse=True)[1]


def _boot_idx(day, rng):
    n = day.max() + 1
    return rng.integers(0, n, (N_BOOT, n))


def _boot_ratio(num, den, day, rng):
    """sum(num) / sum(den) and its 90% interval, resampling whole days. num and den are per hour."""
    nd, dd = np.bincount(day, num), np.bincount(day, den)
    idx = _boot_idx(day, rng)
    return nd.sum() / dd.sum(), np.percentile(nd[idx].sum(1) / dd[idx].sum(1), [5, 95])


def _boot_skill_change(new, old, clim, day, rng):
    """Change in skill (1 - score / climatology) from old to new, with a 90% interval over days."""
    a, b, c = (np.bincount(day, x) for x in (new, old, clim))
    idx = _boot_idx(day, rng)
    d = (b[idx].sum(1) - a[idx].sum(1)) / c[idx].sum(1)
    return (b.sum() - a.sum()) / c.sum(), np.percentile(d, [5, 95])


def _neighbourhood(version, window, times, side):
    """The largest HRRR amount within NBHD_CELLS of each block cell in the same hour, as (time, cell)
    matching the saved draws. Cached under data/derived/, since it needs the full HRRR grid."""
    from models.base_model import PrecipitationForecastModel

    cache_dir = results.ROOT / "data" / "derived"
    cache = cache_dir / f"nbhd_{NBHD_CELLS}_{window}_{side}x{side}.npz"
    if not cache.exists():
        model = PrecipitationForecastModel.from_version(version)
        X, _ = model.load_data(None if window == "train" else model_config.VALIDATION_WINDOWS)
        lead = np.array([LEAD_H], dtype="timedelta64[h]").astype(X.lead_time.dtype)
        amount = X["total_precipitation_surface"].sel(lead_time=lead).isel(lead_time=0)
        width = 2 * NBHD_CELLS + 1
        nb = PrecipitationForecastModel.filter_block(
            amount.rolling(y=width, x=width, center=True, min_periods=1).max(), side)
        cache_dir.mkdir(parents=True, exist_ok=True)
        np.savez(cache, nbhd=nb.values.reshape(nb.shape[0], -1), time=nb.init_time.values)
    c = np.load(cache)
    idx = {t: i for i, t in enumerate(c["time"])}
    return c["nbhd"][[idx[t] for t in times]]


# Figure helpers


def _range_frame(ax, x=None, y=None):
    """Axis lines only span the data."""
    if x is not None:
        ax.spines["bottom"].set_bounds(np.nanmin(x), np.nanmax(x))
    if y is not None:
        ax.spines["left"].set_bounds(np.nanmin(y), np.nanmax(y))


def _end_labels(ax, items, gap=0.07):
    """Label lines just right of the axes at their last value, spread so labels don't overlap."""
    to_axes = ax.transAxes.inverted()
    pts = sorted(((to_axes.transform(ax.transData.transform((x, y)))[1], t, c) for x, y, t, c in items))
    placed = []
    for y, t, c in pts:
        placed.append((max(y, placed[-1][0] + gap) if placed else y, t, c))
    for y, t, c in placed:
        ax.text(1.02, y, t, transform=ax.transAxes, color=c, va="center", fontsize=9.5)


def _distances(side):
    ii, jj = np.divmod(np.arange(side * side), side)
    return np.hypot(ii[:, None] - ii[None], jj[:, None] - jj[None]) * CELL_KM


def _slim_bar(fig, im, ax, label, ticks):
    cb = fig.colorbar(im, ax=ax, shrink=0.8, aspect=25, pad=0.04, ticks=ticks)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, labelsize=8.5)
    cb.set_label(label, color="#4a4a4a")


class _Report:
    """Everything one report needs, computed from the saved files."""

    BANDS = ["0, dry\nnearby", "0, rain\nnearby", "trace\nto 0.1", "0.1-1", "1-3", "3-10", "above 10"]

    def __init__(self, version, kind):
        self.version, self.kind = version, kind
        self.out_dir = results.version_dir(version)
        self.run = json.loads((self.out_dir / f"scores_{kind}.json").read_text())
        self.side = self.run["block"]["side"]
        self.n = self.side**2
        self.focal = self.n // 2
        parent = parent_version(version) if kind != "quick" else None
        self.old = parent if parent and (results.version_dir(parent) / f"draws_{kind}.npz").exists() else None
        self.versions = [v for v in (self.old, version) if v]
        self.colors = {version: NEW_COLOR, **({self.old: OLD_COLOR} if self.old else {})}
        self.runs = {v: json.loads((results.version_dir(v) / f"scores_{kind}.json").read_text())
                     for v in self.versions}
        self.val_d = {v: _load_draws(results.version_dir(v) / f"draws_{kind}.npz") for v in self.versions}
        self.train_d = {v: _load_draws(_train_draws_path(results.version_dir(v), kind)) for v in self.versions}
        base = self.val_d[version]
        self.val = {"obs": base["obs"], "hrrr": base["hrrr"], "time": base["time"],
                    **{v: self.val_d[v]["draws"] for v in self.versions}}
        self.season = str(pd.Timestamp(self.run["scored_windows"][0][0]).year)
        self.rng = np.random.default_rng(model_config.SEED)

    def color(self, name):
        return INK if name == "observed" else self.colors[name]

    def save(self, fig, name):
        path = self.out_dir / "images" / f"{name}_{self.kind}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return f"images/{path.name}"

    def offsets(self, width):
        k = len(self.versions)
        return {v: (j - (k - 1) / 2) * width for j, v in enumerate(self.versions)}

    # Per-hour scores

    def per_hour(self):
        ok = ~np.isnan(self.val["obs"]).any(1)
        obs = self.val["obs"][ok]
        tr = self.train_d[self.version]["obs"]
        tr = tr[~np.isnan(tr).any(1)]
        wet = (obs >= WET).astype(float)
        h = {"day": _days(self.val["time"][ok]),
             "crps clim": np.stack([_crps_members(tr[:, c], obs[:, c]) for c in range(self.n)], 1).sum(1),
             "brier clim": (((tr >= WET).mean(0) - wet) ** 2).sum(1),
             "block clim": _crps_members(tr.mean(1), obs.mean(1))}
        for v in self.versions:
            d = self.val[v][:, ok]
            h[f"crps {v}"] = _crps(d, obs).sum(1)
            h[f"brier {v}"] = (((d >= WET).mean(0) - wet) ** 2).sum(1)
            h[f"block {v}"] = _crps(d.mean(2), obs.mean(1))
        return h

    def heavy_ratios(self):
        out = {}
        for name, ds in [("scored", self.val_d), ("training", self.train_d)]:
            for v in self.versions:
                d = ds[v]
                r, (lo, hi) = _boot_ratio((d["draws"] > HEAVY).sum(2).mean(0), (d["obs"] > HEAVY).sum(1),
                                          _days(d["time"]), self.rng)
                out[(name, v)] = (r, lo, hi, int((d["obs"] > HEAVY).sum()))
        return out

    # Per cell

    def skill_grid(self, run, who, key):
        clim = {(r["east"], r["north"]): r[key] for r in run["by_cell"]["climatology"]}
        g = np.full((self.side, self.side), np.nan)
        half = self.side // 2
        for r in run["by_cell"][who]:
            g[half - r["north"], r["east"] + half] = 1 - r[key] / clim[(r["east"], r["north"])]
        return g

    def heat(self, ax, g, lim, title, fmt="{:.2f}"):
        # Values printed as well as coloured: the colour shows the pattern, the number the exact skill
        im = ax.imshow(g, cmap=DIVERGING, vmin=-lim, vmax=lim)
        for (i, j), v in np.ndenumerate(g):
            ax.text(j, i, "0" if abs(v) < 0.005 else fmt.format(v), ha="center", va="center", fontsize=8,
                    color="white" if abs(v) > 0.6 * lim else INK)
        half = self.side // 2
        ax.plot(half, half, marker="s", ms=19, mfc="none", mec=INK, mew=1)
        ax.set_title(title)
        ticks = range(self.side)
        ax.set(xticks=ticks, yticks=ticks, xticklabels=range(-half, half + 1),
               yticklabels=range(half, -half - 1, -1))
        ax.tick_params(length=0, labelsize=8.5)
        for sp in ax.spines.values():
            sp.set_visible(False)
        return im

    def plot_cell_maps(self):
        new = self.runs[self.version]
        ncol = 3 if self.old else 2
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(2, ncol, figsize=(3.5 * ncol, 7), squeeze=False,
                                     gridspec_kw={"wspace": 0.35, "hspace": 0.35})
            for row, (key, name) in zip(axes, [("brier", "Brier"), ("crps_mm", "CRPS")]):
                self.heat(row[0], self.skill_grid(new, "hrrr", key), SKILL_LIM, f"Raw HRRR, {name} skill")
                im = self.heat(row[1], self.skill_grid(new, "model", key), SKILL_LIM,
                               f"{self.version}, {name} skill")
                _slim_bar(fig, im, list(row[:2]), "Skill vs climatology", [-0.5, 0, 0.5])
                if self.old:
                    diff = self.skill_grid(new, "model", key) - self.skill_grid(self.runs[self.old], "model", key)
                    im2 = self.heat(row[2], diff, DIFF_LIM, f"Change from {self.old}", "{:+.2f}")
                    _slim_bar(fig, im2, row[2], "Change in skill", [-0.05, 0, 0.05])
            axes[1][0].set_xlabel("Cells east of the focal cell (outlined)")
            axes[1][0].set_ylabel("Cells north")
        return self.save(fig, "cell_skill")

    def plot_tail(self, ratios):
        off = self.offsets(0.3)
        with plt.rc_context(STYLE):
            fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.5, 4),
                                         gridspec_kw={"width_ratios": [1, 2.4], "wspace": 0.3})
            for i, name in enumerate(["scored", "training"]):
                for v in self.versions:
                    r, lo, hi, _ = ratios[(name, v)]
                    a1.vlines(i + off[v], lo, hi, color=self.color(v), lw=1.5)
                    a1.plot(i + off[v], r, "o", ms=7, color=self.color(v))
                    a1.annotate(f"{v}\n{r:.2f}", (i + off[v], lo), xytext=(0, -6), textcoords="offset points",
                                ha="center", va="top", fontsize=8.5, color=self.color(v))
            n_obs = [ratios[(name, self.version)][3] for name in ("scored", "training")]
            top = max(1.5, np.ceil(max(v[2] for v in ratios.values()) * 2) / 2)
            a1.axhline(1, color="#8a8a8a", lw=0.6)
            a1.set(xticks=[0, 1], xticklabels=[f"{self.season}\n{n_obs[0]} observed", f"Training\n{n_obs[1]} observed"],
                   xlim=(-0.5, 1.5), ylim=(0, top + 0.1), ylabel=f"Hours above {HEAVY:g} mm, model / observed")
            a1.set_title("Heavy-rain frequency, with 90% intervals\nfrom resampling whole days")
            a1.tick_params(axis="x", length=0)
            _range_frame(a1, y=[0, top])
            recs = {v: {(r["east"], r["north"]): r for r in self.runs[v]["by_cell"]["model"]} for v in self.versions}
            cells = sorted(recs[self.version], key=lambda c: recs[self.version][c]["obs_max_mm"])
            xs = np.arange(len(cells))
            for v in self.versions:
                r = [recs[v][c] for c in cells]
                a2.vlines(xs + off[v], [q["fcst_max_lo_mm"] for q in r], [q["fcst_max_hi_mm"] for q in r],
                          color=self.color(v), lw=1.5)
                a2.plot(xs + off[v], [q["fcst_max_mm"] for q in r], "o", ms=3.5, color=self.color(v))
            obs = [recs[self.version][c]["obs_max_mm"] for c in cells]
            a2.plot(xs, obs, "_", ms=11, mew=2, color=INK)
            top2 = max(max(obs), *(recs[v][c]["fcst_max_hi_mm"] for v in self.versions for c in cells))
            a2.set(xticks=xs, xlabel="Cell (east, north), sorted by the observed wettest hour",
                   ylabel=f"Wettest hour of {self.season} (mm)", ylim=(0, top2 * 1.05))
            a2.set_title("Each cell's wettest hour, observed (black) vs the draws' median and 5-95%")
            a2.set_xticklabels([f"{e:+d},{n:+d}" for e, n in cells], rotation=90, fontsize=7.5)
            a2.tick_params(axis="x", length=0)
            _range_frame(a2, y=[0, top2])
            _end_labels(a2, [(xs[-1], obs[-1], "observed", INK),
                             *[(xs[-1], recs[v][cells[-1]]["fcst_max_mm"], v, self.color(v)) for v in self.versions]])
        return self.save(fig, "tail")

    # Across cells

    def corr_by_distance(self):
        ok = ~np.isnan(self.val["obs"]).any(1)
        iu = np.triu_indices(self.n, 1)
        dist = np.round(_distances(self.side)[iu], 2)
        ds = np.unique(dist)

        def by_dist(a):
            # Hours with rain somewhere in the block, so shared dry hours don't inflate it
            a = a[(a >= WET).any(1)]
            with np.errstate(invalid="ignore", divide="ignore"):
                c = np.corrcoef(np.log1p(a).T)[iu]
            return np.array([np.nanmean(c[dist == d]) for d in ds])

        lines = {"observed": by_dist(self.val["obs"][ok])}
        for v in self.versions:
            lines[v] = np.mean([by_dist(self.val[v][i, ok]) for i in range(0, self.val[v].shape[0], 10)], axis=0)
        return ds, lines

    def plot_corr(self, ds, lines):
        names = [*self.versions, "observed"]
        with plt.rc_context(STYLE):
            fig, ax = plt.subplots(figsize=(6.5, 4))
            for n in names:
                ax.plot(ds, lines[n], "-", color=self.color(n), lw=1.8)
                ax.plot(ds[[0, -1]], lines[n][[0, -1]], "o", color=self.color(n), ms=4)
                ax.annotate(f"{lines[n][0]:.2f}", (ds[0], lines[n][0]), xytext=(-6, 0), textcoords="offset points",
                            ha="right", va="center", fontsize=8.5, color=self.color(n))
            ax.set(xlabel="Distance between cells (km)", ylabel="Correlation of log1p amounts",
                   ylim=(0, 1), xlim=(ds[0] - 1.8, ds[-1] + 0.5), yticks=[0, 0.5, 1])
            ax.set_title(f"How rain moves together across cells, hours with rain in the block, {self.season}")
            _range_frame(ax, x=[ds[0], ds[-1]], y=[0, 1])
            _end_labels(ax, [(ds[-1], lines[n][-1], f"{n} {lines[n][-1]:.2f}", self.color(n)) for n in names])
        return self.save(fig, "correlation")

    def storm_counts(self):
        ok = ~np.isnan(self.val["obs"]).any(1)
        k = np.arange(1, self.n + 1)
        out = {}
        for name, over in [("wet", lambda a: a >= WET), ("heavy", lambda a: a > HEAVY)]:
            n_obs = over(self.val["obs"][ok]).sum(1)
            out[(name, "observed")] = np.array([(n_obs >= i).sum() for i in k], float)
            for v in self.versions:
                n = over(self.val[v][:, ok]).sum(2)
                out[(name, v)] = np.array([(n >= i).sum(1).mean() for i in k])
        return k, out

    def plot_storms(self, k, counts):
        new = self.version
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"wspace": 0.3})
            for ax, name, title in [
                (axes[0], "wet", f"Hours with at least k cells wet (0.1 mm or more), {self.season}"),
                (axes[1], "heavy", f"Hours with at least k cells above {HEAVY:g} mm, {self.season}"),
            ]:
                for who in [*self.versions, "observed"]:
                    y = counts[(name, who)]
                    ax.step(k, np.where(y > 0.05, y, np.nan), where="mid", lw=1.8, color=self.color(who))
                ax.set(yscale="log", xlabel=f"k, of the {self.n} cells", ylabel="Hours (log scale)", ylim=(0.1, 5000))
                ax.set_title(title)
                _range_frame(ax, x=[1, self.n])
                # The two ends carry the message, so print them
                o, m = counts[(name, "observed")], counts[(name, new)]
                ax.annotate(f"k = 1: {m[0]:,.0f} drawn\nvs {o[0]:,.0f} observed", (1, max(m[0], o[0])),
                            xytext=(8, 4), textcoords="offset points", fontsize=8.5, color="#4a4a4a")
                drawn = f"{m[-1]:.1f}" if m[-1] >= 0.05 else "under 0.1"
                # Above the observed line where the drawn lines are far below it, otherwise below
                up = name == "wet"
                ax.annotate(f"k = {self.n}: {o[-1]:,.0f} observed\nvs {drawn} drawn", (self.n, max(o[-1], 0.1)),
                            xytext=(0, 12 if up else -10), textcoords="offset points", fontsize=8.5,
                            color="#4a4a4a", ha="right", va="bottom" if up else "top")
            ax = axes[0]
            mid = self.n // 2
            ax.annotate("observed", (mid + 1, counts[("wet", "observed")][mid]), xytext=(0, 8),
                        textcoords="offset points", color=INK, fontsize=9, ha="center")
            at = int(self.n * 0.6)
            for v in self.versions:
                up = v == new
                ax.annotate(v, (at + 1, counts[("wet", v)][at]), xytext=(0, 8 if up else -8),
                            textcoords="offset points", color=self.color(v), fontsize=9, ha="center",
                            va="bottom" if up else "top")
        return self.save(fig, "storm_size")

    def coverage(self):
        """Share of observations below, inside and above the draws' 5-95% range, for single cells and
        for the block mean."""
        ok = ~np.isnan(self.val["obs"]).any(1)
        obs = self.val["obs"][ok]
        bm = obs.mean(1)
        out = {}
        for v in self.versions:
            d = self.val[v][:, ok]
            lo, hi = np.quantile(d, [0.05, 0.95], axis=0)
            blo, bhi = np.quantile(d.mean(2), [0.05, 0.95], axis=0)
            out[v] = dict(cell_below=(obs < lo).mean(), cell_in=((obs >= lo) & (obs <= hi)).mean(),
                          cell_above=(obs > hi).mean(), block_below=(bm < blo).mean(),
                          block_in=((bm >= blo) & (bm <= bhi)).mean(), block_above=(bm > bhi).mean())
        return out

    def variogram(self):
        def score(ens, obs, w, p=0.5):
            iu = np.triu_indices(obs.shape[1], 1)
            vo = np.abs(obs[:, :, None] - obs[:, None, :])[:, iu[0], iu[1]] ** p
            out = []
            for t in range(obs.shape[0]):
                e = ens[:, t]
                ve = (np.abs(e[:, :, None] - e[:, None, :])[:, iu[0], iu[1]] ** p).mean(0)
                out.append((w[iu] * (vo[t] - ve) ** 2).sum())
            return float(np.mean(out))

        dist = _distances(self.side)
        w = 1 / np.where(dist > 0, dist / CELL_KM, 1)
        ok = ~np.isnan(self.val["obs"]).any(1)
        obs = self.val["obs"][ok]
        clim = self.train_d[self.version]["obs"]
        clim = clim[~np.isnan(clim).any(1)]
        clim = clim[self.rng.choice(len(clim), min(400, len(clim)), replace=False)][:, None, :]
        out = {v: score(self.val[v][:, ok], obs, w) for v in self.versions}
        out["raw HRRR"] = score(self.val["hrrr"][ok][None], obs, w)
        out["climatology"] = score(np.repeat(clim, len(obs), 1), obs, w)
        return out

    # Across time

    @staticmethod
    def lag_corr(a, times, lag):
        """Correlation of log1p amounts at the same cell `lag` hours apart. a is (time, cell)."""
        t = times.astype("datetime64[h]").astype(np.int64)
        idx = {h: i for i, h in enumerate(t)}
        pairs = [(i, idx[h + lag]) for i, h in enumerate(t) if h + lag in idx]
        i0, i1 = map(np.array, zip(*pairs))
        x, y = np.log1p(a[i0]).ravel(), np.log1p(a[i1]).ravel()
        ok = ~np.isnan(x) & ~np.isnan(y)
        return np.corrcoef(x[ok], y[ok])[0, 1]

    @staticmethod
    def spell_lengths(a, times):
        """Lengths of runs of wet hours at each cell, split at missing hours."""
        t = times.astype("datetime64[h]").astype(np.int64)
        breaks = np.r_[True, np.diff(t) != 1]
        out = []
        for c in range(a.shape[1]):
            run = 0
            for i in range(len(t)):
                if breaks[i] and run:
                    out.append(run)
                    run = 0
                if a[i, c] >= WET:
                    run += 1
                elif run:
                    out.append(run)
                    run = 0
            if run:
                out.append(run)
        return np.array(out)

    def time_stats(self):
        lags, L = [1, 2, 3, 6], np.arange(1, 11)
        t = self.val["time"]
        lag = {"observed": [self.lag_corr(self.val["obs"], t, k) for k in lags]}
        s = self.spell_lengths(self.val["obs"], t)
        spells = {"observed": np.array([(s >= l).mean() for l in L])}
        for v in self.versions:
            sub = range(0, self.val[v].shape[0], 20)
            lag[v] = [np.mean([self.lag_corr(self.val[v][i], t, k) for i in sub]) for k in lags]
            ss = np.concatenate([self.spell_lengths(self.val[v][i], t) for i in sub])
            spells[v] = np.array([(ss >= l).mean() for l in L])
        return lags, lag, L, spells

    def plot_time(self, lags, lag, L, spells):
        names = [*self.versions, "observed"]
        with plt.rc_context(STYLE):
            fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 4), gridspec_kw={"wspace": 0.5})
            for n in names:
                a1.plot(lags, lag[n], "-o", color=self.color(n), lw=1.8, ms=4)
                a2.step(L, np.where(spells[n] > 0, spells[n], np.nan), where="mid", color=self.color(n), lw=1.8)
            a1.set(xticks=lags, xlabel=f"Hours apart (successive HRRR runs, {LEAD_H} h lead)",
                   ylabel="Correlation of log1p amounts", ylim=(0, 0.65), yticks=[0, 0.2, 0.4, 0.6])
            a1.set_title(f"How long rain persists at a cell, {self.season}")
            _range_frame(a1, x=[1, 6], y=[0, 0.6])
            _end_labels(a1, [(6, lag[n][-1], n, self.color(n)) for n in names])
            a2.set(yscale="log", xticks=L, xlabel="Wet spell length (hours)",
                   ylabel="Share of spells this long or longer (log scale)")
            a2.set_title(f"Wet spells at a cell, {self.season}")
            _range_frame(a2, x=[1, 10])
            last = {n: spells[n][spells[n] > 0][-1] for n in names}
            _end_labels(a2, [(10, last[n], n, self.color(n)) for n in names])
        return self.save(fig, "time")

    # Diagnostics by HRRR amount

    def band_stats(self, d, nbhd):
        """Model / observed by HRRR band, each with a 90% interval from resampling whole days."""
        day = _days(d["time"])
        h, ok = d["hrrr"], ~np.isnan(d["obs"])
        edges = [(1e-6, 0.1), (0.1, 1), (1, 3), (3, 10), (10, np.inf)]
        masks = [ok & (h < 1e-6) & (nbhd < NBHD_WET), ok & (h < 1e-6) & (nbhd >= NBHD_WET),
                 *[ok & (h >= lo) & (h < hi) for lo, hi in edges]]
        idx = _boot_idx(day, self.rng)
        out = []
        for label, m in zip(self.BANDS, masks):
            o = np.where(m, d["obs"], np.nan)
            x = np.where(m, d["draws"], np.nan)
            per = {"n": m.sum(1), "o_wet": (o >= WET).sum(1), "o_amt": np.where(o >= WET, o, 0).sum(1),
                   "o_hv": (o > HEAVY).sum(1), "x_wet": (x >= WET).sum(2).mean(0),
                   "x_amt": np.where(x >= WET, x, 0).sum(2).mean(0), "x_hv": (x > HEAVY).sum(2).mean(0)}
            days = {k: np.bincount(day, v.astype(float), minlength=idx.shape[1]) for k, v in per.items()}

            def ratios(dd):
                return {"p": dd["x_wet"] / dd["o_wet"],
                        "mean": (dd["x_amt"] / dd["x_wet"]) / (dd["o_amt"] / dd["o_wet"]),
                        "heavy": (dd["x_hv"] / dd["x_wet"]) / (dd["o_hv"] / dd["o_wet"])}

            with np.errstate(divide="ignore", invalid="ignore"):
                tot = {k: v.sum() for k, v in days.items()}
                boot = ratios({k: v[idx].sum(1) for k, v in days.items()})
                ci = {k: np.nanpercentile(np.where(np.isfinite(b), b, np.nan), [5, 95]) for k, b in boot.items()}
                out.append(dict(label=label, hours=int(tot["n"]), heavy_days=int((days["o_hv"] > 0).sum()),
                                est=ratios(tot), ci=ci, p=(tot["x_wet"] / tot["n"], tot["o_wet"] / tot["n"]),
                                mean=(tot["x_amt"] / tot["x_wet"], tot["o_amt"] / tot["o_wet"]),
                                heavy=(tot["x_hv"] / tot["x_wet"], tot["o_hv"] / tot["o_wet"])))
        return out

    def plot_bands(self, train, val):
        """Training is the main series (about twice the storms of the scored season); the scored
        season is the check."""
        panels = [("p", "Chance of rain"), ("mean", "Wet-hour mean"),
                  ("heavy", f"Share of wet hours above {HEAVY:g} mm")]
        xs = np.arange(len(self.BANDS))
        off = self.offsets(0.22)
        series = [(train[v], self.color(v), off[v] - 0.11, True) for v in self.versions]
        series.append((val[self.version], NEW_COLOR, off[self.version] + 0.11 + (0.11 if self.old else 0), False))
        # y range in powers of 2 that covers the data, capped at 1/32 to 32
        vals = np.array([x for st, *_ in series for s in st for k, _ in panels
                         for x in (s["est"][k], *s["ci"][k])], float)
        vals = vals[np.isfinite(vals) & (vals > 0)]
        e_lo = int(np.clip(np.floor(np.log2(vals.min())), -5, -1))
        e_hi = int(np.clip(np.ceil(np.log2(vals.max())), 1, 5))
        y_lo, y_hi = 2.0 ** e_lo, 2.0 ** e_hi
        ticks = [2.0 ** e for e in range(e_lo, e_hi + 1)]
        with plt.rc_context(STYLE):
            fig, axes = plt.subplots(1, 3, figsize=(16, 4.6), sharey=True, gridspec_kw={"wspace": 0.1})
            for ax, (key, title) in zip(axes, panels):
                ax.axhline(1, color="#8a8a8a", lw=0.6)
                for st, c, dx, filled in series:
                    est = np.array([s["est"][key] for s in st], float)
                    lo, hi = np.array([s["ci"][key] for s in st], float).T
                    alpha = 1 if filled else 0.6
                    ax.vlines(xs + dx, np.clip(lo, y_lo, y_hi), np.clip(hi, y_lo, y_hi), color=c, lw=1.2, alpha=alpha)
                    ax.plot(xs + dx, np.clip(est, y_lo, y_hi), "o", ms=6, color=c, mfc=c if filled else "white", mew=1.2)
                    # triangles where an interval runs past the axis
                    ax.plot((xs + dx)[hi > y_hi], np.full((hi > y_hi).sum(), y_hi), "^", ms=5, color=c, alpha=alpha)
                    ax.plot((xs + dx)[lo < y_lo], np.full((lo < y_lo).sum(), y_lo), "v", ms=5, color=c, alpha=alpha)
                ax.set_yscale("log")
                ax.set(xticks=xs, ylim=(y_lo / 1.15, y_hi * 1.15), yticks=ticks)
                ax.set_yticklabels([f"{t:g}" if t >= 0.25 else f"1/{1 / t:g}" for t in ticks])
                ax.minorticks_off()
                ax.set_xticklabels(self.BANDS, fontsize=8.5)
                ax.tick_params(axis="x", length=0)
                ax.set_title(title)
                _range_frame(ax, y=[y_lo, y_hi])
            axes[2].set_xticklabels([f"{b}\n{s['heavy_days']} d" for b, s in zip(self.BANDS, train[self.version])],
                                    fontsize=8.5)
            axes[0].set_ylabel("Model / observed (log scale, 1 is right)")
            axes[1].set_xlabel("HRRR amount at the cell (mm)")
            keys = [(f"{v}, training", self.color(v)) for v in self.versions]
            keys.append((f"{self.version}, {self.season} (open)", NEW_COLOR))
            for i, (text, c) in enumerate(keys):
                axes[0].text(0.03, 0.98 - 0.07 * i, text, color=c, transform=axes[0].transAxes, fontsize=9, va="top")
        return self.save(fig, "hrrr_bands")

    @staticmethod
    def band_table(stats):
        rows = [[s["label"].replace("\n", " "), f"{s['hours']:,}", f"{s['heavy_days']}",
                 f"{s['p'][0]:.3f} / {s['p'][1]:.3f}", f"{s['mean'][0]:.2f} / {s['mean'][1]:.2f}",
                 f"{s['heavy'][0]:.3f} / {s['heavy'][1]:.3f}"] for s in stats]
        return results._table(["HRRR (mm)", "hours", "days with heavy rain", "chance of rain", "wet-hour mean (mm)",
                               f"share of wet hours > {HEAVY:g} mm"], rows)

    # Tables and text

    def score_tables(self):
        """Focal and whole-block scores in the v0 and v1 order: Brier, CRPS, heavy-rain CRPS, then
        their skills, with the reference forecasts before the models."""
        keys = ["brier", "crps_mm", "heavy_crps_mm"]
        header = ["forecast", "Brier", "CRPS (mm)", f"heavy-rain CRPS, > {HEAVY:g} mm (mm)", "Brier skill",
                  "CRPS skill", "heavy-rain CRPS skill"]

        def row(label, r, clim):
            return [label, f"{r['brier']:.4f}", f"{r['crps_mm']:.3f}", f"{r['heavy_crps_mm']:.4f}",
                    *["0" if r is clim else f"{1 - r[k] / clim[k]:+.3f}" for k in keys]]

        out = {}
        for scale in ("focal", "domain"):
            s = {v: self.runs[v]["scores"][scale] for v in self.versions}
            clim = s[self.version]["climatology"]
            rows = [row("climatology", clim, clim), row("raw HRRR", s[self.version]["hrrr"], clim)]
            if scale == "focal":
                base = _v1_baseline(LEAD_H)
                if base:
                    rows.append(row(f"{V1_BASELINE} (this cell alone)", base, clim))
            rows += [row(v, s[v]["model"], clim) for v in self.versions]
            m = s[self.version]["model"]
            out[scale] = (results._table(header, rows), f"{m['n']:,} hours, {m['n_heavy']} of them above "
                          f"{HEAVY:g} mm, wettest {m['obs_max_mm']:.1f} mm.")
        return out

    def over_twice_max(self):
        """Share of draws whose wettest hour at a cell is more than twice that cell's observed wettest
        hour, for the focal cell and over all cells. Flags a runaway tail."""
        obs_max = np.nanmax(self.val["obs"], 0)
        out = {}
        for v in self.versions:
            over = np.nanmax(self.val[v], 1) > 2 * obs_max
            out[v] = (over[:, self.focal].mean(), over.mean())
        return out

    def largest_table(self, over):
        """Same layout as v0's largest hourly amounts, for the focal cell and the whole block."""
        def typical(r):
            return f"{r['fcst_max_mm']:.1f} ({r['fcst_max_lo_mm']:.1f}-{r['fcst_max_hi_mm']:.1f})"

        f = {v: self.runs[v]["scores"]["focal"] for v in self.versions}
        b = {v: self.runs[v]["scores"]["domain"] for v in self.versions}
        new = self.version
        rows = [["Observed", f"{f[new]['model']['obs_max_mm']:.1f}", "", "", f"{b[new]['model']['obs_max_mm']:.1f}",
                 "", ""],
                ["Raw HRRR", f"{f[new]['hrrr']['fcst_max_mm']:.1f}", f"{f[new]['hrrr']['fcst_largest_mm']:.1f}", "",
                 f"{b[new]['hrrr']['fcst_max_mm']:.1f}", f"{b[new]['hrrr']['fcst_largest_mm']:.1f}", ""]]
        base = _v1_baseline(LEAD_H)
        if base:
            rows.append([f"{V1_BASELINE} (this cell alone)", typical(base), f"{base['fcst_largest_mm']:.1f}",
                         "", "", "", ""])
        for v in self.versions:
            rows.append([v, typical(f[v]["model"]), f"{f[v]['model']['fcst_largest_mm']:.1f}", f"{over[v][0]:.1%}",
                         typical(b[v]["model"]), f"{b[v]['model']['fcst_largest_mm']:.1f}", f"{over[v][1]:.1%}"])
        rows.append(["Climatology", "", f"{f[new]['climatology']['fcst_largest_mm']:.1f}", "", "",
                     f"{b[new]['climatology']['fcst_largest_mm']:.1f}", ""])
        return results._table(["", "focal, typical max (mm)", "focal, largest (mm)",
                               "focal, draws above 2x observed max", "block, typical max (mm)", "block, largest (mm)",
                               "block, draws above 2x observed max"], rows)

    def summary(self, h, ratios, lines, lag, cov):
        def interval(lo, hi):
            return f"{lo:+.3f} to {hi:+.3f}"

        def verdict(lo, hi):
            return "larger than chance" if lo > 0 or hi < 0 else "within chance"

        new, old, day = self.version, self.old, h["day"]
        out = []
        for key, name, score in [("brier", "Brier", "brier"), ("crps", "CRPS", "crps_mm")]:
            # Levels from the harness scores (all draws), so they match the tables; intervals from the
            # saved draws
            dom = {v: self.runs[v]["scores"]["domain"] for v in self.versions}
            sk = {v: 1 - dom[v]["model"][score] / dom[v]["climatology"][score] for v in self.versions}
            line = f"- **Per-cell {name} skill is {sk[new]:.3f}**"
            if old:
                _, (lo, hi) = _boot_skill_change(h[f"{key} {new}"], h[f"{key} {old}"], h[f"{key} clim"], day,
                                                 self.rng)
                line += (f", against {sk[old]:.3f} for {old}. The change is {sk[new] - sk[old]:+.3f} "
                         f"(90% interval {interval(lo, hi)}), {verdict(lo, hi)}.")
            out.append(line if old else line + ".")
        sk = 1 - h[f"block {new}"].sum() / h["block clim"].sum()
        _, (rlo, rhi) = _boot_ratio(h[f"block {new}"], h["block clim"], day, self.rng)
        slo, shi = 1 - rhi, 1 - rlo
        head = "worse than" if shi < 0 else "no better than" if slo < 0 else "better than"
        c = cov[new]
        line = (f"- **The block mean is {head} climatology.** Its skill is {sk:+.3f} (90% interval "
                f"{interval(slo, shi)}), where above 0 is the target. {c['block_in']:.0%} of hours fall inside the "
                f"draws' 90% range against a target of 90%. {c['block_below']:.0%} fall below it"
                + (", mostly dry hours where the draws still put rain somewhere," if c["block_below"] >= 0.05 else "")
                + f" and {c['block_above']:.0%} above it.")
        if old:
            d, (lo, hi) = _boot_skill_change(h[f"block {new}"], h[f"block {old}"], h["block clim"], day, self.rng)
            line += f" The change from {old} is {d:+.3f} ({interval(lo, hi)}), {verdict(lo, hi)}."
        out.append(line)
        r, lo, hi, _ = ratios[("scored", new)]
        tr, tlo, thi, _ = ratios[("training", new)]
        rules = " Training rules out 1." if thi < 1 or tlo > 1 else ""
        out.append(f"- **Heavy hours are {r:.2f} times the observed count** above {HEAVY:g} mm in {self.season} "
                   f"(90% interval {lo:.2f} to {hi:.2f}) and {tr:.2f} times in training ({tlo:.2f} to {thi:.2f}), "
                   f"where 1 is the target.{rules} {self.season}'s heavy hours come from few storms, so its interval "
                   "is wide.")
        # within 0.05 of observed counts as a match
        cells_low = lines[new][0] < lines["observed"][0] - 0.05
        hours_low = lag[new][0] < lag["observed"][0] - 0.05
        head = {(True, True): "Cells and hours move together less than observed.",
                (False, True): "Cells move together as observed, but hours less so.",
                (True, False): "Hours move together as observed, but cells less so.",
                (False, False): "Cells and hours move together as observed."}[(cells_low, hours_low)]
        out.append(f"- **{head}** Rain at cells {CELL_KM:g} km apart "
                   f"correlates at {lines[new][0]:.2f} in the draws against {lines['observed'][0]:.2f} observed, and "
                   f"from one hour to the next at {lag[new][0]:.2f} against {lag['observed'][0]:.2f}.")
        return "\n".join(out)

    def scorecard(self, ratios, counts, lines, lag, spells, cov):
        half = self.n // 2 + 1
        header = ["version", f"hours > {HEAVY:g} mm", "hours with rain in the block", f"hours with {half}+ cells wet",
                  f"correlation at {CELL_KM:g} km", "lag-1 correlation", "wet spells of 3 h or more",
                  "inside 90% range, single cell", "inside 90% range, block mean"]
        rows = []
        for v in reversed(self.versions):
            with np.errstate(divide="ignore", invalid="ignore"):
                r = [ratios[("scored", v)][0], counts[("wet", v)][0] / counts[("wet", "observed")][0],
                     counts[("wet", v)][half - 1] / counts[("wet", "observed")][half - 1],
                     lines[v][0] / lines["observed"][0], lag[v][0] / lag["observed"][0],
                     spells[v][2] / spells["observed"][2]]
            rows.append([v, *[f"{x:.2f}" for x in r], f"{cov[v]['cell_in']:.2f}", f"{cov[v]['block_in']:.2f}"])
        rows.append(["target", *["1"] * 6, "0.90", "0.90"])
        return results._table(header, rows)

    def coverage_table(self, cov):
        keys = ("cell_below", "cell_in", "cell_above", "block_below", "block_in", "block_above")
        rows = [[v, *[f"{cov[v][k]:.3f}" for k in keys]] for v in reversed(self.versions)]
        rows.append(["target", "0.05", "0.90", "0.05", "0.05", "0.90", "0.05"])
        return results._table(["version", "single cell, below", "single cell, inside", "single cell, above",
                               "block mean, below", "block mean, inside", "block mean, above"], rows)

    def block_table(self, h, vs):
        clim_b = h["block clim"].sum()
        rows = [["climatology", f"{h['block clim'].mean():.3f}", "0", f"{vs['climatology']:.2f}", "0"],
                ["raw HRRR", "", "", f"{vs['raw HRRR']:.2f}", f"{1 - vs['raw HRRR'] / vs['climatology']:+.3f}"]]
        rows += [[v, f"{h[f'block {v}'].mean():.3f}", f"{1 - h[f'block {v}'].sum() / clim_b:+.3f}",
                  f"{vs[v]:.2f}", f"{1 - vs[v] / vs['climatology']:+.3f}"] for v in self.versions]
        return results._table(["forecast", "block-mean CRPS (mm)", "skill", "variogram score", "skill"], rows)

    def fit_health(self):
        stats, worst = self.run["sampler"], self.run["fit_health"]
        return (f"Worst R-hat {worst['max_rhat']:.4f}, smallest bulk ESS {worst['min_ess_bulk']:.0f} and tail "
                f"ESS {worst['min_ess_tail']:.0f} across {len(self.run.get('fit_summary', [None])) - 1} parameters. "
                f"{stats['divergences']} divergences, {stats['max_treedepth_draws']} draws at the max tree depth, "
                f"{stats['leapfrog_per_draw']:g} leapfrog steps per draw. Fit "
                f"{stats.get('fit_seconds', 0) / 60:.0f} min, predict {stats.get('predict_seconds', 0) / 60:.1f} min.")

    def write(self):
        new, old, season, side = self.version, self.old, self.season, self.side
        h = self.per_hour()
        ratios = self.heavy_ratios()
        ds, lines = self.corr_by_distance()
        k, counts = self.storm_counts()
        cov = self.coverage()
        vs = self.variogram()
        lags, lag, L, spells = self.time_stats()
        tables = self.score_tables()
        # A quick run scores the validation window too
        nb_val = _neighbourhood(new, "validation" if self.kind == "quick" else self.kind, self.val["time"], side)
        nb_train = _neighbourhood(new, "train", self.train_d[new]["time"], side)
        bands_val = {v: self.band_stats(self.val_d[v], nb_val) for v in self.versions}
        bands_train = {v: self.band_stats(self.train_d[v], nb_train) for v in self.versions}

        notes = results._load_notes()["versions"].get(new, {})
        block = self.run["block"]
        compare = f", with {old} (the version it modifies) for comparison" if old else ""
        key = (f"In every figure, black is observed, teal is {new} and blue is {old}, as in the v1 reports."
               if old else f"In every figure, black is observed and teal is {new}, as in the v1 reports.")
        s = [
            f"# {new} {self.kind} report",
            "[← All results](../README.md)",
            f"**{notes['description']}.** {notes.get('takeaways', '')}".strip() if notes.get("description") else "",
            f"Generated {self.run['generated']}. Fitted on {_fmt_windows(self.run['train_windows'])} over a {side} x "
            f"{side} block of cells around the focal cell at lead {', '.join(map(str, block['lead_time_h']))} h; "
            f"scored on {_fmt_windows(self.run['scored_windows'])}{compare}. {key} All scores are for {season} "
            "unless marked training.",
            "## Summary",
            self.summary(h, ratios, lines, lag, cov),
            f"Intervals come from resampling whole days of {season}, so storms that span many cells and hours count "
            "once per day rather than once per hour.",
            "### Scorecard",
            "Each column is model over observed, so 1 is right, except the last two, where 0.90 is right. The first "
            "three are counts of hours, the next three how strongly rain at nearby cells and successive hours moves "
            "together.",
            self.scorecard(ratios, counts, lines, lag, spells, cov),
            "## Fit health",
            self.fit_health(),
            "## Scores",
            "### Focal cell",
            f"The focal cell at {LEAD_H} h, with {V1_BASELINE} (fitted to this cell alone) for comparison. Skill is "
            f"against climatology, where 0 is no better and 1 is perfect. {tables['focal'][1]}",
            tables["focal"][0],
            "### Whole block",
            f"All {self.n} cells pooled. {tables['domain'][1]}",
            tables["domain"][0],
            "### Largest hours",
            "Typical max is the median (and 5-95% range) of each draw's wettest hour, comparable to the observed "
            "wettest hour. Largest is the biggest value in any draw, and for climatology the wettest training hour. "
            f"For the block, both are over all {self.n} cells. The last column of each pair is the share of draws "
            "whose wettest hour at a cell is more than twice that cell's observed wettest hour, which flags a "
            "runaway tail (30% for v2.1). It comes from the 200 saved draws, the rest from all draws.",
            self.largest_table(self.over_twice_max()),
            "## Per cell",
            f"Skill against climatology at each cell of the {side} x {side} block, with the focal cell outlined and "
            "north up. Blue is better than climatology and red worse. The scale is fixed at -0.5 to +0.5 in every "
            "report, so maps from different versions can be compared directly."
            + (" Versions differ by a few hundredths, which this scale can't show, so the right-hand maps give the "
               f"change from {old} on their own fixed scale of -0.05 to +0.05." if old else ""),
            f"![Skill by cell]({self.plot_cell_maps()})",
            "### Heavy rain",
            f"The left panel shows the draws' count of hours above {HEAVY:g} mm over the observed count, where 1 is "
            "right, with 90% intervals from resampling whole days. The right panel shows each cell's wettest hour "
            f"of {season} against the draws' wettest hour at that cell.",
            f"![Heavy rain]({self.plot_tail(ratios)})",
            "## Across cells",
            "These are what a spatial copula should improve. A version without one draws each cell independently "
            "given the forecasts, so its draws only move together through the shared HRRR and radar inputs.",
            "### How rain moves together",
            "Correlation of log1p amounts between two cells, by the distance between them, over the hours with rain "
            "somewhere in the block.",
            f"![Correlation by distance]({self.plot_corr(ds, lines)})",
            "### Storm size",
            f"Hours with at least k of the {self.n} cells wet or heavy at once. Independent draws scatter rain over "
            "a few cells at a time, so they have too many hours with rain at one or two cells and too few with rain "
            "across the block.",
            f"![Storm size]({self.plot_storms(k, counts)})",
            "### Spread",
            "How often the observation falls below, inside and above the draws' 90% range. Rain can't fall below 0 "
            "and most hours are dry, so a single cell's 5th percentile is nearly always 0 and almost nothing falls "
            "below it. For single cells the check is the share above. The block mean can miss on both sides. It "
            "falls below the range in dry hours when the draws nearly always put a little rain somewhere in the "
            "block, and above it in storms when the draws can't produce rain across the whole block at once.",
            self.coverage_table(cov),
            "### Block mean and variogram score",
            f"The block mean is the rain over the whole {self.n * CELL_KM ** 2:g} km² block each hour. The watershed "
            "itself is only 9.6 km², about one cell, so the focal-cell scores already stand for it. The block mean "
            "matters for larger catchments and grows with the block. The variogram score (Scheuerer and Hamill "
            "2015) compares how different each pair of cells is in the draws and in the observations, weighted by "
            "one over the distance between them. Both skills are against climatology, whose members are whole "
            "observed hours and so have the right spatial pattern by construction.",
            self.block_table(h, vs),
            "## Across time",
            f"Successive hours at a cell, from successive HRRR runs at the {LEAD_H} h lead. These are what a copula "
            "across time should improve.",
            f"![Across time]({self.plot_time(lags, lag, L, spells)})",
            "## Diagnostics",
            "### By HRRR amount",
            "Why the model misfits, rather than how well it scores. Model over observed for three parts of the "
            "forecast, split by the HRRR amount at the cell, on a log scale where 1 is right, with 90% intervals "
            f"from resampling whole days. Training is the main series, since it has about twice the storms of "
            f"{season}, and {season} (open) is the check. Training is where the model was fitted, so misfit there "
            "won't go away with more data.",
            f"Hours where HRRR is dry at the cell are split by the largest HRRR amount within {NBHD_CELLS} cells "
            f"({NBHD_CELLS * CELL_KM:g} km) in the same hour, the neighbourhood v2.4 uses. \"Rain nearby\" means at "
            f"least {NBHD_WET:g} mm there, so HRRR has a storm close by. \"Dry nearby\" means none, so any rain is a "
            "storm HRRR missed. The day counts under the right-hand panel are the training days with an observed "
            "heavy hour in each band. Few storms sit behind those points, so a single storm can move them a long "
            "way.",
            f"![By HRRR amount]({self.plot_bands(bands_train, bands_val)})",
            "<details><summary>Values behind the figure, training</summary>",
            "Each column is model / observed.",
            self.band_table(bands_train[new]),
            "</details>",
            f"<details><summary>Values behind the figure, {season}</summary>",
            self.band_table(bands_val[new]),
            "</details>",
        ]
        path = self.out_dir / f"{self.kind}.md"
        path.write_text("\n\n".join(x for x in s if x) + "\n")
        print(f"Saved report to {path}")
        return path


def write_report(version: str, kind: str = "validation"):
    """Write results/<version>/<kind>.md from the run's saved files."""
    out_dir = results.version_dir(version)
    for old in (out_dir / "images").glob(f"*_{kind}.png"):
        old.unlink()
    return _Report(version, kind).write()
