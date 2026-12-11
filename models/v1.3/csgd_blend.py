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
AMOUNT = "total_precipitation_surface"
# Rows per reduce_sum_static chunk: fixed so draws don't depend on the thread count
GRAINSIZE = 500
# Mode search: starts per lead (targeted, then random) and Laplace draws per mode
N_RANDOM_STARTS = 10
LAPLACE_DRAWS = 1000
TARGETED_STARTS = [
    dict(alpha=-2.0, amount_coef=1.0, weight=0.1, beta=[0.7], spread=1.9, shift=0.25),  # mostly HRRR
    dict(alpha=-2.0, amount_coef=1.0, weight=0.9, beta=[0.7], spread=1.9, shift=0.25),  # mostly radar
    dict(alpha=-0.5, amount_coef=0.5, weight=0.5, beta=[0.5], spread=1.1, shift=1.9),  # near the cap
]


class ModelV13(PrecipitationForecastModel):
    """v1.2 with HRRR and radar combined into one amount, log1p(w * radar + (1 - w) * hrrr), with
    the radar weight w fitted at each lead. In v1.2 each had its own log-scale coefficient, so their
    effects multiplied and hours with both high got far too much rain.

    At short leads the posterior has a second mode with a large shift (5-27 mm), so the shift is
    capped at SHIFT_MAX_MM. To check that no other mode remains under the cap, each lead is
    optimized from several starts, and chains start in the mode with the most posterior mass
    (Laplace estimate).
    """

    threaded = True

    def __init__(self):
        self.mode_search = None  # per-lead table of the modes found, set by initial_values

    def priors(self) -> dict:
        # v0.8 priors with the HRRR coefficient's prior on the blended amount, plus a flat prior
        # on the radar weight, applied independently at every lead. Other predictors:
        # precipitable_water_atmosphere (standardized).
        return {
            "prior_alpha_mu": -1.0,  # HRRR dry, average moisture: latent mean ~0.37 mm (e^-1)
            "prior_alpha_sigma": 1.0,  # 1 sd spans a latent mean of ~0.14-1 mm
            # 1 sd range: forecast coef 0.5-1.5 (a 1 mm forecast multiplies the mean by 1.4-2.8), moisture coef 0-1 (1-2.7x per sd)
            # Same as the HRRR coefficient in v0.8
            "prior_amount_mu": 1.0,
            "prior_amount_sigma": 0.5,
            "prior_weight_a": 1.0,  # uniform on 0-1
            "prior_weight_b": 1.0,
            "prior_beta_mu": [0.5],
            "prior_beta_sigma": [0.5],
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
        # Amounts stay in mm; the Stan model blends them before the log1p.
        X_t = super().transform_parameters(X, X_reference)
        return X_t.assign(total_precipitation_surface=X["total_precipitation_surface"])

    def select_forecasts(
        self, X: Dataset[ForecastVariables]
    ) -> Dataset[ForecastVariables]:
        leads = np.array(LEAD_TIMES_H, dtype="timedelta64[h]").astype(X.lead_time.dtype)
        return self.filter_focal_cell(X).sel(lead_time=leads)

    def model_inputs(self, flat: FlatData, use_likelihood: bool) -> dict:
        cols = {name: i for i, name in enumerate(flat.predictors)}
        X = np.asarray(flat.stan_data["X"])
        other = [i for name, i in cols.items() if name not in (AMOUNT, RADAR_PREDICTOR)]
        return dict(
            **{**flat.stan_data, "X": X[:, other], "K": len(other)},
            hrrr=X[:, cols[AMOUNT]],
            radar=X[:, cols[RADAR_PREDICTOR]],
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
                hrrr=np.asarray(data["hrrr"])[rows],
                radar=np.asarray(data["radar"])[rows],
                N_lead=1,
                lead_idx=np.ones(int(rows.sum()), dtype=int),
            )
            for key in ("init_idx", "valid_idx", "cell_idx"):
                one.pop(key, None)
            starts = TARGETED_STARTS + [
                dict(
                    alpha=rng.uniform(-3, 3),
                    amount_coef=rng.uniform(0, 2),
                    weight=rng.uniform(0.02, 0.98),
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
                    amount_coef=[start["amount_coef"]],
                    weight=[start["weight"]],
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
                       and np.isclose(p["weight[1]"], m["opt"].optimized_params_dict["weight[1]"], atol=0.05)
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
                        "amount coef": round(p["amount_coef[1]"], 2),
                        "radar weight": round(p["weight[1]"], 2),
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
                    amount_coef=[float(d["amount_coef[1]"]) for d in draw],
                    weight=[float(d["weight[1]"]) for d in draw],
                    beta=[[float(d[f"beta[1,{k + 1}]"]) for k in range(data["K"])] for d in draw],
                    spread=[float(d["spread[1]"]) for d in draw],
                    shift=[float(d["shift[1]"]) for d in draw],
                )
            )
        return inits

    def simulate(self, params: dict, data: dict, rng: np.random.Generator) -> np.ndarray:
        """Predictive draws matching the Stan model, in chunks of draws to limit memory."""
        li = np.asarray(data["lead_idx"]) - 1
        hrrr, radar, X = (np.asarray(data[k]) for k in ("hrrr", "radar", "X"))
        n_draws = params["alpha"].shape[0]
        out = np.empty((n_draws, len(li)), dtype=np.float32)
        for start in range(0, n_draws, 250):
            d = slice(start, start + 250)
            w = params["weight"][d][:, li]
            log_m = (
                params["alpha"][d][:, li]
                + params["amount_coef"][d][:, li] * np.log1p(w * radar + (1 - w) * hrrr)
                + np.einsum("nk,dnk->dn", X, params["beta"][d][:, li, :])
            )
            m = np.exp(log_m)
            shape = m / params["spread"][d][:, li] ** 2
            z = rng.gamma(shape, m / shape) - params["shift"][d][:, li]
            out[d] = np.where(z < data["censor"], 0.0, z)
        return out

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
