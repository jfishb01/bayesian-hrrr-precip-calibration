"""Reports for v2 runs (a block of cells at one lead time).

A run saves everything the report needs (save_run), and the report is written from those saved
files alone (write_report), so it can be redesigned and rebuilt without refitting:

    results/<v>/scores_<kind>.json        scores (block, focal cell, each cell), fit summary
    results/<v>/draws_<kind>.npz          thinned draws over the scored window
    results/<v>/draws_<kind>_seed2.npz    the same with a second predictive seed (same fit)
    results/<v>/draws_train.npz           thinned in-sample draws over the training window
    results/<v>/fit/                      the CmdStan output (one CSV per chain); load_fit reloads it
                                          as a fit, so new predictive draws need no refit

The npz files and fit/ stay local (gitignored). The v2 metrics and plots are still to be chosen, so for
now the report lists the saved scores, with the focal cell set against v1.8 at the same lead.
"""

import json
import shutil

import cmdstanpy

import numpy as np
import pandas as pd

import model_config
import report_v1
import results

# v1 version whose focal cell at the v2 lead is the baseline for v2
V1_BASELINE = "v1.8"
SCORE_KEYS = ["brier", "crps_mm", "heavy_crps_mm", "n", "n_wet", "n_heavy", "obs_max_mm",
              "fcst_max_mm", "fcst_max_lo_mm", "fcst_max_hi_mm", "fcst_largest_mm"]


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


def save_run(model, fit, fit_diagnostics, scores, kind, scored_windows, stats,
             pred, pred_seed2, pred_train, X, y, X_train, y_train) -> None:
    """Save a run's scores, fit summary, thinned draws and the fit itself."""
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
    report_v1.save_draws(pred_train, X_train, y_train, out_dir / "draws_train.npz", model_config.SEED)
    fit_dir = out_dir / "fit"
    shutil.rmtree(fit_dir, ignore_errors=True)
    fit.save_csvfiles(str(fit_dir))


def load_fit(version: str) -> cmdstanpy.CmdStanMCMC:
    """A saved run's fit, usable anywhere the harness takes a fit (e.g. model.predict)."""
    return cmdstanpy.from_csv(str(results.version_dir(version) / "fit"))


def _v1_baseline(lead_h: int):
    """The v1 baseline's focal-cell scores at lead_h, or None if it hasn't been run."""
    path = results.version_dir(V1_BASELINE) / "scores_validation.json"
    if not path.exists():
        return None
    rows = json.loads(path.read_text()).get("by_lead", {}).get("model", [])
    return next((r for r in rows if r["lead_time_h"] == lead_h), None)


def _fmt(v, digits=3):
    return "" if v is None or pd.isna(v) else f"{v:.{digits}g}"


def _fmt_windows(windows) -> str:
    return ", ".join(f"{s} to {e}" for s, e in windows)


def write_report(version: str, kind: str = "validation"):
    """Write results/<version>/<kind>.md from the run's saved files."""
    out_dir = results.version_dir(version)
    run = json.loads((out_dir / f"scores_{kind}.json").read_text())
    for old in (out_dir / "images").glob(f"*_{kind}.png"):
        old.unlink()
    stats, worst, block, cells = run["sampler"], run["fit_health"], run["block"], run["by_cell"]

    def row(name, s):
        return [name, _fmt(s["crps_mm"]), _fmt(s["brier"]), _fmt(s["heavy_crps_mm"]), f"{s['n']:,}",
                f"{s['n_heavy']}", _fmt(s["obs_max_mm"]), _fmt(s["fcst_largest_mm"])]

    header = ["forecast", "CRPS (mm)", "Brier", "heavy-rain CRPS (mm)", "hours", "heavy hours",
              "obs max (mm)", "largest draw (mm)"]
    names = {"model": version, "hrrr": "raw HRRR", "climatology": "climatology"}
    block_rows = [row(names[w], s) for w, s in run["scores"]["domain"].items()]
    focal_rows = [row(names[w], s) for w, s in run["scores"]["focal"].items()]
    base = _v1_baseline(model_config.FOCAL_LEAD_TIME)
    if base:
        focal_rows.insert(1, row(V1_BASELINE, base))

    clim = {(c["east"], c["north"]): c for c in cells["climatology"]}
    cell_rows = []
    for c in sorted(cells["model"], key=lambda c: (-c["north"], c["east"])):
        k = clim[(c["east"], c["north"])]
        cell_rows.append([
            f"{c['east']:+d}, {c['north']:+d}",
            _fmt(1 - c["crps_mm"] / k["crps_mm"]), _fmt(1 - c["brier"] / k["brier"]),
            f"{c['n_heavy']}", _fmt(c["obs_max_mm"]), _fmt(c["fcst_largest_mm"]),
        ])

    notes = results._load_notes()["versions"].get(version, {})
    side = block["side"]
    sections = [f"# {version} {kind} report", "[← All results](../README.md)"]
    if notes.get("description"):
        sections.append(f"**{notes['description']}.** {notes.get('takeaways', '')}".strip())
    sections += [
        "*Interim report. The v2 metrics and plots are still to be chosen, so this page lists the "
        "saved scores only.*",
        f"Generated {run['generated']}. Fitted on {_fmt_windows(run['train_windows'])} "
        f"over a {side} x {side} block of cells around the focal cell at lead "
        f"{', '.join(map(str, block['lead_time_h']))} h; scored on {_fmt_windows(run['scored_windows'])}.",
        "## Fit health",
        f"Worst R-hat {worst['max_rhat']:.4f}, smallest bulk ESS {worst['min_ess_bulk']:.0f} and tail "
        f"ESS {worst['min_ess_tail']:.0f} across {len(run.get('fit_summary', [None])) - 1} parameters. "
        f"{stats['divergences']} divergences, {stats['max_treedepth_draws']} draws at the max tree depth, "
        f"{stats['leapfrog_per_draw']:g} leapfrog steps per draw. Fit {stats.get('fit_seconds', 0) / 60:.0f} min, "
        f"predict {stats.get('predict_seconds', 0) / 60:.1f} min.",
        "## Focal cell",
        f"The focal cell at {model_config.FOCAL_LEAD_TIME} h, with {V1_BASELINE} (fitted to this cell alone) "
        "for comparison. Lower is better.",
        results._table(header, focal_rows),
        "## Whole block",
        f"All {block['cells']} cells pooled.",
        results._table(header, block_rows),
        "## Appendix",
        "<details><summary>Scores by cell</summary>",
        "Cells are given as offsets from the focal cell (east, north). Skill is against climatology, "
        "so higher is better.",
        results._table(["cell (east, north)", "CRPS skill", "Brier skill", "heavy hours",
                        "obs max (mm)", "largest draw (mm)"], cell_rows),
        "</details>",
    ]
    path = out_dir / f"{kind}.md"
    path.write_text("\n\n".join(s for s in sections if s) + "\n")
    print(f"Saved report to {path}")
    return path
