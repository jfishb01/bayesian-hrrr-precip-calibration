"""The model version the app runs, and its saved fits.

Works for any version that is a models.basin_model.BasinModel. After changing MODEL_VERSION, run
python -m app.export_parameters on a computer that has the version's fits.
"""

import json
from pathlib import Path

import numpy as np

from models.base_model import PrecipitationForecastModel
from models.basin_model import BasinModel

MODEL_VERSION = "v3.3"
PARAMETERS_FILE = Path(__file__).with_name("parameters.npz")
DRAWS = 500  # posterior draws kept per lead, evenly spaced


def get_model() -> BasinModel:
    model = PrecipitationForecastModel.from_version(MODEL_VERSION)
    if not isinstance(model, BasinModel):
        raise ValueError(f"{MODEL_VERSION} doesn't forecast the whole basin, so the app can't run it")
    return model


def save() -> None:
    """Save MODEL_VERSION's fits for the app, replacing the ones there now."""
    model = get_model()
    params, scales = [], []
    for h in model.lead_hours:
        lead = model.saved_params(h)
        n = len(next(iter(lead.values())))
        pick = ((np.arange(DRAWS) + 0.5) * n / DRAWS).astype(int)
        # Draws only need single precision, which halves the file
        params.append({k: v[pick].astype(np.float32) for k, v in lead.items()})
        scales.append(model.saved_scale(h))
    np.savez_compressed(
        PARAMETERS_FILE, version=MODEL_VERSION, dependence=json.dumps(model.saved_dependence()),
        mean=np.stack([s[0] for s in scales]), sd=np.stack([s[1] for s in scales]),
        **{f"param_{k}": np.stack([p[k] for p in params]) for k in model.parameters},
    )


def load() -> tuple[BasinModel, dict]:
    """The model, and its saved fits as mean, sd and param_<name>, each with a row per lead hour."""
    with np.load(PARAMETERS_FILE) as f:
        saved = str(f["version"])
        if saved != MODEL_VERSION:
            raise ValueError(
                f"The app is set to {MODEL_VERSION} but the saved fits are {saved}'s. "
                "Run python -m app.export_parameters"
            )
        params = {k: f[k] for k in f.files if k not in ("version", "dependence")}
        dependence = json.loads(str(f["dependence"]))
    model = get_model()
    model.set_dependence(dependence)
    return model, params
