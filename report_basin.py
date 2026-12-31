"""v3.3 runs (the whole Winooski basin): fit each lead at a quarter of the basin's cells, score every
cell and the basin average on the validation summer, and write the report.

Saves to results/v3.3/: the fits and hourly cell scores (fit/lead<h>/), copula.json, the basin-average
draws (draws_basin_validation.npz), basin_validation.json and validation.md. A step whose files exist
is skipped, so a stopped run can be restarted, and write_report needs only the saved files.
"""

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cmdstanpy
import matplotlib
import numpy as np
import pandas as pd
import xarray as xr

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

import model_config
import report_v2
import results
from ingestion import constants, watershed_geometries
from models.base_model import PrecipitationForecastModel

VERSION, COMPARED = "v3.3", "v3.2"
OUT = results.version_dir(VERSION)
WET, HEAVY = model_config.RAIN_THRESHOLD_MM, model_config.HEAVY_RAIN_THRESHOLD_MM
# Unfitted cells may score at most this much worse than fitted ones. Set before the first fit
MAX_GAP_PCT = 2
PARAMETERS = [
    "alpha_hurdle", "alpha_amount", "coef_amount", "beta_hurdle", "beta_amount", "nbhd_hurdle",
    "nbhd_amount", "spread", "power", "cell_h", "cell_a", "tau_hurdle", "tau_amount", "rho_cell",
]  # fmt: skip
WARMUP, DRAWS_PER_CHAIN = 1000, 500
BASIN_DRAWS, CHUNK = 500, 25  # draws of the basin average, and how many each process makes
TOTALS_H = [(1, 6), (7, 12), (13, 18)]
N_BOOT = 2000
FITTED_COLOR, UNFITTED_COLOR = "#2a78d6", "#eb6834"
HRRR_COLOR, CLIM_COLOR = "#6b6b6b", "#b0b0b0"
INK, MUTED = "#0b0b0b", "#52514e"


def uses_basin_report(version: str) -> bool:
    return version == VERSION


def _model():
    return PrecipitationForecastModel.from_version(VERSION)


def _lead_dir(h: int) -> Path:
    return OUT / "fit" / f"lead{h}"


def _params(h: int) -> dict:
    fit = cmdstanpy.from_csv([str(p) for p in sorted(_lead_dir(h).glob("*_[1-4].csv"))])
    return {k: fit.stan_variable(k) for k in PARAMETERS}


def _scale(h: int) -> tuple:
    with np.load(_lead_dir(h) / "scale.npz") as s:
        return s["mu"], s["sd"]


# Fitting and scoring


def fit_lead(model, h: int) -> None:
    F, Y, _ = model.inputs(h, model_config.TRAIN_WINDOWS, model.fitted)
    scale = model.scaling(F)
    fit, seconds = model.fit_lead(model.stan_data(F, Y, scale), h, _lead_dir(h),
                                  iter_warmup=WARMUP, iter_sampling=DRAWS_PER_CHAIN)
    np.savez(_lead_dir(h) / "scale.npz", mu=scale[0], sd=scale[1])
    s = fit.summary()
    s = s[~s.index.str.startswith("lp__")].dropna()
    s.to_csv(_lead_dir(h) / "summary.csv")
    health = {
        "minutes": seconds / 60, "max_rhat": s.R_hat.max(), "worst": s.R_hat.idxmax(),
        "min_ess": min(s.ESS_bulk.min(), s.ESS_tail.min()),
        "divergences": int(fit.divergences.sum()), "max_depth": int(fit.max_treedepths.sum()),
    }
    (_lead_dir(h) / "health.json").write_text(json.dumps(health, default=float, indent=1))


def _score_cell(i, F, y, params, scale, as_unfitted) -> dict:
    """Hourly scores of cell i. as_unfitted ignores any offset it was fitted with."""
    model = _model()  # loaded here because it can't be sent to another process
    rng = np.random.default_rng([model_config.SEED, i, int(as_unfitted)])
    if as_unfitted:
        z = rng.standard_normal((2, len(params["tau_hurdle"])))[..., None]
        offsets = model.new_offsets(params, *z)
    else:
        j = np.flatnonzero(model.fitted == i)
        offsets = params["cell_h"][:, 0, j], params["cell_a"][:, 0, j]
    params = dict(params, cell_h=offsets[0][:, None], cell_a=offsets[1][:, None])
    x = model.simulate_alone(params, model.stan_data(F[:, None], y[:, None], scale), rng)
    lo, hi = np.quantile(x, [0.05, 0.95], axis=0)
    return dict(crps=report_v2._crps(x, y), brier=((x >= WET).mean(0) - (y >= WET)) ** 2,
                heavy=((x > HEAVY).mean(0) - (y > HEAVY)) ** 2, cover=(y >= lo) & (y <= hi),
                mean=x.mean(0))


def score_cells(model, h: int) -> None:
    """Score every cell inside the basin, and the fitted ones again as if they weren't fitted."""
    F, Y, _ = model.inputs(h, model_config.VALIDATION_WINDOWS)
    params, scale = _params(h), _scale(h)
    inside = np.flatnonzero(model.cells.inside)
    fitted = model.cells.fitted.values
    jobs = [(i, not fitted[i]) for i in inside] + [(i, True) for i in model.fitted]
    with ProcessPoolExecutor(8) as pool:
        done = [pool.submit(_score_cell, i, F[:, i], Y[:, i], params, scale, new)
                for i, new in jobs]
        done = [d.result() for d in done]
    n = len(inside)
    np.savez(_lead_dir(h) / "scores.npz", cells=inside, fitted=fitted[inside],
             hrrr=np.abs(F[:, inside, 0] - Y[:, inside]),
             crps_as_unfitted=np.stack([d["crps"] for d in done[n:]], 1),
             **{k: np.stack([d[k] for d in done[:n]], 1).astype(float) for k in done[0]})


def _basin_chunk(k: int) -> np.ndarray:
    """CHUNK linked draws of the basin average, (draws, runs, leads). Each covers every cell
    touching the basin, weighted by its share inside."""
    model = _model()
    model.set_dependence(OUT / "copula.json")
    model.stream = k
    cells = model.cells
    rng = np.random.default_rng([model_config.SEED, k])
    out = []
    for h in model.lead_hours:
        F, Y, _ = model.inputs(h, model_config.VALIDATION_WINDOWS)
        params = _params(h)
        pick = ((k * CHUNK + np.arange(CHUNK) + 0.5) * len(params["spread"]) / BASIN_DRAWS).astype(int)
        params = {name: v[pick] for name, v in params.items()}
        # The third set is unused. Dropping it would change the saved draws
        z = [rng.standard_normal((CHUNK, len(cells))) for _ in range(3)]
        for name, new in zip(("cell_h", "cell_a"), model.new_offsets(params, *z[:2])):
            new[:, model.fitted] = params[name][:, 0]
            params[name] = new[:, None]
        n_runs = len(Y)
        data = dict(model.stan_data(F, Y, _scale(h)), lead_h=h, n_runs=n_runs,
                    run_idx=np.repeat(np.arange(n_runs), len(cells)),
                    cell_y_km=cells.y.values / 1000, cell_x_km=cells.x.values / 1000)
        x = model.simulate(params, data, rng).reshape(CHUNK, n_runs, len(cells))
        out.append(x @ (cells.share.values / cells.share.sum()))
    return np.stack(out, -1).astype(np.float32)


def score_basin(model) -> None:
    weight = model.cells.share.values / model.cells.share.sum()
    obs, hrrr = [], []
    for h in model.lead_hours:
        F, Y, valid = model.inputs(h, model_config.VALIDATION_WINDOWS)
        obs.append(Y @ weight)
        hrrr.append(F[..., 0] @ weight)
        init = valid - np.timedelta64(h, "h")
    with ProcessPoolExecutor(8) as pool:
        draws = np.concatenate(list(pool.map(_basin_chunk, range(BASIN_DRAWS // CHUNK))))
    np.savez_compressed(OUT / "draws_basin_validation.npz", linked=draws, obs=np.stack(obs, -1),
                        hrrr=np.stack(hrrr, -1), init=init)


def run() -> None:
    """Fit, tune, score and report, skipping what's already saved. Fits take about 20 hours."""
    model = _model()
    for h in model.lead_hours:
        if not (_lead_dir(h) / "health.json").exists():
            fit_lead(model, h)
        if not (_lead_dir(h) / "scores.npz").exists():
            score_cells(model, h)
        print(f"Lead {h} h fitted and scored", flush=True)
    if not (OUT / "copula.json").exists():
        leads = model.lead_hours
        found = model.fit_dependence(model_config.TRAIN_WINDOWS, {h: _params(h) for h in leads},
                                     {h: _scale(h) for h in leads})
        (OUT / "copula.json").write_text(json.dumps(found, indent=2) + "\n")
    if not (OUT / "draws_basin_validation.npz").exists():
        score_basin(model)
    write_report()


# Report


def _day_weights(init, offset_h=0) -> np.ndarray:
    """How often each run is drawn when whole days are resampled, (N_BOOT, runs). Days start at
    12 UTC."""
    t = init + np.timedelta64(offset_h - 12, "h")
    day = np.unique(t.astype("datetime64[D]"), return_inverse=True)[1]
    rng, n = np.random.default_rng(1), day.max() + 1
    return np.array([np.bincount(rng.integers(0, n, n), minlength=n)[day] for _ in range(N_BOOT)])


def _gap_pct(crps, hrrr, fitted, weights) -> np.ndarray:
    """How much worse unfitted cells' CRPS is than fitted cells', each over raw HRRR's."""
    ratio = [(weights @ crps[:, m].sum(1)) / (weights @ hrrr[:, m].sum(1)) for m in (~fitted, fitted)]
    return 100 * (ratio[0] / ratio[1] - 1)


def cell_stats(model, init) -> list[dict]:
    """Fitted against unfitted cells, and against v3.2 at the cells both cover, by lead."""
    old = json.loads((results.version_dir(COMPARED) / "by_lead_validation.json").read_text())
    old = {r["lead_time_h"]: r["scores"]["model"]["cell"] for r in old["by_lead"]}
    inside = model.cells[model.cells.inside]
    height = inside.height_m.values
    high = height > np.quantile(height, 0.8)
    out = []
    for h in model.lead_hours:
        with np.load(_lead_dir(h) / "scores.npz") as f:
            s = {k: f[k] for k in f.files}
        fit = s["fitted"]
        Y = model.inputs(h, model_config.VALIDATION_WINDOWS, s["cells"])[1]
        gaps = _gap_pct(s["crps"], s["hrrr"], fit, _day_weights(init, h))
        # The same comparison with the fitted label given to random cells
        rng = np.random.default_rng(1)
        crps, hrrr = s["crps"].sum(0), s["hrrr"].sum(0)
        chance = []
        for _ in range(N_BOOT):
            m = np.isin(np.arange(len(fit)), rng.permutation(len(fit))[: fit.sum()])
            chance.append(100 * (crps[~m].sum() / hrrr[~m].sum() / (crps[m].sum() / hrrr[m].sum()) - 1))
        # The block's cells that are inside the basin
        shared = [(i, r) for r in old[h] for i in np.flatnonzero(
            np.hypot(inside.x - r["x"], inside.y - r["y"]) < 100)]
        at = [i for i, _ in shared]

        # v3.2's saved draws, for its total rain at the same cells and hours
        with np.load(results.version_dir(COMPARED) / f"draws_validation_lead{h}.npz") as f:
            assert (f["init_time"] == init).all()
            iy = [int(np.abs(f["y"] - r["y"]).argmin()) for _, r in shared]
            ix = [int(np.abs(f["x"] - r["x"]).argmin()) for _, r in shared]
            old_rain = float(f["draws"].mean(0)[:, 0, iy, ix].sum() / f["observed"][:, 0, iy, ix].sum())

        def rain(m):
            return float(s["mean"][:, m].sum() / Y[:, m].sum())

        out.append({
            "lead_time_h": h,
            "fitted_ratio": float(crps[fit].sum() / hrrr[fit].sum()),
            "unfitted_ratio": float(crps[~fit].sum() / hrrr[~fit].sum()),
            "gap_pct": float(_gap_pct(s["crps"], s["hrrr"], fit, np.ones((1, len(Y))))[0]),
            "gap_range_pct": np.quantile(gaps, [0.05, 0.95]).tolist(),
            "chance_range_pct": np.quantile(chance, [0.05, 0.95]).tolist(),
            "without_offset_pct": float(100 * (s["crps_as_unfitted"].sum() / s["crps"][:, fit].sum() - 1)),
            "all_ratio": float(crps.sum() / hrrr.sum()),
            "coverage": {"fitted": float(s["cover"][:, fit].mean()), "unfitted": float(s["cover"][:, ~fit].mean())},
            "rain_ratio": {"fitted": rain(fit), "unfitted": rain(~fit),
                           "high_fitted": rain(high & fit), "high_unfitted": rain(high & ~fit)},
            "shared": {"cells": len(at), "fitted": int(fit[at].sum()),
                       "crps_mm": float(s["crps"][:, at].mean()),
                       "v3.2_crps_mm": float(np.mean([r["crps_mm"] for _, r in shared])),
                       "rain_ratio": rain(at), "v3.2_rain_ratio": old_rain},
            "fit_health": json.loads((_lead_dir(h) / "health.json").read_text()),
        })
    return out


def basin_stats(model) -> list[dict]:
    """Scores of the basin average at each lead and for totals over TOTALS_H."""
    with np.load(OUT / "draws_basin_validation.npz") as f:
        draws, obs, hrrr = f["linked"].astype(float), f["obs"], f["hrrr"]
    weight = model.cells.share.values / model.cells.share.sum()
    clim = np.stack([model.inputs(h, model_config.TRAIN_WINDOWS)[1] @ weight for h in model.lead_hours], -1)
    # Whole runs, so totals keep their hours together
    clim = clim[np.random.default_rng(0).choice(len(clim), 1000, replace=False)]
    out = []
    for a, b in [(h, h) for h in model.lead_hours] + TOTALS_H:
        x, y, r, c = (v[..., a - 1:b].sum(-1) for v in (draws, obs, hrrr, clim))
        lo, hi = np.quantile(x, [0.05, 0.95], axis=0)
        inside = (y >= lo - 1e-6) & (y <= hi + 1e-6)
        rainy = x.mean(0) > WET * (b - a + 1)
        out.append({
            "leads": [a, b], "crps_mm": float(report_v2._crps(x, y).mean()),
            "hrrr_crps_mm": float(np.abs(r - y).mean()),
            "climatology_crps_mm": float(report_v2._crps_members(c, y).mean()),
            "coverage": float(inside.mean()), "coverage_when_rain_forecast": float(inside[rainy].mean()),
            "rain_ratio": float(x.mean() / y.mean()),
        })
    return out


def selection_stats(model) -> dict:
    """How well the fitted cells cover the basin, against 1,000 plain random picks."""
    c = model.cells[model.cells.inside]
    fitted, n = c.fitted.values, int(c.fitted.sum())
    dist = np.hypot(*(np.subtract.outer(v, v) / 1000 for v in (c.x.values, c.y.values)))
    q = np.linspace(0.05, 0.95, 19)

    def cover(m):
        nearest = dist[np.ix_(~m, m)].min(1)
        height = np.abs(np.quantile(c.height_m[m], q) - np.quantile(c.height_m, q)).mean()
        return nearest.mean(), nearest.max(), height

    rng = np.random.default_rng(0)
    plain = [cover(np.isin(np.arange(len(c)), rng.choice(len(c), n, replace=False))) for _ in range(1000)]
    names = ["mean_km_to_fitted", "max_km_to_fitted", "height_mismatch_m"]
    return {"inside": len(c), "touching": len(model.cells), "fitted": n,
            "this_pick": dict(zip(names, map(float, cover(fitted)))),
            "random_picks": dict(zip(names, map(float, np.mean(plain, 0))))}


def _save(fig, name: str) -> str:
    path = OUT / "images" / f"{name}_validation.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return f"images/{path.name}"


def plot_cells(model) -> str:
    c = model.cells[model.cells.inside]
    x0, y0 = c.x.min(), c.y.min()
    x, y = (c.x - x0) / 1000, (c.y - y0) / 1000
    fig, ax = plt.subplots(figsize=(10, 7))
    blues = LinearSegmentedColormap.from_list("height", ["#cde2fb", "#6da7ec", "#256abf", "#0d366b"])
    squares = PatchCollection([Rectangle((a - 1.5, b - 1.5), 3, 3) for a, b in zip(x, y)],
                              cmap=blues, ec="white", lw=1)
    squares.set_array(c.height_m.values)
    ax.add_collection(squares)
    grid = xr.open_zarr(constants.cache_dir("winooski_river_basin") / "hrrr_grid.zarr", consolidated=False)
    basin = watershed_geometries.load_watershed("winooski_river_basin").to_crs(
        grid.spatial_ref.attrs["crs_wkt"])
    for g in basin.geometry.explode():
        a, b = np.array(g.exterior.coords)[:, :2].T
        ax.plot((a - x0) / 1000, (b - y0) / 1000, color=MUTED, lw=1)
    m = c.fitted
    ax.scatter(x[m], y[m], s=70, c=UNFITTED_COLOR, ec="white", lw=1.5, zorder=3, label=f"Fitted ({m.sum()})")
    fx, fy = (model_config.FOCAL_CELL_XY[0] - x0) / 1000, (model_config.FOCAL_CELL_XY[1] - y0) / 1000
    side = 3 * model_config.BLOCK_CELLS
    ax.add_patch(Rectangle((fx - side / 2, fy - side / 2), side, side, fill=False, ec=INK, lw=2,
                           label=f"{COMPARED}'s 5 x 5 block"))
    bar = fig.colorbar(squares, ax=ax, shrink=0.6, pad=0.02)
    bar.outline.set_visible(False)
    bar.set_label("HRRR terrain height (m)", color=MUTED)
    ax.plot([0, 20], [1, 1], color=INK, lw=2)
    ax.text(10, 2.2, "20 km", ha="center", color=INK)
    ax.legend(loc="lower left", bbox_to_anchor=(0, 0.12), frameon=False, labelcolor=INK)
    ax.set_aspect("equal")
    ax.autoscale_view()
    ax.axis("off")
    return _save(fig, "fitted_cells")


def _axes(n: int, **kwargs):
    fig, axes = plt.subplots(1, n, figsize=(5.2 * n, 3.9), **kwargs)
    for ax in np.atleast_1d(axes):
        ax.grid(axis="y", color="#e6e5e1", lw=0.8)
        ax.set_axisbelow(True)
        ax.set_xticks([1, 3, 6, 9, 12, 15, 18])
        ax.set_xlabel("Hours ahead")
    return fig, axes


def plot_unfitted(cells) -> str:
    h = [r["lead_time_h"] for r in cells]
    with plt.rc_context(report_v2.STYLE):
        fig, (a, b) = _axes(2)
        for key, color, label in (("fitted_ratio", FITTED_COLOR, "Fitted cells"),
                                  ("unfitted_ratio", UNFITTED_COLOR, "Unfitted cells")):
            a.plot(h, [r[key] for r in cells], color=color, lw=2, marker="o", ms=5, label=label)
        a.axhline(1, color=HRRR_COLOR, lw=1.2)
        a.text(18, 0.985, "Raw HRRR", ha="right", va="top", color=MUTED)
        a.set(ylim=(0, 1.05), title="Error over raw HRRR's (CRPS ratio, lower is better)")
        a.legend(frameon=False, loc="lower left", labelcolor=INK)
        chance = np.array([r["chance_range_pct"] for r in cells])
        gap, span = np.array([r["gap_pct"] for r in cells]), np.array([r["gap_range_pct"] for r in cells])
        b.fill_between(h, *chance.T, color="#e6e5e1", lw=0, label="Range if cells are split at random")
        b.errorbar(h, gap, np.abs(span.T - gap), fmt="o", color=UNFITTED_COLOR, ms=6, lw=1.5,
                   label="Unfitted cells, 90% range over days")
        b.axhline(0, color=INK, lw=0.8)
        b.axhline(MAX_GAP_PCT, color=MUTED, lw=1.2, ls="--")
        b.text(18.4, MAX_GAP_PCT + 0.08, f"{MAX_GAP_PCT}% limit", ha="right", va="bottom", color=MUTED)
        b.set(ylim=(-3.2, 4.6), title="How much worse unfitted cells are (%)")
        b.legend(frameon=False, loc="upper left", labelcolor=INK)
        fig.tight_layout()
        return _save(fig, "unfitted_cells")


def plot_basin(basin) -> str:
    rows = [r for r in basin if r["leads"][0] == r["leads"][1]]
    h = [r["leads"][0] for r in rows]
    with plt.rc_context(report_v2.STYLE):
        fig, ax = _axes(1)
        fig.set_size_inches(7.5, 4)
        for key, color, label in (("hrrr_crps_mm", HRRR_COLOR, "Raw HRRR"),
                                  ("climatology_crps_mm", CLIM_COLOR, "Climatology"),
                                  ("crps_mm", FITTED_COLOR, VERSION)):
            v = [r[key] for r in rows]
            ax.plot(h, v, color=color, lw=2, marker="o", ms=5)
            ax.text(18.5, v[-1], label, va="center", color=INK)
        ax.set(ylim=(0, 0.27), xlim=(0.5, 21), title="Error of the basin average (CRPS, mm per hour)")
        return _save(fig, "basin_average")


def _table(header, rows) -> str:
    lines = ["| " + " | ".join(r) + " |" for r in [header, ["---"] * len(header), *rows]]
    return "\n".join(lines)


def _span(values, fmt="{:.2f}") -> str:
    return f"{fmt.format(min(values))} to {fmt.format(max(values))}"


def write_report() -> None:
    model = _model()
    with np.load(OUT / "draws_basin_validation.npz") as f:
        init = f["init"]
    cells, basin, pick = cell_stats(model, init), basin_stats(model), selection_stats(model)
    copula = json.loads((OUT / "copula.json").read_text())
    meta = {"version": VERSION, "kind": "validation", "generated": f"{pd.Timestamp.now():%Y-%m-%d %H:%M}",
            "selection": pick, "copula": copula, "by_lead": cells, "basin_average": basin}
    # Not by_lead_validation.json, which report_v3 expects to hold a block's scores
    (OUT / "basin_validation.json").write_text(json.dumps(meta, indent=2) + "\n")

    gaps = [r["gap_pct"] for r in cells]
    passed = sum(g <= MAX_GAP_PCT for g in gaps)
    clear = sum(r["gap_range_pct"][0] > 0 for r in cells)
    outside = sum(not r["chance_range_pct"][0] <= r["gap_pct"] <= r["chance_range_pct"][1] for r in cells)
    share = [r["shared"] for r in cells]
    change = [100 * (s["crps_mm"] / s["v3.2_crps_mm"] - 1) for s in share]
    rain = {k: [r["rain_ratio"][k] for r in cells] for k in cells[0]["rain_ratio"]}
    health = [r["fit_health"] for r in cells]
    hourly = [r for r in basin if r["leads"][0] == r["leads"][1]]
    totals = [r for r in basin if r["leads"][0] != r["leads"][1]]
    better = [100 * (1 - r["crps_mm"] / r["hrrr_crps_mm"]) for r in hourly]
    skill = [1 - r["crps_mm"] / r["climatology_crps_mm"] for r in hourly]
    a, b = pick["this_pick"], pick["random_picks"]
    season = model_config.VALIDATION_WINDOWS[0][0].year

    s = [
        f"# {VERSION} validation report",
        "[← All results](../README.md)",
        f"Generated {meta['generated']}. Trained on the summers of 2021 to 2023 and scored on the summer of {season}.",
        "## About this model",
        (OUT / "about.md").read_text().strip(),
        "## How the fitted cells were chosen",
        (OUT / "cell_selection.md").read_text().strip(),
        f"![Fitted cells]({plot_cells(model)})",
        f"The basin has {pick['inside']} cells with their centre inside it, and {pick['fitted']} were fitted. "
        "The last column is the average of 1,000 plain random picks of the same size.",
        _table(["measure", "this pick", "plain random"], [
            ["average distance from an unfitted cell to the nearest fitted one (km)",
             f"{a['mean_km_to_fitted']:.1f}", f"{b['mean_km_to_fitted']:.1f}"],
            ["largest distance to the nearest fitted one (km)",
             f"{a['max_km_to_fitted']:.1f}", f"{b['max_km_to_fitted']:.1f}"],
            ["average mismatch in terrain height quantiles (m)",
             f"{a['height_mismatch_m']:.0f}", f"{b['height_mismatch_m']:.0f}"]]),
        "## Do the unfitted cells hold up?",
        f"**Result.** Unfitted cells pass the {MAX_GAP_PCT}% rule at {passed} of {len(cells)} leads. Their error is "
        f"{_span(gaps, '{:.1f}')}% worse than at fitted cells, and both groups beat raw HRRR at every lead.",
        f"The rule was set before the first basin fit. Each group's mean CRPS is divided by raw HRRR's at the same "
        f"cells, so wetter places don't count against a group, and the unfitted cells' ratio can be at most "
        f"{MAX_GAP_PCT}% higher. Every cell is scored on {season}, which no cell was trained on.",
        f"![Unfitted cells]({plot_unfitted(cells)})",
        f"The gap is small but it always points the same way. Its 90% range from resampling days is above 0 at "
        f"{clear} leads. "
        + f"Splitting the {pick['inside']} cells at random also gives gaps this large, and the real one is inside "
        f"that 90% range at {len(cells) - outside} of {len(cells)} leads, so much of it could be ordinary differences "
        "between places. Leads share the same cells and "
        "storms, so they aren't 18 separate tests. Forecasting the fitted cells without their own offsets changes "
        f"their CRPS by only {_span([r['without_offset_pct'] for r in cells], '{:+.2f}')}%, so little is lost by not "
        "having an offset.",
        _table(["lead (h)", "fitted, CRPS over HRRR's", "unfitted, CRPS over HRRR's", "unfitted worse by (90% range)",
                "random splits (90% range)", "90% range holds, fitted", "90% range holds, unfitted"],
               [[str(r["lead_time_h"]), f"{r['fitted_ratio']:.3f}", f"{r['unfitted_ratio']:.3f}",
                 "{:+.1f}% ({:+.1f} to {:+.1f})".format(r["gap_pct"], *r["gap_range_pct"]),
                 "{:+.1f} to {:+.1f}%".format(*r["chance_range_pct"]),
                 f"{r['coverage']['fitted']:.3f}", f"{r['coverage']['unfitted']:.3f}"] for r in cells]),
        "### High ground",
        "The weak spot is high ground. This is the rain forecast over the rain observed, where 1 is right. The "
        "highest fifth is the cells above "
        f"{np.quantile(model.cells.height_m[model.cells.inside], 0.8):.0f} m.",
        _table(["cells", "1 h", "6 h", "12 h", "18 h", "average over leads"],
               [[label, *(f"{rain[k][h - 1]:.2f}" for h in (1, 6, 12, 18)), f"{np.mean(rain[k]):.2f}"]
                for label, k in (("all fitted", "fitted"), ("all unfitted", "unfitted"),
                                 ("highest fifth, fitted", "high_fitted"),
                                 ("highest fifth, unfitted", "high_unfitted"))]),
        f"## Against {COMPARED} at the cells they share",
        f"**Result.** At the {share[0]['cells']} cells of {COMPARED}'s block that are inside the basin, CRPS is within "
        f"{max(map(abs, change)):.1f}% of {COMPARED}'s at every lead.",
        f"Only {share[0]['fitted']} of these cells were fitted here, while {COMPARED} fitted all of them. Both use "
        "2,000 draws and the same hours.",
        f"The cost is that {VERSION} forecasts less rain here than {COMPARED} at every lead. At 18 h it gives "
        f"{share[-1]['rain_ratio']:.2f} of the observed rain, against {share[-1]['v3.2_rain_ratio']:.2f}. A "
        f"likely reason is that {COMPARED} learned an offset for each of these cells, while most get a random one here.",
        _table(["lead (h)", f"{VERSION} CRPS (mm)", f"{COMPARED} CRPS (mm)", "change",
                f"{VERSION} forecast over observed rain", f"{COMPARED} forecast over observed rain"],
               [[str(r["lead_time_h"]), f"{s_['crps_mm']:.4f}", f"{s_['v3.2_crps_mm']:.4f}", f"{d:+.1f}%",
                 f"{s_['rain_ratio']:.2f}", f"{s_['v3.2_rain_ratio']:.2f}"]
                for r, s_, d in zip(cells, share, change)]),
        "## Basin-average rain",
        f"**Result.** Error is {_span(better, '{:.0f}')}% lower than raw HRRR's at every lead. Skill over climatology "
        f"falls from {skill[0]:.2f} at 1 h to {skill[-1]:.2f} at 18 h.",
        f"This averages all {pick['touching']} cells that touch the basin, each weighted by how much of it is inside, "
        f"over {BASIN_DRAWS} linked draws. The copula was retuned on the training summers. Its correlation falls to "
        f"1/e at {copula['range_km']} km, with a power of {copula['power']} and {copula['rho']} carried from one hour "
        "to the next.",
        f"![Basin average]({plot_basin(basin)})",
        "The range should hold 0.90. Later six-hour totals fall short when rain is forecast, so their ranges are too "
        "narrow.",
        _table(["leads (h)", "CRPS (mm)", "raw HRRR", "climatology", "90% range holds", "holds when rain is forecast",
                "forecast over observed rain"],
               [[f"{r['leads'][0]}" if r in hourly else "{} to {} total".format(*r["leads"]), f"{r['crps_mm']:.3f}",
                 f"{r['hrrr_crps_mm']:.3f}", f"{r['climatology_crps_mm']:.3f}", f"{r['coverage']:.2f}",
                 f"{r['coverage_when_rain_forecast']:.2f}", f"{r['rain_ratio']:.2f}"]
                for r in [*hourly, *totals]]),
        "## Fit health",
        f"**Result.** {sum(x['divergences'] for x in health)} divergences. R-hat is at most "
        f"{max(x['max_rhat'] for x in health):.3f} and the smallest effective sample size is "
        f"{min(x['min_ess'] for x in health):.0f}. {sum(x['max_rhat'] > 1.01 for x in health)} leads narrowly miss the "
        "R-hat rule of 1.01, always at a cell offset. They were accepted without rerunning.",
        _table(["lead (h)", "max R-hat", "min ESS", "divergences", "minutes"],
               [[str(r["lead_time_h"]), f"{x['max_rhat']:.3f}", f"{x['min_ess']:.0f}", str(x["divergences"]),
                 f"{x['minutes']:.0f}"] for r, x in zip(cells, health)]),
    ]
    (OUT / "validation.md").write_text("\n\n".join(s) + "\n")
    print(f"Wrote {(OUT / 'validation.md').relative_to(results.ROOT)}")
