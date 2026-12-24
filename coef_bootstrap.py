"""90% intervals for v3.1's coefficients from resampling whole days (python coef_bootstrap.py), and a
test of whether they change from lead to lead by more than chance.

The Stan intervals treat every cell and hour as independent, but a storm wets most of the block for
hours, so they are too narrow. Each part is refitted by maximum likelihood, and each day's pull on
the coefficients (its score times the inverse Hessian) is worked out once. A resample adds up the
pulls of its days, which matches full refits closely and is far cheaper. The same days are drawn at
every lead, so a change between leads gets its own uncertainty. Saves the intervals as distances from
the estimate, and the tests, to results/v3.1/coef_intervals_validation.json for report_v3.
"""

import json

import numpy as np
from scipy import optimize, special

import results
from models.base_model import PrecipitationForecastModel

VERSION = "v3.1"
BLOCK_DAYS = 3  # storms can last past a day's end
N_BOOT = 2000
SEED = 6300
FIRST_LEAD = 3  # changes are tested from here, after the clear drop in the first hours
DAY0 = np.datetime64("2021-01-01T12", "h")  # days start at 12 UTC, when summer storms are rarest


def gamma_nll(t, M, y):
    """Mean negative log likelihood of gamma amounts with sd = c * mean^p, and its gradient."""
    nb = M.shape[1]
    log_m, p = M @ t[:nb], t[nb + 1]
    log_k = np.clip((2 - 2 * p) * log_m - 2 * t[nb], -20, 20)
    k, r = np.exp(log_k), y * np.exp(-log_m)
    ll = k * (log_k - log_m) + (k - 1) * np.log(y) - k * r - special.gammaln(k)
    return -ll.mean(), -gamma_scores(t, M, y).mean(0)


def gamma_scores(t, M, y):
    nb = M.shape[1]
    log_m, p = M @ t[:nb], t[nb + 1]
    log_k = np.clip((2 - 2 * p) * log_m - 2 * t[nb], -20, 20)
    k, r = np.exp(log_k), y * np.exp(-log_m)
    dk = k * (log_k + 1 - log_m + np.log(y) - r - special.digamma(k))
    dm = k * (r - 1) + (2 - 2 * p) * dk
    return np.column_stack([M * dm[:, None], -2 * dk, -2 * log_m * dk])


def fit_amount(M, y):
    """Estimates (log c and p last), scores by row and the Hessian."""
    start = np.r_[np.log(y.mean()), np.zeros(M.shape[1] - 1), 0.0, 1.0]
    fit = optimize.minimize(gamma_nll, start, args=(M, y), jac=True, method="L-BFGS-B",
                            options=dict(maxiter=1000, ftol=1e-11, gtol=1e-6))
    if not fit.success:
        raise RuntimeError(fit.message)
    H = np.array([gamma_nll(fit.x + e, M, y)[1] - gamma_nll(fit.x - e, M, y)[1]
                  for e in 1e-5 * np.eye(len(fit.x))]) * len(y) / 2e-5
    return fit.x, gamma_scores(fit.x, M, y), (H + H.T) / 2


def fit_chance(M, wet):
    b = np.zeros(M.shape[1])
    for _ in range(30):
        q = special.expit(M @ b)
        H = M.T @ (M * (q * (1 - q))[:, None])
        step = np.linalg.solve(H, M.T @ (wet - q))
        b += step
        if np.abs(step).max() < 1e-8:
            return b, M * (wet - q)[:, None], H
    raise RuntimeError("logistic fit did not converge")


def day_counts(days):
    """How often each day is drawn in each resample, in blocks of days within each summer."""
    rng = np.random.default_rng(SEED)
    W = np.zeros((N_BOOT, len(days)))
    for year in np.unique(days // 365):
        s = np.flatnonzero(days // 365 == year)
        first = rng.integers(0, len(s), (N_BOOT, -(-len(s) // BLOCK_DAYS)))
        pick = (first[:, :, None] + np.arange(BLOCK_DAYS)).reshape(N_BOOT, -1)[:, :len(s)] % len(s)
        np.add.at(W, (np.arange(N_BOOT)[:, None], s[pick]), 1)
    return W


def change_tests(est, moves):
    """Per coefficient, the largest change between neighbouring leads in standard deviations of that
    change, and how often resampling alone gives one as large somewhere. Also per part, over all of
    its coefficients at once. est is {name: leads}, moves is {name: leads x resamples}."""
    out, nulls = {}, {}
    for c in est:
        change, null = np.diff(est[c]), np.diff(moves[c], axis=0)
        sd = null.std(1)
        z = change / sd
        nulls[c] = np.abs((null - null.mean(1, keepdims=True)) / sd[:, None]).max(0)
        k = int(np.abs(z).argmax())
        out[c] = dict(lead=FIRST_LEAD + k, change=float(change[k]), sds=float(abs(z[k])),
                      p=float((nulls[c] >= abs(z[k])).mean()), outside=int((np.abs(z) > 1.645).sum()),
                      steps=len(z))
    parts = {}
    for part in ("hurdle", "amount"):
        cs = [c for c in est if c.split(".")[0].endswith(part)]
        top = max(out[c]["sds"] for c in cs)
        parts[part] = float((np.max([nulls[c] for c in cs], axis=0) >= top).mean())
    return out, parts


def main():
    m = PrecipitationForecastModel.from_version(VERSION)
    X, y = m.load_data()
    X = m.select_forecasts(X)
    pulls = {}  # name -> per lead (estimate, days, pull of each day)
    for h in m.lead_hours:
        _, flat, d = m.lead_inputs(X, X, y, h)
        init = flat.row_index.get_level_values("init_time").values.astype("datetime64[h]")
        days = np.floor((init + np.timedelta64(h, "h") - DAY0) / np.timedelta64(24, "h")).astype(int)
        days, day = np.unique(days, return_inverse=True)
        Y, n_cell, cell = np.asarray(d["Y"]), d["N_cell"], np.asarray(d["cell_idx"])
        wet = Y >= d["rain_threshold"]
        offsets = (cell[:, None] == np.arange(1, n_cell)).astype(float)
        offsets[cell == n_cell] = -1  # sum to zero, as in Stan
        ones, moist = np.ones(len(Y)), np.asarray(d["X"])
        M_h = np.column_stack([ones, moist, d["Z_h"], offsets])
        M_a = np.column_stack([ones, np.log1p(d["hrrr"]), moist, d["Z_a"], offsets])[wet]
        names_h = ["alpha_hurdle.1", "beta_hurdle.1.1"] + [f"nbhd_hurdle.1.{j + 1}" for j in range(d["J_h"])]
        names_a = ["alpha_amount.1", "coef_amount.1", "beta_amount.1.1"] + [
            f"nbhd_amount.1.{j + 1}" for j in range(d["J_a"])]
        for names, part_day, (t, U, H) in ((names_h, day, fit_chance(M_h, wet.astype(float))),
                                           (names_a, day[wet], fit_amount(M_a, Y[wet]))):
            by_day = np.zeros((len(days), len(t)))
            np.add.at(by_day, part_day, U)
            D = np.linalg.solve(H, by_day.T).T
            cols = dict(zip(names, range(len(names))))
            if names is names_a:
                cols.update({"spread.1": -2, "power.1": -1})
            for c, j in cols.items():
                pulls.setdefault(c, []).append((t[j], days, D[:, j]))
        print("lead", h, "done", flush=True)
    all_days = np.unique(np.concatenate([x[1] for x in pulls["alpha_hurdle.1"]]))
    W = day_counts(all_days) - 1
    est, moves, intervals = {}, {}, {}
    for c, by_lead in pulls.items():
        est[c] = np.array([t for t, _, _ in by_lead])
        moves[c] = np.array([W[:, np.searchsorted(all_days, days)] @ D for _, days, D in by_lead])
        if c == "spread.1":  # fitted as its log
            moves[c] = np.exp(est[c][:, None] + moves[c]) - np.exp(est[c][:, None])
        intervals[c] = {str(h): [float(q) for q in np.quantile(x, [0.05, 0.95])]
                        for h, x in zip(m.lead_hours, moves[c])}
    late = [i for i, h in enumerate(m.lead_hours) if h >= FIRST_LEAD]
    tested = [c for c in est if c.split(".")[0].endswith(("hurdle", "amount"))]
    tests, parts = change_tests({c: est[c][late] for c in tested}, {c: moves[c][late] for c in tested})
    path = results.version_dir(VERSION) / "coef_intervals_validation.json"
    path.write_text(json.dumps(dict(intervals=intervals, first_lead=FIRST_LEAD, tests=tests, part_p=parts)))
    print("saved", path)


if __name__ == "__main__":
    main()
