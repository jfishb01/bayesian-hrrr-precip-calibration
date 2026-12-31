"""Model versions the app can run, one package each (v3.3 is app/models/v3_3).

A version's package has two modules:
    simulate  N_LEADS, N_STORMS, map_cells(params) and simulate(run, leads, cells, params, storms)
    export    collect(), the arrays that its simulate module needs as params

MODEL_VERSION is the one the app runs. Only one version's fits are saved at a time, in
PARAMETERS_FILE, so run app.export_parameters after changing it.
"""

import importlib
from pathlib import Path

import numpy as np

MODEL_VERSION = "v3.3"
PARAMETERS_FILE = Path(__file__).parents[1] / "parameters.npz"


def versions() -> list[str]:
    return sorted(p.parent.name.replace("_", ".") for p in Path(__file__).parent.glob("v*/simulate.py"))


def module(version: str, name: str):
    """The simulate or export module of a version such as "v3.3"."""
    if version not in versions():
        raise ValueError(f"The app has no code for model {version}, only {', '.join(versions())}")
    return importlib.import_module(f"app.models.{version.replace('.', '_')}.{name}")


def load_parameters() -> dict:
    """The saved fits, which must be MODEL_VERSION's."""
    with np.load(PARAMETERS_FILE) as f:
        saved = str(f["version"])
        if saved != MODEL_VERSION:
            raise ValueError(
                f"The app is set to {MODEL_VERSION} but the saved fits are {saved}'s. "
                "Run python -m app.export_parameters"
            )
        return {k: f[k] for k in f.files if k != "version"}
