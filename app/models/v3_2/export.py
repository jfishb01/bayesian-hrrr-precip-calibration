"""The basin fits, their predictor scaling and the copula, from scratch/."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from app.models.v3_2.simulate import N_LEADS

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scratch/basin_12h"))

DRAWS = 500  # posterior draws kept per lead, evenly spaced
PARAMETERS = [
    "alpha_hurdle", "beta_hurdle", "nbhd_hurdle", "cell_hurdle", "tau_hurdle",
    "alpha_amount", "beta_amount", "nbhd_amount", "cell_amount", "tau_amount",
    "coef_amount", "spread", "power", "rho_cell",
]  # fmt: skip


def lead_dir(h: int) -> Path:
    return ROOT / ("scratch/basin_12h" if h == 12 else f"scratch/basin_leads/lead{h:02d}")


def collect() -> dict:
    """The arrays simulate.py needs as params."""
    from data import cells  # scratch/basin_12h/data.py

    c = cells()
    out = {name: [] for name in [*PARAMETERS, "mean", "sd"]}
    for h in range(1, N_LEADS + 1):
        fit = lead_dir(h) / "fit"
        chains = sorted(fit.glob("*_[1-4].csv"))
        if len(chains) != 4:
            raise FileNotFoundError(f"Expected 4 chains in {fit}, found {len(chains)}")
        draws = pd.concat([pd.read_csv(f, comment="#") for f in chains])
        draws = draws.iloc[((np.arange(DRAWS) + 0.5) * len(draws) / DRAWS).astype(int)]
        for name in PARAMETERS:
            out[name].append(draws[[k for k in draws if k.split(".")[0] == name]].values)
        scale = np.load(fit / "scale.npz")
        out["mean"].append(scale["mu"])
        out["sd"].append(scale["sd"])
    copula = json.loads((ROOT / "scratch/basin_copula/copula.json").read_text())
    arrays = {k: np.stack(v) for k, v in out.items()}
    # Draws only need single precision, which halves the file
    arrays.update({k: arrays[k].astype(np.float32) for k in PARAMETERS})
    return dict(
        arrays, range_km=copula["range_km"], power_kernel=copula["power"], rho=copula["rho"],
        cell_x=c.x.values, cell_y=c.y.values, cell_fitted=c.fit.values,
    )
