"""Model versions the app can run, one package each (v3.2 is app/models/v3_2).

A version's package has two modules:
    simulate  N_LEADS, N_STORMS, map_cells(params) and simulate(run, leads, cells, params, storms)
    export    collect(), the arrays that its simulate module needs as params

Only one version's fits are saved at a time, in PARAMETERS_FILE. They record their version, which
decides the code the app uses.
"""

import importlib
from pathlib import Path

import numpy as np

PARAMETERS_FILE = Path(__file__).parents[1] / "parameters.npz"


def versions() -> list[str]:
    return sorted(p.parent.name.replace("_", ".") for p in Path(__file__).parent.glob("v*/simulate.py"))


def module(version: str, name: str):
    """The simulate or export module of a version such as "v3.2"."""
    if version not in versions():
        raise ValueError(f"The app has no code for model {version}, only {', '.join(versions())}")
    return importlib.import_module(f"app.models.{version.replace('.', '_')}.{name}")


def saved_version() -> str:
    """The version of the saved fits."""
    with np.load(PARAMETERS_FILE) as f:
        return str(f["version"])


def load_parameters() -> dict:
    with np.load(PARAMETERS_FILE) as f:
        return {k: f[k] for k in f.files if k != "version"}
