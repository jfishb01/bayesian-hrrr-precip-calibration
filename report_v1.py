"""Reports for v1 onward: a short per-version report and a group overview page.

v0 keeps its original layout (model_harness.save_report). Everything here is built from the
saved scores_<kind>.json, so the group page can be rebuilt without refitting. Runs saved before
this layout (no "by_lead" key) still get a leaderboard row, read from their validation.md.

Saved per run, on top of model_harness's scores:
    by_lead      CRPS, Brier and wettest-hour stats per lead for the model, raw HRRR and climatology
    extremes     per lead: largest draw, share of draws whose wettest hour tops twice the observed
                 max, 90% interval coverage; repeated with a second seed (no refit)
    lags         correlation of log1p amounts 1, 2, 3 and 6 h apart (only when every lead is fitted)
    fit_health   worst R-hat and ESS
    results/<version>/draws_<kind>.npz  a thinned set of draws with the observations and raw HRRR
"""

import json
import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import poisson

import model_config
import results

# Leads every v1 version was fitted at, so leaderboard rows compare like with like
SHARED_LEADS = (1, 2, 3, 6, 12, 18)
LAGS = (1, 2, 3, 6)
N_SAVED_DRAWS = 200
SECOND_SEED = model_config.SEED + 1
# Shown in the trimmed parameters-by-lead plot, first four the model has
KEY_PARAMS = {
    "weight_hurdle": "Radar weight (chance of rain)",
    "coef_hurdle": "HRRR coefficient (chance of rain)",
    "alpha_hurdle": "Rain intercept",
    "power": "Gamma power",
    "spread": "Amount spread",
    "sigma": "Amount sigma",
}
PALETTE = ["#257de0", "#f47230", "#8e5bd6", "#00b894", "#f2a600", "#d6336c"]
HRRR_COLOR = "#6b6b6b"
OBS_COLOR = "#1f1f1f"
STYLE = {"axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
         "grid.color": "#e6e6e6", "grid.linewidth": 0.6, "font.size": 10}
IMAGES_DIR = "images"


def uses_v1_report(version: str) -> bool:
    return results.group_of(version) == "v1"


# Metrics computed during a run


def _per_lead(fcst, obs, valid):
    """Yield (lead hours, draws (member, hour), observed (hour,)) over valid hours."""
    n = fcst.sizes["member"]
    for lead in fcst.lead_time.values:
        f = fcst.sel(lead_time=lead).transpose("member", ...).values.reshape(n, -1)
        o = obs.sel(lead_time=lead).values.ravel()
        ok = valid.sel(lead_time=lead).values.ravel()
        yield int(lead / np.timedelta64(1, "h")), f[:, ok], o[ok]


def lead_extremes(pred, y, threshold_mm: float) -> list[dict]:
    """Per lead: the largest draw, the share of draws whose wettest hour tops threshold_mm (each
    draw is one simulated season at that lead, so this doesn't grow with the number of draws),
    and the share of observed hours inside the draws' 5-95% range (by randomized PIT)."""
    import model_harness as mh

    rows = []
    rng = np.random.default_rng(model_config.SEED)
    for h, f, o in _per_lead(*mh._pair_with_observations(mh.model_forecast(pred), y)):
        draw_max = f.max(axis=1)
        # Randomized PIT, so dry hours (where many draws tie at 0) don't count as inside for free
        below, at = (f < o).mean(axis=0), (f <= o).mean(axis=0)
        u = below + rng.uniform(size=o.shape) * (at - below)
        rows.append({
            "lead_time_h": h,
            "largest_mm": float(draw_max.max()),
            "share_draws_above": float((draw_max > threshold_mm).mean()),
            "coverage90": float(((u >= 0.05) & (u <= 0.95)).mean()),
        })
    return rows


def lag_correlations(pred, y) -> list[dict]:
    """Correlation of log1p amounts k hours apart in the same run, observed and in the draws,
    pooled over runs (and draws). Empty unless every lead is fitted."""
    import model_harness as mh

    fcst, obs, _ = mh._pair_with_observations(
        mh.model_forecast(pred).isel(member=slice(0, 1000)), y
    )
    if len(mh._consecutive_leads(fcst)) == 0:
        return []

    def corr(da, k):
        a = da.isel(lead_time=slice(None, -k)).values
        b = da.isel(lead_time=slice(k, None)).values
        ok = ~np.isnan(a) & ~np.isnan(b)
        return round(float(np.corrcoef(np.log1p(a[ok]), np.log1p(b[ok]))[0, 1]), 3)

    return [{"lag_h": k, "observed": corr(obs, k), "draws": corr(fcst, k)}
            for k in LAGS if k < fcst.sizes["lead_time"]]


def save_draws(pred, X, y, path: Path, seed: int) -> None:
    """A thinned set of draws, with the observations and raw HRRR, so path plots can be rebuilt
    without refitting."""
    import model_harness as mh

    fcst, obs, _ = mh._pair_with_observations(mh.model_forecast(pred), y)
    keep = np.sort(np.random.default_rng(seed).choice(fcst.sizes["member"], N_SAVED_DRAWS, replace=False))
    hrrr = mh.baseline_forecast(mh.match_baseline(X, pred)).sel(lead_time=fcst.lead_time)
    np.savez_compressed(
        path,
        draws=fcst.isel(member=keep).transpose("member", "init_time", "lead_time", ...).values.astype(np.float32),
        observed=obs.transpose("init_time", "lead_time", ...).values.astype(np.float32),
        hrrr=hrrr.isel(member=0).transpose("init_time", "lead_time", ...).values.astype(np.float32),
        init_time=fcst.init_time.values,
        lead_time_h=(fcst.lead_time.values / np.timedelta64(1, "h")).astype(int),
        y=fcst.y.values,
        x=fcst.x.values,
    )


def _by_lead_records(scores: dict) -> dict:
    keys = ["lead_time_h", "brier", "crps_mm", "heavy_crps_mm", "n", "n_wet", "n_heavy", "obs_max_mm",
            "fcst_max_mm", "fcst_max_lo_mm", "fcst_max_hi_mm", "fcst_largest_mm"]
    out = {}
    for who, df in scores.items():
        d = df[df.scale == "domain_by_lead"][keys].copy()
        d["lead_time_h"] = d["lead_time_h"].astype(int)
        out[who] = d.to_dict("records")
    return out


# Loading saved runs


def _md_table(text: str, header_start: str) -> pd.DataFrame | None:
    lines = text.splitlines()
    starts = [k for k, l in enumerate(lines) if l.startswith(header_start)]
    if not starts:
        return None
    i = starts[0]
    cols = [c.strip() for c in lines[i].strip("|").split("|")]
    rows = []
    for l in lines[i + 2:]:
        if not l.startswith("|"):
            break
        rows.append([c.strip() for c in l.strip("|").split("|")])
    return pd.DataFrame(rows, columns=cols)


def load_run(version: str, kind: str = "validation") -> dict | None:
    path = results.version_dir(version) / f"scores_{kind}.json"
    return json.loads(path.read_text()) if path.exists() else None


def by_lead(run: dict) -> pd.DataFrame:
    """One row per lead: CRPS and Brier for model, HRRR and climatology, and the wettest-hour
    stats. Older runs are read from their validation.md table."""
    if "by_lead" in run:
        b = {w: pd.DataFrame(r).set_index("lead_time_h") for w, r in run["by_lead"].items()}
        out = pd.DataFrame(index=b["model"].index)
        for key, name in (("crps_mm", "CRPS"), ("brier", "Brier")):
            for who, short in (("model", "model"), ("hrrr", "HRRR"), ("climatology", "clim")):
                out[f"{name} {short}"] = b[who][key]
        m = b["model"]
        out["obs max"], out["max med"] = m["obs_max_mm"], m["fcst_max_mm"]
        out["max lo"], out["max hi"] = m["fcst_max_lo_mm"], m["fcst_max_hi_mm"]
        out["largest"], out["HRRR largest"] = m["fcst_largest_mm"], b["hrrr"]["fcst_largest_mm"]
        ext = pd.DataFrame(run.get("extremes", {}).get("by_lead", []))
        if len(ext):
            ext = ext.set_index("lead_time_h")
            out["share above"], out["coverage90"] = ext["share_draws_above"], ext["coverage90"]
        return out
    md = results.version_dir(run["version"]) / f"{run['kind']}.md"
    df = _md_table(md.read_text(), "| lead (h) | wet h")
    out = df[["Brier clim", "Brier HRRR", "Brier model", "CRPS clim", "CRPS HRRR", "CRPS model",
              "obs max"]].astype(float)
    out.index = df["lead (h)"].astype(int)
    m = df["model max"].str.extract(r"([\d.]+) \(([\d.]+)-([\d.]+)\)").astype(float).values
    out["max med"], out["max lo"], out["max hi"] = m[:, 0], m[:, 1], m[:, 2]
    return out


def summary(run: dict) -> dict:
    """Leaderboard metrics on the shared leads. Missing values are NaN."""
    d = by_lead(run)
    shared = [h for h in SHARED_LEADS if h in d.index]
    d = d.loc[shared]
    out = {
        "crps_skill": 1 - d["CRPS model"].sum() / d["CRPS clim"].sum(),
        "brier_skill": 1 - d["Brier model"].sum() / d["Brier clim"].sum(),
        "hrrr_crps_skill": 1 - d["CRPS HRRR"].sum() / d["CRPS clim"].sum(),
        "hrrr_brier_skill": 1 - d["Brier HRRR"].sum() / d["Brier clim"].sum(),
        "obs_max": float(d["obs max"].max()),
        "n_leads": len(by_lead(run)),
    }
    if "largest" in d:
        out["largest"], out["hrrr_largest"] = d["largest"].max(), d["HRRR largest"].max()
    elif out["n_leads"] == len(shared):
        # Older runs only saved the max over every lead, which is the shared leads here
        out["largest"] = run["scores"]["domain"]["model"]["fcst_largest_mm"]
        out["hrrr_largest"] = run["scores"]["domain"]["hrrr"]["fcst_largest_mm"]
    if "share above" in d:
        out["share_above"] = d["share above"].mean()
        out["coverage90"] = d["coverage90"].mean()
    seed = run.get("extremes", {}).get("second_seed")
    if seed:
        s = pd.DataFrame(seed["by_lead"]).set_index("lead_time_h").loc[shared]
        out["largest_seed2"] = s["largest_mm"].max()
        out["share_above_seed2"] = s["share_draws_above"].mean()
    train = run.get("tail", {}).get("Training window (in-sample)")
    if train:
        t = pd.DataFrame(train).set_index("lead (h)").loc[shared]
        out["heavy_ratio"] = t["model > 7.6"].sum() / t["obs > 7.6"].sum()
    if run.get("lags"):
        lag1 = run["lags"][0]
        out["lag1_ratio"] = lag1["draws"] / lag1["observed"]
    elif run.get("paths"):
        p = {r[""]: r for r in run["paths"]["persistence"]}
        out["lag1_ratio"] = p["Model draws"]["lag-1 correlation"] / p["Observed"]["lag-1 correlation"]
    if "extremes" in run:
        out["threshold"] = run["extremes"]["threshold_mm"]
    s = run.get("sampler")
    if s:
        out["fit_min"] = s["fit_seconds"] / 60
    return out


def group_runs(group: str) -> dict:
    """version -> validation run, oldest first."""
    found = [p.parent.name for p in results.RESULTS_DIR.glob(f"{group}.*/scores_validation.json")]
    return {v: load_run(v) for v in sorted(found, key=results._version_key)}


def _previous(version: str) -> str | None:
    runs = group_runs(results.group_of(version))
    older = [v for v in runs if results._version_key(v) < results._version_key(version)]
    return older[-1] if older else None


# Tables


def _f(x, nd):
    return "" if x is None or pd.isna(x) else f"{x:.{nd}f}"


def _notes(s: dict) -> str:
    out = [f"{s['n_leads']} leads"]
    if pd.isna(s.get("heavy_ratio", np.nan)):
        out.append("training heavy-rain counts not saved")
    if pd.isna(s.get("share_above", np.nan)):
        out.append("extremes share not saved")
    if pd.isna(s.get("lag1_ratio", np.nan)):
        out.append("no lag-1, leads not consecutive")
    if pd.isna(s.get("fit_min", np.nan)):
        out.append("fit time not saved")
    return "; ".join(out)


def leaderboard(versions: list[str], runs: dict, link_prefix: str = "../") -> str:
    """Newest first, raw HRRR on top. link_prefix is the path from the page to results/."""
    sums = {v: summary(runs[v]) for v in versions}
    obs = max(s["obs_max"] for s in sums.values())
    thr = next((s["threshold"] for s in sums.values() if "threshold" in s), 2 * obs)
    header = ["version", "CRPS skill", "Brier skill", "heavy-rain ratio (training)",
              f"largest draw (mm, observed {obs:.1f})", f"draws above {thr:.1f} mm",
              "lag-1 ratio", "fit (min)", "notes"]
    newest = sums[versions[-1]]
    rows = [["raw HRRR", _f(newest["hrrr_crps_skill"], 3), _f(newest["hrrr_brier_skill"], 3), "",
             _f(newest.get("hrrr_largest"), 0), "", "", "", "one value per hour, no draws"]]
    for v in reversed(versions):
        s = sums[v]
        share = s.get("share_above")
        rows.append([
            f"[{v}]({link_prefix}{v}/validation.md)", _f(s["crps_skill"], 3), _f(s["brier_skill"], 3),
            _f(s.get("heavy_ratio"), 2), _f(s.get("largest"), 0),
            "" if share is None or pd.isna(share) else f"{100 * share:.1f}%",
            _f(s.get("lag1_ratio"), 2), _f(s.get("fit_min"), 0), _notes(s),
        ])
    return results._table(header, rows)


def column_notes(threshold: float) -> str:
    return "\n".join([
        f"Scores are on the leads every v1 version was fitted at ({', '.join(map(str, SHARED_LEADS))} h), "
        "so rows compare like with like. Skill is against climatology, where 0 is no better than "
        "climatology and higher is better.",
        "",
        "- **CRPS skill** scores the whole forecast amount.",
        "- **Brier skill** scores the chance of rain.",
        f"- **Heavy-rain ratio** is the draws' count of hours above {model_config.HEAVY_RAIN_THRESHOLD_MM:g} mm "
        "over the observed count, on the training years, so 1 is right. 2024 has too few heavy hours "
        "to tell.",
        "- **Largest draw** is the biggest single hour in any draw over 2024. It shows how far the "
        "draws can go, not how often.",
        f"- **Draws above {threshold:.1f} mm** is the share of draws (each one simulated 2024 season "
        f"at one lead) whose wettest hour tops {threshold:.1f} mm, twice the observed wettest hour. "
        "It shows how often the draws go unrealistically far and doesn't grow with the number of draws.",
        "- **Lag-1 ratio** is the draws' correlation between consecutive hours over the observed one, "
        "so 1 is right. It needs every lead from 1 to 18 h.",
    ])


# Plots


def _save(fig, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def _skill(d, score, who="model"):
    return 1 - d[f"{score} {who}"] / d[f"{score} clim"]


def plot_skill_by_lead(series: dict, hrrr: pd.DataFrame):
    """series maps a label to its by_lead frame. Coverage gets a third panel when any has it."""
    coverage = any("coverage90" in d for d in series.values())
    with plt.rc_context(STYLE):
        fig, axes = plt.subplots(1, 3 if coverage else 2, figsize=(14 if coverage else 10, 3.8))
        for ax, score, title in zip(axes, ["CRPS", "Brier"], ["CRPS skill (amount)", "Brier skill (rain or not)"]):
            h = _skill(hrrr, score, "HRRR")
            ax.plot(h.index, h.values, color=HRRR_COLOR, lw=1.5, ls="--", label="raw HRRR")
            for (label, d), c in zip(series.items(), PALETTE):
                sk = _skill(d, score)
                ax.plot(sk.index, sk.values, color=c, lw=2, marker="o", ms=4, label=label)
            ax.axhline(0, color="#999999", lw=0.8)
            ax.set(title=title, xlabel="Lead time (h)", xticks=[1, 3, 6, 9, 12, 15, 18])
        axes[0].set_ylabel("Skill vs climatology (higher is better)")
        axes[0].legend(frameon=False, loc="lower left", ncol=2, fontsize=8.5)
        if coverage:
            ax = axes[2]
            for (label, d), c in zip(series.items(), PALETTE):
                if "coverage90" in d:
                    ax.plot(d.index, d["coverage90"], color=c, lw=2, marker="o", ms=4, label=label)
            ax.axhline(0.9, color="#999999", lw=0.8)
            ax.set(title="Observed hours inside the 90% range", xlabel="Lead time (h)",
                   xticks=[1, 3, 6, 9, 12, 15, 18], ylabel="Share (0.9 is right)")
        fig.tight_layout()
    return fig


def plot_wettest_hour(series: dict, obs_max: float):
    """One panel per label: each draw's wettest 2024 hour by lead, median and 5-95% band."""
    n = len(series)
    with plt.rc_context(STYLE):
        fig, axes = plt.subplots(1, n, figsize=(3.2 * n + 0.6, 3.4), sharey=True, squeeze=False)
        for ax, ((label, d), c) in zip(axes[0], zip(series.items(), PALETTE)):
            ax.fill_between(d.index, d["max lo"], d["max hi"], color=c, alpha=0.25, lw=0)
            ax.plot(d.index, d["max med"], color=c, lw=2, marker="o", ms=4)
            ax.axhline(obs_max, color=OBS_COLOR, lw=1, ls="--")
            ax.set(title=label, xlabel="Lead time (h)", xticks=[1, 6, 12, 18], xlim=(0, 19))
        axes[0][0].annotate(f"observed {obs_max:.1f} mm", (18.5, obs_max), xytext=(0, 4),
                            textcoords="offset points", ha="right", fontsize=8.5)
        axes[0][0].set_ylabel("Wettest hour of 2024 (mm)")
        fig.suptitle("Each draw's wettest hour: median line, 5-95% band", fontsize=10.5)
        fig.tight_layout()
    return fig


def plot_heavy_rain_ratio(run: dict, label: str):
    """Heavy-rain hours, draws over observed, by lead, training and scored window. Bands show
    where the ratio could land by chance alone if the model were exactly right (Poisson count;
    heavy hours cluster in storms, so the real range is wider)."""
    tails = run.get("tail", {})
    if not tails:
        return None
    window_labels = {"Training window (in-sample)": ("Training", "#4a4a4a")}
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(6.5, 3.8))
        for window, rows in sorted(tails.items(), key=lambda kv: not kv[0].startswith("Training")):
            name, c = window_labels.get(window, (window.replace(" window", ""), PALETTE[4]))
            t = pd.DataFrame(rows).set_index("lead (h)")
            n = t["obs > 7.6"]
            ax.fill_between(t.index, n / poisson.ppf(0.95, n), n / poisson.ppf(0.05, n), color=c, alpha=0.12, lw=0)
            span = f"{n.min():.0f}" if n.min() == n.max() else f"{n.min():.0f}-{n.max():.0f}"
            ax.plot(t.index, t["model > 7.6"] / n, color=c, lw=2, marker="o", ms=4,
                    label=f"{name} ({span} heavy hours per lead)")
        ax.axhline(1, color="#999999", lw=0.8)
        ax.set(xlabel="Lead time (h)", ylabel="Heavy-rain hours (> 7.6 mm),\nmodel / observed",
               title=f"{label} heavy-rain frequency, bands show chance alone", xticks=[1, 3, 6, 9, 12, 15, 18])
        ax.legend(frameon=False, fontsize=8.5, loc="upper right")
        fig.tight_layout()
    return fig


def plot_persistence(series: dict):
    """series maps a label to a run's lags list; observed comes from the first."""
    with plt.rc_context(STYLE):
        fig, ax = plt.subplots(figsize=(5.5, 3.6))
        first = next(iter(series.values()))
        ax.plot([r["lag_h"] for r in first], [r["observed"] for r in first], color=OBS_COLOR, lw=2,
                marker="o", ms=5, label="Observed")
        # newest version last and teal, as in the group plots
        colors = (PALETTE[4:] + PALETTE[:3])[:len(series) - 1] + [PALETTE[3]]
        for (label, lags), c in zip(series.items(), colors):
            ax.plot([r["lag_h"] for r in lags], [r["draws"] for r in lags], color=c, lw=2, marker="o",
                    ms=5, label=label)
        ax.set(xlabel="Hours apart in the same run", ylabel="Correlation of log1p amounts",
               title="How long rain persists, 2024", xticks=list(LAGS), ylim=(0, None))
        ax.legend(frameon=False)
        fig.tight_layout()
    return fig


def plot_key_parameters(fit, param_names, lead_hours):
    present = [p for p in KEY_PARAMS if p in param_names][:4]
    series = []
    for p in present:
        d = fit.stan_variable(p)
        if d.ndim == 2 and d.shape[1] == len(lead_hours):
            series.append((KEY_PARAMS[p], d))
    if not series:
        return None
    with plt.rc_context(STYLE):
        fig, axes = plt.subplots(1, len(series), figsize=(3.4 * len(series), 3.0), squeeze=False)
        for ax, (label, d) in zip(axes[0], series):
            lo, med, hi = np.quantile(d, [0.05, 0.5, 0.95], axis=0)
            ax.fill_between(lead_hours, lo, hi, color=PALETTE[0], alpha=0.25, lw=0)
            ax.plot(lead_hours, med, "o-", color=PALETTE[0], ms=4)
            ax.set(title=label, xlabel="Lead time (h)", xticks=[1, 6, 12, 18])
        fig.suptitle("Posterior median and 90% interval by lead", fontsize=10.5)
        fig.tight_layout()
    return fig


# Per-version report


def save_report(model, fit, fit_diagnostics, scores, figures, kind, scored_windows, stats,
                tail_tables, paths, extremes, lags, lead_hours):
    """Write results/<version>/<kind>.md and scores_<kind>.json in the v1 layout. figures holds
    the shared harness plots (reliability, exceedance calibration, example paths)."""
    import model_harness as mh

    version = model.model_dir().name
    out_dir = results.version_dir(version)
    img = out_dir / IMAGES_DIR
    # Drop plots left from the older layout so comparison pages don't show stale figures
    for old in img.glob(f"*_{kind}.png"):
        old.unlink()
    generated = pd.Timestamp.now()
    worst = {
        "max_rhat": float(fit_diagnostics["R_hat"].max()),
        "min_ess_bulk": float(fit_diagnostics["ESS_bulk"].min()),
        "min_ess_tail": float(fit_diagnostics["ESS_tail"].min()),
    }
    meta = {
        "generated": f"{generated:%Y-%m-%d %H:%M}",
        "watershed": model_config.TARGET_WATERSHED,
        "train_windows": [[f"{pd.Timestamp(t):%Y-%m-%d}" for t in w] for w in model_config.TRAIN_WINDOWS],
        "scored_windows": [[f"{pd.Timestamp(t):%Y-%m-%d}" for t in w] for w in scored_windows],
        "sampler": stats,
        "fit_health": worst,
        "tail": {w: t.to_dict("records") for w, t in tail_tables.items()},
        "paths": {k: t.to_dict("records") for k, t in paths.items()},
        "by_lead": _by_lead_records(scores),
        "extremes": extremes,
        "lags": lags,
        "report": "v1",
    }
    results.write_scores(version, kind, scores, meta)
    run = load_run(version, kind)
    s = summary(run)
    d = by_lead(run)
    prev = _previous(version)
    prev_run = load_run(prev) if prev else None

    notes = results._load_notes()["versions"].get(version, {})
    sections = [
        f"# {version} {kind} report",
        f"[← All results](../README.md) · [{results.group_of(version)} overview](../{results.group_of(version)}/README.md)",
    ]
    if notes.get("description"):
        sections.append(f"**{notes['description']}.** {notes.get('takeaways', '')}".strip())
    sections.append(
        f"Generated {generated:%Y-%m-%d %H:%M}. Fitted on {mh._fmt_windows(model_config.TRAIN_WINDOWS)} "
        f"at leads {', '.join(map(str, lead_hours))} h; scored on {mh._fmt_windows(scored_windows)}."
    )

    sections += ["## Summary"]
    runs = {v: r for v, r in ((prev, prev_run), (version, run)) if r}
    sections += [leaderboard(list(runs), runs), column_notes(s.get("threshold", 2 * s["obs_max"]))]

    sections += [
        "## Fit health",
        f"Worst R-hat {worst['max_rhat']:.4f}, smallest bulk ESS {worst['min_ess_bulk']:.0f} and tail "
        f"ESS {worst['min_ess_tail']:.0f} across {len(fit_diagnostics) - 1} parameters. "
        f"{stats['divergences']} divergences, {stats['max_treedepth_draws']} draws at the max tree depth, "
        f"{stats['leapfrog_per_draw']:g} leapfrog steps per draw. Fit {stats.get('fit_seconds', 0) / 60:.0f} min, "
        f"predict {stats.get('predict_seconds', 0) / 60:.1f} min.",
    ]

    def figure(name, fig, caption):
        if fig is None:
            return []
        _save(fig, img / f"{name}_{kind}.png")
        return [f"![{name.replace('_', ' ')}]({IMAGES_DIR}/{name}_{kind}.png)", caption]

    series = {version: d}
    if prev_run:
        series = {prev: by_lead(prev_run), version: d}
    sections += ["## Skill by lead time"] + figure(
        "skill_by_lead", plot_skill_by_lead(series, d),
        "Skill against climatology at each lead, with the previous version and raw HRRR. "
        "The right panel, when shown, is the share of observed hours inside the draws' 5-95% range "
        "(0.9 is right; lower means the range is too narrow).",
    )

    ext_text = ""
    if "largest" in s:
        ext_text = (
            f"Over the shared leads the largest draw is {s['largest']:.0f} mm against an observed "
            f"wettest hour of {s['obs_max']:.1f} mm"
        )
        if "largest_seed2" in s:
            ext_text += f" ({s['largest_seed2']:.0f} mm with a second seed, same fit)"
        ext_text += "."
        if "share_above" in s:
            ext_text += (
                f" {100 * s['share_above']:.1f}% of draws have a wettest hour above "
                f"{s['threshold']:.1f} mm, twice the observed one"
            )
            if "share_above_seed2" in s:
                ext_text += f" ({100 * s['share_above_seed2']:.1f}% with the second seed)"
            ext_text += "."
    sections += ["## Extremes", ext_text] + figure(
        "wettest_hour", plot_wettest_hour({version: d}, s["obs_max"]),
        "Each draw is one simulated 2024 season at a lead. The line is its typical wettest hour and "
        "the band covers 90% of draws, against the observed wettest hour (dashed).",
    ) + figure(
        "heavy_rain_ratio", plot_heavy_rain_ratio(run, version),
        "Hours above 7.6 mm in the draws over the observed count, so 1 is right. Each band is where "
        "the ratio could land by chance alone if the model were exactly right. The training line is "
        "the one to trust, since 2024 has only about 10 heavy hours per lead.",
    )

    if lags:
        sections += ["## Persistence across hours"] + figure(
            "persistence", plot_persistence({version: lags}),
            "Correlation of log1p amounts between hours of the same run, observed and in the draws.",
        )

    sections += ["## Calibration"]
    for name, caption in (("reliability", "Chance of rain and of heavy rain against how often it happened."),
                          ("exceedance_calibration", "Calibration of the whole amount forecast, pooled over leads.")):
        sections += figure(name, figures.get(name), caption)
    if figures.get("example_paths") is not None:
        sections += ["## Example paths"] + figure(
            "example_paths", figures["example_paths"],
            "A few draws across the run with the most observed rain.",
        )
    params = model.stan_model().src_info()["parameters"]
    if len(lead_hours) > 1:
        sections += ["## Parameters by lead"] + figure(
            "parameters_by_lead", plot_key_parameters(fit, params, np.array(lead_hours)),
            "The parameters that set the chance of rain and the tail of the amount.",
        )
    if kind != "prior":
        extra = model.report_sections()
        if extra:
            sections += [re.sub(r"^## ", "## Model notes: ", extra[0])] + extra[1:]

    table = mh.by_lead_table(scores)
    sections += [
        "## Appendix",
        "<details><summary>Scores by lead time</summary>\n\n"
        "Lower is better; CRPS in mm. Model max is the median (5-95% range) of each draw's wettest hour.\n\n"
        + mh._markdown_table(table) + "\n\n</details>",
    ]
    path = out_dir / f"{kind}.md"
    path.write_text("\n\n".join(x for x in sections if x) + "\n")
    print(f"Saved report to {path}")
    return path


# Group page


def write_group_page(group: str) -> Path | None:
    """results/<group>/README.md: leaderboard and comparison plots, from saved runs only."""
    runs = group_runs(group)
    if not runs:
        return None
    notes = results._load_notes()["groups"].get(group, {})
    versions = list(runs)
    gdir = results.RESULTS_DIR / group
    img = gdir / IMAGES_DIR
    highlight = [v for v in notes.get("highlight", [versions[0], versions[-1]]) if v in runs]
    frames = {v: by_lead(runs[v]) for v in versions}
    sums = {v: summary(runs[v]) for v in versions}
    obs_max = max(s["obs_max"] for s in sums.values())
    thr = next((s["threshold"] for s in sums.values() if "threshold" in s), 2 * obs_max)
    latest = versions[-1]

    sections = [
        f"# {group}: {notes.get('title', '')}",
        "[← All results](../README.md) · Built from each version's saved scores by "
        "`python model_harness.py --index-only`.",
    ]
    if notes.get("takeaways"):
        sections.append(notes["takeaways"])
    sections += ["## Leaderboard", column_notes(thr), leaderboard(versions, runs)]

    def figure(name, fig, caption):
        if fig is None:
            return []
        _save(fig, img / f"{name}.png")
        return [f"![{name.replace('_', ' ')}]({IMAGES_DIR}/{name}.png)", caption]

    sections += ["## Skill by lead time"] + figure(
        "skill_by_lead", plot_skill_by_lead({v: frames[v] for v in highlight}, frames[latest]),
        "Skill against climatology at each lead (higher is better), with raw HRRR dashed. The right "
        "panel, for versions that saved it, is the share of observed hours inside the draws' 5-95% "
        "range (0.9 is right).",
    )
    sections += ["## Extremes"] + figure(
        "wettest_hour", plot_wettest_hour({v: frames[v] for v in highlight}, obs_max),
        "Each draw is one simulated 2024 season at a lead. The line is its typical wettest hour and "
        "the band covers 90% of draws, against the observed wettest hour (dashed).",
    ) + figure(
        "heavy_rain_ratio", plot_heavy_rain_ratio(runs[latest], latest),
        "Hours above 7.6 mm in the draws over the observed count, so 1 is right. Each band is where "
        "the ratio could land by chance alone if the model were exactly right. The training line is "
        "the one to trust, since 2024 has only about 10 heavy hours per lead.",
    )
    with_lags = {v: runs[v]["lags"] for v in versions if runs[v].get("lags")}
    if with_lags:
        sections += ["## Persistence across hours"] + figure(
            "persistence", plot_persistence(with_lags),
            "Correlation of log1p amounts between hours of the same run, observed and in the draws. "
            "Only versions fitted at every lead have it.",
        )
    p = results.version_dir(latest) / IMAGES_DIR / "parameters_by_lead_validation.png"
    if p.exists():
        sections += ["## Parameters by lead", f"![parameters by lead](../{latest}/{IMAGES_DIR}/{p.name})",
                     f"{latest}'s parameters that set the chance of rain and the tail of the amount."]
    path = gdir / "README.md"
    gdir.mkdir(exist_ok=True)
    path.write_text("\n\n".join(x for x in sections if x) + "\n")
    return path
