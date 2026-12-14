"""Interim report for v2 runs (a block of cells at one lead time).

The v2 report's metrics and plots are still to be designed, so for now a run saves its scores
(block, focal cell and each cell), fit health and thinned draws, and writes a short summary
with the focal cell set against v1.8 at the same lead.
"""

import json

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


def _v1_baseline(lead_h: int):
    """The v1 baseline's focal-cell scores at lead_h, or None if it hasn't been run."""
    path = results.version_dir(V1_BASELINE) / "scores_validation.json"
    if not path.exists():
        return None
    rows = json.loads(path.read_text()).get("by_lead", {}).get("model", [])
    return next((r for r in rows if r["lead_time_h"] == lead_h), None)


def _fmt(v, digits=3):
    return "" if v is None or pd.isna(v) else f"{v:.{digits}g}"


def save_interim_report(model, fit_diagnostics, scores, kind, scored_windows, stats, pred, X, y):
    import model_harness as mh

    version = model.model_dir().name
    out_dir = results.version_dir(version)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in (out_dir / "images").glob(f"*_{kind}.png"):
        old.unlink()
    generated = pd.Timestamp.now()
    lead_hours = [int(h) for h in pred.lead_time.values / np.timedelta64(1, "h")]
    n_cells = pred.sizes["x"] * pred.sizes["y"]
    worst = {
        "max_rhat": float(fit_diagnostics["R_hat"].max()),
        "min_ess_bulk": float(fit_diagnostics["ESS_bulk"].min()),
        "min_ess_tail": float(fit_diagnostics["ESS_tail"].min()),
    }
    cells = _cell_records(scores)
    meta = {
        "generated": f"{generated:%Y-%m-%d %H:%M}",
        "watershed": model_config.TARGET_WATERSHED,
        "train_windows": [[f"{pd.Timestamp(t):%Y-%m-%d}" for t in w] for w in model_config.TRAIN_WINDOWS],
        "scored_windows": [[f"{pd.Timestamp(t):%Y-%m-%d}" for t in w] for w in scored_windows],
        "sampler": stats,
        "fit_health": worst,
        "block": {"cells": n_cells, "side": pred.sizes["x"], "lead_time_h": lead_hours},
        "by_cell": cells,
        "report": "v2-interim",
    }
    results.write_scores(version, kind, scores, meta)
    report_v1.save_draws(pred, X, y, out_dir / f"draws_{kind}.npz", model_config.SEED)

    def row(name, df, scale):
        r = df[df.scale == scale].iloc[0]
        return [name, _fmt(r.crps_mm), _fmt(r.brier), _fmt(r.heavy_crps_mm), f"{int(r.n):,}",
                f"{int(r.n_heavy)}", _fmt(r.obs_max_mm), _fmt(r.fcst_largest_mm)]

    header = ["forecast", "CRPS (mm)", "Brier", "heavy-rain CRPS (mm)", "hours", "heavy hours",
              "obs max (mm)", "largest draw (mm)"]
    names = {"model": version, "hrrr": "raw HRRR", "climatology": "climatology"}
    block_rows = [row(names[w], df, "domain") for w, df in scores.items()]
    focal_rows = [row(names[w], df, "focal") for w, df in scores.items()]
    base = _v1_baseline(model_config.FOCAL_LEAD_TIME)
    if base:
        focal_rows.insert(1, [V1_BASELINE, _fmt(base["crps_mm"]), _fmt(base["brier"]),
                              _fmt(base["heavy_crps_mm"]), f"{base['n']:,}", f"{base['n_heavy']}",
                              _fmt(base["obs_max_mm"]), _fmt(base["fcst_largest_mm"])])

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
    side = pred.sizes["x"]
    sections = [f"# {version} {kind} report", "[← All results](../README.md)"]
    if notes.get("description"):
        sections.append(f"**{notes['description']}.** {notes.get('takeaways', '')}".strip())
    sections += [
        "*Interim report. The v2 metrics and plots are still to be chosen, so this page lists the "
        "saved scores only.*",
        f"Generated {generated:%Y-%m-%d %H:%M}. Fitted on {mh._fmt_windows(model_config.TRAIN_WINDOWS)} "
        f"over a {side} x {side} block of cells around the focal cell at lead "
        f"{', '.join(map(str, lead_hours))} h; scored on {mh._fmt_windows(scored_windows)}.",
        "## Fit health",
        f"Worst R-hat {worst['max_rhat']:.4f}, smallest bulk ESS {worst['min_ess_bulk']:.0f} and tail "
        f"ESS {worst['min_ess_tail']:.0f} across {len(fit_diagnostics) - 1} parameters. "
        f"{stats['divergences']} divergences, {stats['max_treedepth_draws']} draws at the max tree depth, "
        f"{stats['leapfrog_per_draw']:g} leapfrog steps per draw. Fit {stats.get('fit_seconds', 0) / 60:.0f} min, "
        f"predict {stats.get('predict_seconds', 0) / 60:.1f} min.",
        "## Focal cell",
        f"The focal cell at {model_config.FOCAL_LEAD_TIME} h, with {V1_BASELINE} (fitted to this cell alone) "
        "for comparison. Lower is better.",
        results._table(header, focal_rows),
        "## Whole block",
        f"All {n_cells} cells pooled.",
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
