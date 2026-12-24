from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import gammaincinv, ndtr

import model_config
from models.base_model import PrecipitationForecastModel

# Load v3.1 by path (its directory name isn't a valid package name) for its data and Stan program
_v31 = type(PrecipitationForecastModel.from_version("v3.1"))

# Leads used to fit the correlation between cells, which barely changes with lead
SPACE_LEADS_H = [1, 6, 12, 18]
# Kernel powers tried. At 2 the correlation matrix is nearly singular
POWERS = [1.0, 1.2, 1.4, 1.6, 1.8]
# Draws used to fit the copula, each covering every training run
FIT_DRAWS = 20
CHUNK = 100  # draws simulated at a time, to limit memory


def quantile(u, p_rain, shape, scale) -> np.ndarray:
    """Hurdle and amount from one uniform: dry below 1 - p, then the amount's quantile."""
    out = np.zeros(u.shape, dtype=np.float32)
    wet = u > 1 - p_rain
    p = p_rain[wet]
    v = np.clip((u[wet] - (1 - p)) / p, 1e-12, 1 - 1e-12)
    out[wet] = gammaincinv(shape[wet], v) * scale[wet]
    return out


class ModelV32(_v31):
    """v3.1 with its predictive draws linked across cells and lead times by a Gaussian copula.

    v3.1 draws each cell and hour on its own, so its storms are patchy and short-lived. Here each
    run's draw follows one latent normal field. Cells d km apart correlate at exp(-(d / L)^a), as
    in v2.8, and the field carries over from one lead hour to the next with correlation rho, as in
    v1.8. L, a and rho are the same at every lead and are chosen on the training summers after the
    fit. Each cell and hour keeps v3.1's distribution, so v3.1's fits are reused.
    """

    fits_from = "v3.1"

    def __init__(self):
        super().__init__()
        self.range_km = self.power = self.rho = None
        self.dependence = None
        self._fields = {}

    def stan_model(self):
        return _v31().stan_model()

    def lead_inputs(self, X, X_reference, y, h: int):
        Xh, flat, data = super().lead_inputs(X, X_reference, y, h)
        # For the copula (unused by Stan). Runs are numbered over all of X, so they line up
        # between leads even if a lead is missing some
        runs = flat.row_index.get_level_values("init_time").values
        data.update(
            lead_h=h, n_runs=X.sizes["init_time"],
            run_idx=np.searchsorted(X.init_time.values, runs),
            cell_y_km=np.asarray(flat.cells.get_level_values(0), dtype=float) / 1000,
            cell_x_km=np.asarray(flat.cells.get_level_values(1), dtype=float) / 1000,
        )
        return Xh, flat, data

    @staticmethod
    def _distances(data: dict) -> np.ndarray:
        y, x = data["cell_y_km"], data["cell_x_km"]
        return np.hypot(y[:, None] - y[None, :], x[:, None] - x[None, :])

    @staticmethod
    def _marginals(params: dict, data: dict, d):
        """Chance of rain and the gamma's shape and scale, (draws, rows), for the draws d."""
        li = np.asarray(data["lead_idx"]) - 1
        ci = np.asarray(data["cell_idx"]) - 1
        X = np.asarray(data["X"])

        def linear(part, Z):
            return (params[f"alpha_{part}"][d][:, li] + params[f"cell_{part[0]}"][d][:, li, ci]
                    + np.einsum("nj,dnj->dn", Z, params[f"nbhd_{part}"][d][:, li, :])
                    + np.einsum("nk,dnk->dn", X, params[f"beta_{part}"][d][:, li, :]))

        p_rain = 1 / (1 + np.exp(-linear("hurdle", np.asarray(data["Z_h"]))))
        log_m = (linear("amount", np.asarray(data["Z_a"]))
                 + params["coef_amount"][d][:, li] * np.log1p(np.asarray(data["hrrr"])))
        shape = np.exp((2 - 2 * params["power"][d][:, li]) * log_m) / params["spread"][d][:, li] ** 2
        return p_rain, shape, np.exp(log_m) / shape

    @staticmethod
    def _noise(rng, n_draws, n_runs, dist, range_km, power) -> np.ndarray:
        """Standard normal fields (draws, runs, cells), correlated between cells."""
        chol = np.linalg.cholesky(np.exp(-(dist / range_km) ** power)).astype(np.float32)
        return rng.standard_normal((n_draws, n_runs, len(dist)), dtype=np.float32) @ chol.T

    def _step(self, n_draws: int, data: dict, rng) -> np.ndarray:
        """The latent field at this lead, carried on from the stream's previous lead."""
        noise = self._noise(rng, n_draws, data["n_runs"], self._distances(data), self.range_km,
                            self.power)
        h = data["lead_h"]
        if self.stream in self._fields:
            last, field = self._fields[self.stream]
            if h <= last:
                raise ValueError(f"Leads must be simulated in order, got {h} h after {last} h")
            r = self.rho ** (h - last)
            noise = np.float32(r) * field + np.float32(np.sqrt(1 - r**2)) * noise
        self._fields[self.stream] = (h, noise)
        return noise

    def simulate(self, params: dict, data: dict, rng: np.random.Generator) -> np.ndarray:
        if self.rho is None:
            raise ValueError("Call fit_dependence_by_lead before simulate")
        n_draws = params["alpha_hurdle"].shape[0]
        field = self._step(n_draws, data, rng)
        rows = data["run_idx"], np.asarray(data["cell_idx"]) - 1
        out = np.empty((n_draws, len(rows[0])), dtype=np.float32)
        for start in range(0, n_draws, CHUNK):
            d = slice(start, start + CHUNK)
            u = ndtr(field[d][:, rows[0], rows[1]].astype(np.float64))
            out[d] = quantile(u, *self._marginals(params, data, d))
        return out

    # Choosing L, a and rho

    @staticmethod
    def _space_corr(values, dist) -> np.ndarray:
        """Correlation of log1p amounts between cells at each distance, over hours with rain in
        the block, averaged over draws. values is (draws, runs, cells)."""
        iu = np.triu_indices(len(dist), 1)
        bins = np.unique(np.round(dist[iu], 2), return_inverse=True)[1]
        per_draw = []
        for v in values:
            v = v[(v >= model_config.RAIN_THRESHOLD_MM).any(1)]
            per_draw.append(np.corrcoef(np.log1p(v).T)[iu])
        c = np.mean(per_draw, axis=0)
        return np.bincount(bins, c) / np.bincount(bins)

    @staticmethod
    def _time_corr(a, b) -> float:
        """Correlation of log1p amounts between two leads of the same runs, over both's runs."""
        a, b = np.log1p(a).ravel(), np.log1p(b).ravel()
        ok = np.isfinite(a) & np.isfinite(b)
        return float(np.corrcoef(a[ok], b[ok])[0, 1])

    def fit_dependence_by_lead(self, lead_params, rng: np.random.Generator) -> dict:
        """Choose L, a and rho so the training draws correlate like the observations. lead_params
        yields (lead hour, parameter draws, Stan data) for each lead, in order. L and a match the
        correlation at every distance, and rho the average lag-1 correlation."""
        seeds = {}
        leads = {}
        for h, params, data in lead_params:
            pick = np.linspace(0, params["alpha_hurdle"].shape[0] - 1, FIT_DRAWS).astype(int)
            rows = data["run_idx"], np.asarray(data["cell_idx"]) - 1
            obs = np.full((1, data["n_runs"], data["N_cell"]), np.nan)
            obs[0][rows] = data["Y"]
            leads[h] = {"rows": rows, "obs": obs, "data": data,
                        "marginals": [a.astype(np.float32) for a in self._marginals(params, data, pick)]}
            seeds[h] = int(rng.integers(2**31))
        hours = list(leads)
        dist = self._distances(leads[hours[0]]["data"])
        km = np.unique(np.round(dist[np.triu_indices(len(dist), 1)], 2))

        def noise(h, range_km, power):
            # The same random numbers at every setting tried
            n_runs = leads[h]["obs"].shape[1]
            return self._noise(np.random.default_rng(seeds[h]), FIT_DRAWS, n_runs, dist, range_km, power)

        def amounts(h, field):
            rows = leads[h]["rows"]
            out = np.full(field.shape, np.nan, dtype=np.float32)
            u = ndtr(field[:, rows[0], rows[1]].astype(np.float64))
            out[:, rows[0], rows[1]] = quantile(u, *leads[h]["marginals"])
            return out

        def full_runs(a):
            return a[:, ~np.isnan(a[0]).any(1)]

        with ThreadPoolExecutor(4) as pool:
            space_leads = [h for h in SPACE_LEADS_H if h in leads] or hours
            observed = np.array([self._space_corr(full_runs(leads[h]["obs"]), dist) for h in space_leads])

            def space(range_km, power):
                return np.array(list(pool.map(
                    lambda h: self._space_corr(full_runs(amounts(h, noise(h, range_km, power))), dist),
                    space_leads)))

            best = None
            for power in POWERS:
                found = minimize_scalar(
                    lambda x: ((space(np.exp(x), power) - observed) ** 2).mean(),
                    bounds=(np.log(10), np.log(300)), method="bounded", options={"xatol": 0.03})
                print(f"  a = {power}: L = {np.exp(found.x):.0f} km, rms error {found.fun ** 0.5:.4f}",
                      flush=True)
                if best is None or found.fun < best[0]:
                    best = (found.fun, float(np.exp(found.x)), power)
            self.range_km, self.power = round(best[1], 1), best[2]
            linked_space = space(self.range_km, self.power).mean(0)
            alone_space = space(1e-3, 1.0).mean(0)

            fields = dict(zip(hours, pool.map(lambda h: noise(h, self.range_km, self.power), hours)))

            def paths(rho):
                z, latent = None, {}
                for i, h in enumerate(hours):
                    r = rho ** (h - hours[i - 1]) if i else 0
                    z = fields[h] if z is None else (
                        np.float32(r) * z + np.float32(np.sqrt(1 - r**2)) * fields[h])
                    latent[h] = z
                return dict(zip(hours, pool.map(lambda h: amounts(h, latent[h]), hours)))

            def lag(values, k):
                """Average over the pairs of leads k hours apart."""
                pairs = [(h, h + k) for h in hours if h + k in leads]
                return np.mean([self._time_corr(values[a], values[b]) for a, b in pairs]) if pairs else np.nan

            obs = {h: leads[h]["obs"] for h in hours}
            target = lag(obs, 1)
            if np.isnan(target):
                raise ValueError("Fitting rho needs at least two leads one hour apart")
            lo, hi = 0.0, 0.99
            for _ in range(9):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if lag(paths(mid), 1) < target else (lo, mid)
            self.rho = round((lo + hi) / 2, 3)
            linked, alone = paths(self.rho), paths(0.0)

        self._fields = {}
        self.dependence = {
            "range_km": self.range_km, "power": self.power, "rho": self.rho,
            "space": [{"distance (km)": round(float(d), 1), "observed": float(o), "independent draws": float(i),
                       "copula draws": float(c)}
                      for d, o, i, c in zip(km, observed.mean(0), alone_space, linked_space)],
            "time": [{"lag (h)": k, "observed": float(lag(obs, k)), "independent hours": float(lag(alone, k)),
                      "copula draws": float(lag(linked, k))}
                     for k in (1, 2, 3, 6) if any(h + k in leads for h in hours)],
        }
        print(f"Copula: L = {self.range_km} km, a = {self.power}, rho = {self.rho}", flush=True)
        return self.dependence
