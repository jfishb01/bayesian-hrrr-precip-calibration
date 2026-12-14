import numpy as np
import pandas as pd
import xarray as xr
from pandera.typing.xarray import Dataset
from scipy.special import logsumexp

import model_config
from datatypes import ForecastVariables
from ingestion import constants, hrrr, mrms
from models.base_model import FlatData, PrecipitationForecastModel

# Amounts below this are treated as no rain (MRMS noise floor; matches the 0.1 mm wet-hour threshold)
CENSOR_MM = 0.1
# Lead times fitted (hours): dense early, where observed rain at init should matter most
LEAD_TIMES_H = [1, 2, 3, 6, 12, 18]
# Upper bound on the shift (mm). The low-shift mode sits near 0.25 mm at every lead. At short leads
# there is also a mode with shift ~5-27 mm that mimics a censored normal and has no physical
# meaning, and at lead 1 it is very slow to sample. The cap rules it out.
SHIFT_MAX_MM = 2.0
# Radar-only MRMS in the hour ending at init_time. It is out within minutes, so it is available
# when the HRRR run is published (pass 2 takes about an hour longer).
RADAR_VAR = "precipitation_radar_only_surface"
RADAR_PREDICTOR = "radar_precipitation_at_init"
# Rows per reduce_sum_static chunk: fixed so draws don't depend on the thread count
GRAINSIZE = 500
# Mode search: starts per lead (two targeted, the rest random) and Laplace draws per mode
N_RANDOM_STARTS = 10
LAPLACE_DRAWS = 1000
TARGETED_STARTS = [
    dict(alpha=-2.0, beta=[1.0, 0.7, 0.0], spread=1.9, shift=0.25),  # v1.0 fit, no radar
    dict(alpha=-2.0, beta=[0.5, 0.5, 1.0], spread=1.5, shift=1.9),  # strong radar, near the cap
]


class ModelV12(PrecipitationForecastModel):
    """v1.0 plus the radar-only MRMS amount at the focal cell in the hour ending at init_time as a
    third predictor (log1p), with its own coefficient at each lead.

    At short leads the posterior has a second mode with a large shift (5-27 mm), so the shift is
    capped at SHIFT_MAX_MM. To check that no other mode remains under the cap, each lead is
    optimized from several starts, and chains start in the mode with the most posterior mass
    (Laplace estimate).
    """

    threaded = True

    def __init__(self):
        self.mode_search = None  # per-lead table of the modes found, set by initial_values

    def priors(self) -> dict:
        # v0.8 priors plus one for the radar coefficient, applied independently at every lead.
        # Predictors: log1p(total_precipitation_surface), precipitable_water_atmosphere
        # (standardized) and log1p(radar at init).
        return {
            "prior_alpha_mu": -1.0,  # HRRR dry, average moisture: latent mean ~0.37 mm (e^-1)
            "prior_alpha_sigma": 1.0,  # 1 sd spans a latent mean of ~0.14-1 mm
            # 1 sd range: forecast coef 0.5-1.5 (a 1 mm forecast multiplies the mean by 1.4-2.8), moisture coef 0-1 (1-2.7x per sd)
            # Radar coef 1 sd range 0-1, from no use at long leads to as strong as HRRR at short ones
            "prior_beta_mu": [1.0, 0.5, 0.5],
            "prior_beta_sigma": [0.5, 0.5, 0.5],
            "prior_spread_mu": 0.0,  # c median 1 (sd = sqrt of the mean), 1 sd range ~0.37-2.7
            "prior_spread_sigma": 1.0,
            "prior_shift_mu": -1.0,  # shift median ~0.37 mm, 1 sd range ~0.14-1 mm
            "prior_shift_sigma": 1.0,
        }

    def load_data(self, windows=None, assume_downloaded: bool = True):
        X, y = super().load_data(windows, assume_downloaded)
        windows = model_config.TRAIN_WINDOWS if windows is None else windows
        cache_dir = constants.cache_dir(model_config.TARGET_WATERSHED)
        grid = hrrr.load_grid(cache_dir, model_config.BUFFER_CELLS)
        radar = xr.concat(
            [
                mrms.rate_to_hourly_mm(
                    mrms.regrid_to_grid(mrms.load(cache_dir, s, e, [RADAR_VAR]), grid)[RADAR_VAR]
                )
                for s, e in windows
            ],
            dim="time",
        )
        at_init = radar.reindex(time=X.init_time.values)
        # A few hours (~0.3%) have no radar-only file; use pass 2 for that hour instead. If both
        # are missing (6 runs in training, 1 in validation), assume no rain, so every version in
        # the group is scored on the same forecasts.
        pass2 = y["precipitation_surface"].reindex(time=X.init_time.values)
        at_init = at_init.fillna(pass2).fillna(0).rename(time="init_time").drop_vars(
            ["latitude", "longitude"], errors="ignore"
        )
        radar_x = at_init.broadcast_like(X["precipitable_water_atmosphere"])
        X = X.assign({RADAR_PREDICTOR: radar_x.transpose(*X["precipitable_water_atmosphere"].dims)})
        return ForecastVariables.validate(X), y

    def transform_parameters(self, X, X_reference):
        X_t = super().transform_parameters(X, X_reference)
        return X_t.assign({RADAR_PREDICTOR: np.log1p(X[RADAR_PREDICTOR])})

    def select_forecasts(
        self, X: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        leads = np.array(LEAD_TIMES_H, dtype="timedelta64[h]").astype(X.lead_time.dtype)
        return self.filter_focal_cell(X).sel(lead_time=leads)

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        return dict(
            **flat.stan_data,
            censor=CENSOR_MM,
            shift_max=SHIFT_MAX_MM,
            grainsize=GRAINSIZE,
            **self.priors(),
            use_likelihood=int(use_likelihood),
        )

    def initial_values(self, data: dict, chains: int) -> list:
        rng = np.random.default_rng(model_config.SEED)
        model = self.stan_model()
        found, per_lead = [], []
        for lead in range(1, data["N_lead"] + 1):
            rows = np.asarray(data["lead_idx"]) == lead
            one = dict(
                data,
                N=int(rows.sum()),
                X=np.asarray(data["X"])[rows],
                Y=np.asarray(data["Y"])[rows],
                N_lead=1,
                lead_idx=np.ones(int(rows.sum()), dtype=int),
            )
            for key in ("init_idx", "valid_idx", "cell_idx"):
                one.pop(key, None)
            starts = TARGETED_STARTS + [
                dict(
                    alpha=rng.uniform(-3, 3),
                    beta=list(rng.uniform(-0.5, 2, data["K"])),
                    spread=float(np.exp(rng.uniform(-1.5, 1))),
                    shift=float(rng.uniform(0.02, 0.98) * SHIFT_MAX_MM),
                )
                for _ in range(N_RANDOM_STARTS)
            ]
            modes = []
            for start in starts:
                init = dict(
                    alpha=[start["alpha"]],
                    beta=[start["beta"]],
                    spread=[start["spread"]],
                    shift=[start["shift"]],
                )
                try:
                    opt = model.optimize(
                        data=one, inits=init, seed=model_config.SEED, jacobian=True, iter=5000
                    )
                except RuntimeError:
                    continue  # this start failed to converge
                p = opt.optimized_params_dict
                if any(np.isclose(p["lp__"], m["opt"].optimized_params_dict["lp__"], atol=0.5)
                       and np.isclose(p["shift[1]"], m["opt"].optimized_params_dict["shift[1]"], rtol=0.05)
                       for m in modes):
                    continue  # same mode as an earlier start
                lap = model.laplace_sample(
                    data=one, mode=opt, draws=LAPLACE_DRAWS, seed=model_config.SEED
                )
                d = lap.draws_pd()
                # Importance-sampling estimate of the mode's log posterior mass (up to a constant)
                log_mass = float(logsumexp(d["log_p__"] - d["log_q__"]) - np.log(len(d)))
                modes.append(dict(opt=opt, lap=d, log_mass=log_mass))
            best = max(modes, key=lambda m: m["log_mass"])
            per_lead.append(best)
            for m in modes:
                p = m["opt"].optimized_params_dict
                found.append(
                    {
                        "lead (h)": LEAD_TIMES_H[lead - 1],
                        "log density": round(p["lp__"], 1),
                        "log mass": round(m["log_mass"], 1),
                        "alpha": round(p["alpha[1]"], 2),
                        "spread": round(p["spread[1]"], 2),
                        "shift (mm)": round(p["shift[1]"], 2),
                        "chosen": "yes" if m is best else "",
                    }
                )
        self.mode_search = pd.DataFrame(found)
        # Each chain starts at a different Laplace draw around its lead's chosen mode.
        inits = []
        for c in range(chains):
            draw = [m["lap"].iloc[c] for m in per_lead]
            inits.append(
                dict(
                    alpha=[float(d["alpha[1]"]) for d in draw],
                    beta=[[float(d[f"beta[1,{k + 1}]"]) for k in range(data["K"])] for d in draw],
                    spread=[float(d["spread[1]"]) for d in draw],
                    shift=[float(d["shift[1]"]) for d in draw],
                )
            )
        return inits

    def report_sections(self) -> list[str]:
        if self.mode_search is None:
            return []
        rows = [
            "| " + " | ".join(str(v) for v in r) + " |"
            for r in self.mode_search.itertuples(index=False)
        ]
        return [
            "## Mode search",
            f"Each lead was optimized from {len(TARGETED_STARTS) + N_RANDOM_STARTS} starts "
            f"({len(TARGETED_STARTS)} targeted, {N_RANDOM_STARTS} random). Every distinct mode found "
            "is listed with its log density at the peak and a Laplace importance-sampling estimate of "
            f"its log posterior mass. The shift is capped at {SHIFT_MAX_MM} mm. Chains start at Laplace "
            "draws around the mode with the most mass. Because every chain starts in the same mode, "
            "R-hat cannot flag multimodality, so this table is the check.",
            "\n".join(
                [
                    "| " + " | ".join(self.mode_search.columns) + " |",
                    "| " + " | ".join("---" for _ in self.mode_search.columns) + " |",
                    *rows,
                ]
            ),
        ]
