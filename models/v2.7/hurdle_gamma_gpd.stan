// Hurdle model for hourly precipitation over a block of cells at one lead time. v2.3 (per-cell
// intercepts, partially pooled and correlated) with J standardized neighbourhood predictors Z in
// both parts: the HRRR max and wet share in three rings, and the distance to the nearest rain,
// in the same hour and in the hours before and after.
// They overlap, so they enter through a QR decomposition (Z = Q R) and the sampler works on
// theta = R * nbhd; the priors are on nbhd, the coefficients per sd of each predictor.
// Both parts use the v1.3 blended amount, log1p(w * radar + (1 - w) * hrrr), each with its own
// weight, plus Z and the other predictors X.
// Part 1 (hurdle): whether the hour had rainfall (Y >= rain_threshold), logistic regression.
// Part 2 (amount): for hours with rainfall, Y is gamma with mean m (log link, linear in the
// predictors) and sd c * m^p, with p fitted at each lead (v1.5 fixes p at 0.5). Wet hours'
// geometric mean is ~1 mm, so c (the sd at 1 mm) and p are only weakly tied. Dry hours are
// predicted as exactly 0 mm.
// v2.7: above tail_threshold (5 mm) the gamma's density is replaced by a generalized Pareto tail
// that keeps the gamma's chance of passing 5 mm. Its scale is its own, log(sigma) = tail_a +
// tail_b * blend, so excesses can be larger when HRRR and radar are dry (storms HRRR missed).
// One shape xi sets how far the tail reaches. (Tying the scale to the gamma's density at 5 mm
// made xi do the scale's job and the far tail ran away.)
// The chance of rain uses Stan's GLM likelihood, whose gradient is hand-coded, and both parts
// build each lead's linear predictor with one matrix product instead of copying the coefficients
// to every row. With v2.5's predictors this gives v2.5's log density about 1.8x faster per
// gradient. Single lead only.
// Each part's likelihood is summed in parallel with reduce_sum_static, whose fixed chunking gives
// the same draws for any number of threads. Predictive draws are made in Python
// (ModelV27.simulate) so every row of every draw isn't written to CSV.
functions {
    vector linear(array[] int rows, array[] int li, array[] int cell_idx, vector hrrr,
                  vector radar, matrix Q, matrix X, vector alpha, vector cell,
                  vector coef, vector weight, matrix theta, matrix beta) {
        int n = size(rows);
        vector[n] w = weight[li];
        matrix[n, rows(theta)] lin = Q[rows] * theta' + X[rows] * beta';
        vector[n] pick;
        for (i in 1:n) pick[i] = lin[i, li[i]];
        return alpha[li] + cell[cell_idx[rows]]
               + coef[li] .* log1p(w .* radar[rows] + (1 - w) .* hrrr[rows]) + pick;
    }
    real hurdle_log_lik(array[] int rows, int start, int end, array[] int did_rain,
                   array[] int lead_idx, array[] int cell_idx, vector hrrr, vector radar,
                   matrix Q, matrix X, vector alpha, vector cell, vector coef,
                   vector weight, matrix theta, matrix beta) {
        array[size(rows)] int li = lead_idx[rows];
        vector[size(rows)] w = weight[li];
        vector[size(rows)] base = alpha[li] + cell[cell_idx[rows]]
                                    + coef[li] .* log1p(w .* radar[rows] + (1 - w) .* hrrr[rows]);
        // Single lead: theta and beta have one row
        return bernoulli_logit_glm_lpmf(did_rain[rows] | append_col(Q[rows], X[rows]), base,
                                        append_row(theta[1]', beta[1]'));
    }
    real amount_log_lik(array[] int rows, int start, int end, vector Y, array[] int lead_idx,
                   array[] int cell_idx, vector hrrr, vector radar, matrix Q, matrix X,
                   vector alpha, vector cell, vector coef, vector weight, matrix theta,
                   matrix beta, vector spread, vector power) {
        array[size(rows)] int li = lead_idx[rows];
        vector[size(rows)] log_m = linear(rows, li, cell_idx, hrrr, radar, Q, X, alpha,
                                          cell, coef, weight, theta, beta);
        vector[size(rows)] m = exp(log_m);
        // shape = m^2 / sd^2 with sd = c * m^p
        vector[size(rows)] shape = exp((2 - 2 * power[li]) .* log_m) ./ square(spread[li]);
        return gamma_lpdf(Y[rows] | shape, shape ./ m);
    }
    real tail_log_lik(array[] int rows, int start, int end, vector Y, array[] int lead_idx,
                      array[] int cell_idx, vector hrrr, vector radar, matrix Q, matrix X,
                      vector alpha, vector cell, vector coef, vector weight, matrix theta,
                      matrix beta, vector spread, vector power, vector tail_a, vector tail_b,
                      vector xi, real u) {
        int n = size(rows);
        array[n] int li = lead_idx[rows];
        vector[n] log_m = linear(rows, li, cell_idx, hrrr, radar, Q, X, alpha, cell, coef,
                                 weight, theta, beta);
        vector[n] shape = exp((2 - 2 * power[li]) .* log_m) ./ square(spread[li]);
        vector[n] rate = shape ./ exp(log_m);
        vector[n] w = weight[li];
        vector[n] log_sigma = tail_a[li] + tail_b[li] .* log1p(w .* radar[rows] + (1 - w) .* hrrr[rows]);
        vector[n] k = xi[li];
        real lp = 0;
        // The gamma's chance of passing u
        for (i in 1:n) lp += gamma_lccdf(u | shape[i], rate[i]);
        // GPD density of the excess over u
        return lp + sum(-log_sigma - (1 + 1 ./ k) .* log1p(k .* (Y[rows] - u) .* exp(-log_sigma)));
    }
}
data {
    int<lower=1> N; // number of rows
    int<lower=1> K; // number of other predictors
    matrix[N, K] X;
    vector<lower=0>[N] hrrr;  // HRRR forecast amount (mm)
    vector<lower=0>[N] radar;  // radar-only amount in the hour ending at init (mm)
    int<lower=1> J; // number of neighbourhood predictors
    matrix[N, J] Z;  // neighbourhood predictors, standardized
    vector<lower=0>[N] Y;
    int<lower=1> N_lead;
    array[N] int<lower=1, upper=N_lead> lead_idx;
    int<lower=1> N_cell;
    array[N] int<lower=1, upper=N_cell> cell_idx;

    real<lower=0> rain_threshold;  // mm; hours at or above this are determined to have rainfall
    real<lower=rain_threshold> tail_threshold;  // mm; the GPD tail starts here

    // Hurdle (logit scale)
    real prior_alpha_mu_hurdle;
    real<lower=0> prior_alpha_sigma_hurdle;
    real prior_coef_mu_hurdle;  // coefficient on the blended amount
    real<lower=0> prior_coef_sigma_hurdle;
    vector[K] prior_beta_mu_hurdle;
    vector<lower=0>[K] prior_beta_sigma_hurdle;
    // Rain amount in rainy hours (log of the mean in mm)
    real prior_alpha_mu_amount;
    real<lower=0> prior_alpha_sigma_amount;
    real prior_coef_mu_amount;
    real<lower=0> prior_coef_sigma_amount;
    vector[K] prior_beta_mu_amount;
    vector<lower=0>[K] prior_beta_sigma_amount;
    vector[J] prior_nbhd_mu_hurdle;  // coefficients per sd of the neighbourhood predictors
    vector<lower=0>[J] prior_nbhd_sigma_hurdle;
    vector[J] prior_nbhd_mu_amount;
    vector<lower=0>[J] prior_nbhd_sigma_amount;
    real prior_spread_mu;  // lognormal prior on c
    real<lower=0> prior_spread_sigma;
    real prior_power_mu;  // normal prior on p
    real<lower=0> prior_power_sigma;
    real<lower=0> prior_tau_sigma_hurdle;  // half-normal prior on the sd of the cell offsets
    real<lower=0> prior_tau_sigma_amount;
    real<lower=0> prior_rho_a;  // beta prior on (rho + 1) / 2, the LKJ prior for two offsets
    real<lower=0> prior_rho_b;
    real<lower=0> prior_weight_a;  // beta prior on both radar weights
    real<lower=0> prior_weight_b;
    real prior_tail_a_mu;  // GPD scale: log(sigma) = tail_a + tail_b * blend
    real<lower=0> prior_tail_a_sigma;
    real prior_tail_b_mu;
    real<lower=0> prior_tail_b_sigma;
    real prior_xi_mu;  // GPD shape
    real<lower=0> prior_xi_sigma;

    int<lower=0, upper=1> use_likelihood;
    int<lower=1> grainsize;  // rows per chunk; fixed so results don't depend on thread count
}
transformed data {
    // The GLM likelihood uses theta[1] and beta[1]; more leads need it per lead
    if (N_lead > 1) reject("This program fits one lead time; N_lead = ", N_lead);
    // Thin QR, scaled so Q's columns have about unit sd
    matrix[N, J] Q = qr_thin_Q(Z) * sqrt(N - 1);
    matrix[J, J] R_inv = inverse(qr_thin_R(Z) / sqrt(N - 1));
    array[N] int did_rain;
    for (n in 1:N) did_rain[n] = Y[n] >= rain_threshold;
    array[N] int all_rows = linspaced_int_array(N, 1, N);
    array[sum(did_rain)] int wet_rows;
    {
        int i = 1;
        for (n in 1:N) {
            if (did_rain[n]) {
                wet_rows[i] = n;
                i += 1;
            }
        }
    }
    // Wet hours below the tail threshold (gamma) and at or above it (GPD tail)
    int N_tail = 0;
    for (n in 1:N) N_tail += Y[n] >= tail_threshold;
    array[size(wet_rows) - N_tail] int bulk_rows;
    array[N_tail] int tail_rows;
    {
        int b = 1;
        int t = 1;
        for (n in wet_rows) {
            if (Y[n] >= tail_threshold) {
                tail_rows[t] = n;
                t += 1;
            } else {
                bulk_rows[b] = n;
                b += 1;
            }
        }
    }
}
parameters {
    vector[N_lead] alpha_hurdle;
    vector[N_lead] coef_hurdle;
    vector<lower=0, upper=1>[N_lead] weight_hurdle;  // share of the blend from radar
    matrix[N_lead, J] theta_hurdle;  // R * nbhd_hurdle
    matrix[N_lead, K] beta_hurdle;
    vector[N_lead] alpha_amount;
    vector[N_lead] coef_amount;
    vector<lower=0, upper=1>[N_lead] weight_amount;
    matrix[N_lead, J] theta_amount;
    matrix[N_lead, K] beta_amount;
    vector<lower=0>[N_lead] spread;  // c: sd of the amount is c * m^p
    vector[N_lead] power;  // p
    // Cell offsets, non-centred: cell = tau * (correlated standard normals)
    vector[N_cell] z_hurdle;
    vector[N_cell] z_amount;
    real<lower=0> tau_hurdle;  // sd of the cells' chance of rain intercepts (logit scale)
    real<lower=0> tau_amount;  // sd of the cells' amount intercepts (log scale)
    real<lower=-1, upper=1> rho_cell;
    vector[N_lead] tail_a;  // GPD log scale at a dry blend
    vector[N_lead] tail_b;  // and its slope on the blended amount
    vector<lower=0, upper=0.5>[N_lead] xi;  // GPD shape  // correlation between a cell's two offsets
}
transformed parameters {
    vector[N_cell] cell_hurdle = tau_hurdle * z_hurdle;
    vector[N_cell] cell_amount = tau_amount * (rho_cell * z_hurdle + sqrt(1 - square(rho_cell)) * z_amount);
    // Coefficients per sd of each neighbourhood predictor (a linear map, so no Jacobian)
    matrix[N_lead, J] nbhd_hurdle = theta_hurdle * R_inv';
    matrix[N_lead, J] nbhd_amount = theta_amount * R_inv';
}
model {
    alpha_hurdle ~ normal(prior_alpha_mu_hurdle, prior_alpha_sigma_hurdle);
    coef_hurdle ~ normal(prior_coef_mu_hurdle, prior_coef_sigma_hurdle);
    alpha_amount ~ normal(prior_alpha_mu_amount, prior_alpha_sigma_amount);
    coef_amount ~ normal(prior_coef_mu_amount, prior_coef_sigma_amount);
    for (l in 1:N_lead) {
        beta_hurdle[l]' ~ normal(prior_beta_mu_hurdle, prior_beta_sigma_hurdle);
        beta_amount[l]' ~ normal(prior_beta_mu_amount, prior_beta_sigma_amount);
        nbhd_hurdle[l]' ~ normal(prior_nbhd_mu_hurdle, prior_nbhd_sigma_hurdle);
        nbhd_amount[l]' ~ normal(prior_nbhd_mu_amount, prior_nbhd_sigma_amount);
    }
    weight_hurdle ~ beta(prior_weight_a, prior_weight_b);
    weight_amount ~ beta(prior_weight_a, prior_weight_b);
    spread ~ lognormal(prior_spread_mu, prior_spread_sigma);
    power ~ normal(prior_power_mu, prior_power_sigma);
    z_hurdle ~ std_normal();
    z_amount ~ std_normal();
    tau_hurdle ~ normal(0, prior_tau_sigma_hurdle);
    tau_amount ~ normal(0, prior_tau_sigma_amount);
    target += beta_lpdf((rho_cell + 1) / 2 | prior_rho_a, prior_rho_b);
    tail_a ~ normal(prior_tail_a_mu, prior_tail_a_sigma);
    tail_b ~ normal(prior_tail_b_mu, prior_tail_b_sigma);
    xi ~ normal(prior_xi_mu, prior_xi_sigma);
    if (use_likelihood) {
        target += reduce_sum_static(hurdle_log_lik, all_rows, grainsize, did_rain, lead_idx,
                                    cell_idx, hrrr, radar, Q, X, alpha_hurdle,
                                    cell_hurdle, coef_hurdle, weight_hurdle, theta_hurdle,
                                    beta_hurdle);
        target += reduce_sum_static(amount_log_lik, bulk_rows, grainsize, Y, lead_idx, cell_idx,
                                    hrrr, radar, Q, X, alpha_amount, cell_amount,
                                    coef_amount, weight_amount, theta_amount, beta_amount, spread,
                                    power);
        target += reduce_sum_static(tail_log_lik, tail_rows, grainsize, Y, lead_idx, cell_idx,
                                    hrrr, radar, Q, X, alpha_amount, cell_amount,
                                    coef_amount, weight_amount, theta_amount, beta_amount, spread,
                                    power, tail_a, tail_b, xi, tail_threshold);
    }
}
