"""v3 runs (all cells at all lead times): fit each lead on its own, then make, score and save the
predictive draws one lead at a time, so only one lead's draws are ever in memory.

Saves to results/<version>/: by_lead_<kind>.json (scores, fit health and timings by lead), thinned
draws per lead (draws_<kind>_lead<h>.npz, plus _train), the fits (fit/ or fit_quick/, one folder
per lead) and a plain <kind>.md table. The full v3 report is still to be designed.
"""

import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cmdstanpy
import numpy as np
import pandas as pd

import model_config
import report_v1
import results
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

    names = model.stan_model().src_info()["parameters"]
    by_lead = []
    for h in leads:
        fit, seconds = fitted[h]
        summary = mh._parameter_summary(fit, names)
        params = model._params(fit)

        Xh_t, flat_t, data_t = model.lead_inputs(X_train, X_train, y_train, h)
        rng = np.random.default_rng(model_config.SEED + h)
        pred_train = model.unflatten(model.simulate(params, data_t, rng), flat_t, Xh_t)
        train_ratio = heavy_ratio(pred_train, y_train)
        report_v1.save_draws(pred_train, Xh_t, y_train, out_dir / f"draws_{kind}_train_lead{h}.npz",
                             model_config.SEED)
        del pred_train

        Xh, flat, data = model.lead_inputs(X, X_train, y, h)
        pred = model.unflatten(
            model.simulate(params, data, np.random.default_rng(model_config.SEED + h)), flat, Xh)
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
        pred2 = model.unflatten(model.simulate(
            params, data, np.random.default_rng(report_v1.SECOND_SEED + h)), flat, Xh)
        record["second_seed"] = _max_summary(pred2)
        del pred2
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
        "by_lead": by_lead,
    }
    # Not scores_<kind>.json, so the v0-v2 results index doesn't pick it up
    (out_dir / f"by_lead_{kind}.json").write_text(json.dumps(meta, indent=2, default=float) + "\n")
    (out_dir / f"{kind}.md").write_text(markdown(meta))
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
