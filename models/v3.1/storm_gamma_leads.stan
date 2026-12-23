// Hurdle model for hourly precipitation over a block of cells at every lead time. v3.0 with the
// rings replaced by storm features, each part with its own, and no radar blend.
// Per lead: per-cell intercepts (partially pooled, correlated, summing to zero), moisture, and
// standardized storm features. The rain/no-rain part sees the distance to the nearest HRRR rain,
// the nearest storm's size and the neighbourhood sum of HRRR rain; the amount part sees the
// storm's intensity, its size and the neighbourhood sum, plus log1p of the cell's own HRRR amount.
// Each part's storm features enter through its own QR decomposition, done per lead in Python
// (Z = Q R within each lead's rows); the sampler works on theta = R * nbhd and the priors are on
// nbhd, the coefficients per sd of each feature.
// Part 1 (hurdle): whether the hour had rainfall (Y >= rain_threshold), logistic regression.
// Part 2 (amount): for hours with rainfall, Y is gamma with mean m (log link) and sd c * m^p.
// Dry hours are predicted as exactly 0 mm.
// Each lead's rows are summed separately with reduce_sum_static, whose fixed chunking gives the
// same draws for any number of threads. Predictive draws are made in Python (ModelV31.simulate).
functions {
    real hurdle_log_lik(array[] int rows, int start, int end, array[] int did_rain,
                        array[] int cell_idx, matrix Q, matrix X, real alpha, vector cell,
                        vector theta, vector beta) {
        return bernoulli_logit_glm_lpmf(did_rain[rows] | append_col(Q[rows], X[rows]),
                                        alpha + cell[cell_idx[rows]], append_row(theta, beta));
    }
    real amount_log_lik(array[] int rows, int start, int end, vector Y, array[] int cell_idx,
                        vector hrrr, matrix Q, matrix X, real alpha, vector cell, real coef,
                        vector theta, vector beta, real spread, real power) {
        vector[size(rows)] log_m = alpha + cell[cell_idx[rows]] + coef * log1p(hrrr[rows])
                                   + Q[rows] * theta + X[rows] * beta;
        vector[size(rows)] m = exp(log_m);
        // shape = m^2 / sd^2 with sd = c * m^p
        vector[size(rows)] shape = exp((2 - 2 * power) * log_m) / square(spread);
        return gamma_lpdf(Y[rows] | shape, shape ./ m);
    }
}
data {
    int<lower=1> N; // number of rows
    int<lower=1> K; // number of other predictors
    matrix[N, K] X;
    vector<lower=0>[N] hrrr;  // HRRR forecast amount (mm)
    int<lower=1> J_h;  // storm features in each part
    int<lower=1> J_a;
    matrix[N, J_h] Q_h;  // per-lead thin QR of each part's standardized features
    matrix[N, J_a] Q_a;
    vector<lower=0>[N] Y;
    int<lower=1> N_lead;
    array[N_lead] matrix[J_h, J_h] R_inv_h;  // per lead: nbhd = R^-1 theta
    array[N_lead] matrix[J_a, J_a] R_inv_a;
    array[N] int<lower=1, upper=N_lead> lead_idx;
    int<lower=1> N_cell;
    array[N] int<lower=1, upper=N_cell> cell_idx;
    // Rows grouped by lead: all rows, and the wet rows, each with its count per lead
    array[N] int<lower=1, upper=N> lead_rows;
    array[N_lead] int<lower=1> lead_count;
    int<lower=1> N_wet;
    array[N_wet] int<lower=1, upper=N> wet_rows;
    array[N_lead] int<lower=1> wet_count;

    real<lower=0> rain_threshold;  // mm; hours at or above this are determined to have rainfall

    // Hurdle (logit scale)
    real prior_alpha_mu_hurdle;
    real<lower=0> prior_alpha_sigma_hurdle;
    vector[K] prior_beta_mu_hurdle;
    vector<lower=0>[K] prior_beta_sigma_hurdle;
    // Rain amount in rainy hours (log of the mean in mm)
    real prior_alpha_mu_amount;
    real<lower=0> prior_alpha_sigma_amount;
    real prior_coef_mu_amount;  // coefficient on log1p(hrrr)
    real<lower=0> prior_coef_sigma_amount;
    vector[K] prior_beta_mu_amount;
    vector<lower=0>[K] prior_beta_sigma_amount;
    vector[J_h] prior_nbhd_mu_hurdle;  // coefficients per sd of the storm features
    vector<lower=0>[J_h] prior_nbhd_sigma_hurdle;
    vector[J_a] prior_nbhd_mu_amount;
    vector<lower=0>[J_a] prior_nbhd_sigma_amount;
    real prior_spread_mu;  // lognormal prior on c
    real<lower=0> prior_spread_sigma;
    real prior_power_mu;  // normal prior on p
    real<lower=0> prior_power_sigma;
    real<lower=0> prior_tau_sigma_hurdle;  // half-normal prior on the sd of the cell offsets
    real<lower=0> prior_tau_sigma_amount;
    real<lower=0> prior_rho_a;  // beta prior on (rho + 1) / 2, the LKJ prior for two offsets
    real<lower=0> prior_rho_b;

    int<lower=0, upper=1> use_likelihood;
    int<lower=1> grainsize;  // rows per chunk; fixed so results don't depend on thread count
}
transformed data {
    array[N] int did_rain;
    for (n in 1:N) did_rain[n] = Y[n] >= rain_threshold;
    array[N_lead] int lead_start;
    array[N_lead] int wet_start;
    lead_start[1] = 1;
    wet_start[1] = 1;
    for (l in 2:N_lead) {
        lead_start[l] = lead_start[l - 1] + lead_count[l - 1];
        wet_start[l] = wet_start[l - 1] + wet_count[l - 1];
    }
}
parameters {
    vector[N_lead] alpha_hurdle;
    matrix[N_lead, J_h] theta_hurdle;  // R * nbhd_hurdle
    matrix[N_lead, K] beta_hurdle;
    vector[N_lead] alpha_amount;
    vector[N_lead] coef_amount;
    matrix[N_lead, J_a] theta_amount;
    matrix[N_lead, K] beta_amount;
    vector<lower=0>[N_lead] spread;  // c: sd of the amount is c * m^p
    vector[N_lead] power;  // p
    // Cell offsets by lead, centred and summing to zero, so alpha is the block's average.
    // Each cell has thousands of hours, so centred samples far better than non-centred here.
    array[N_lead] sum_to_zero_vector[N_cell] cell_h;
    array[N_lead] sum_to_zero_vector[N_cell] cell_a;
    vector<lower=0>[N_lead] tau_hurdle;  // sd of the cells' chance of rain intercepts (logit)
    vector<lower=0>[N_lead] tau_amount;  // sd of the cells' amount intercepts (log scale)
    vector<lower=-1, upper=1>[N_lead] rho_cell;  // correlation between a cell's two offsets
}
transformed parameters {
    matrix[N_lead, N_cell] cell_hurdle;
    matrix[N_lead, N_cell] cell_amount;
    // Coefficients per sd of each storm feature (a linear map, so no Jacobian)
    matrix[N_lead, J_h] nbhd_hurdle;
    matrix[N_lead, J_a] nbhd_amount;
    for (l in 1:N_lead) {
        cell_hurdle[l] = cell_h[l]';
        cell_amount[l] = cell_a[l]';
        nbhd_hurdle[l] = theta_hurdle[l] * R_inv_h[l]';
        nbhd_amount[l] = theta_amount[l] * R_inv_a[l]';
    }
}
model {
    alpha_hurdle ~ normal(prior_alpha_mu_hurdle, prior_alpha_sigma_hurdle);
    alpha_amount ~ normal(prior_alpha_mu_amount, prior_alpha_sigma_amount);
    coef_amount ~ normal(prior_coef_mu_amount, prior_coef_sigma_amount);
    for (l in 1:N_lead) {
        beta_hurdle[l]' ~ normal(prior_beta_mu_hurdle, prior_beta_sigma_hurdle);
        beta_amount[l]' ~ normal(prior_beta_mu_amount, prior_beta_sigma_amount);
        nbhd_hurdle[l]' ~ normal(prior_nbhd_mu_hurdle, prior_nbhd_sigma_hurdle);
        nbhd_amount[l]' ~ normal(prior_nbhd_mu_amount, prior_nbhd_sigma_amount);
        target += beta_lpdf((rho_cell[l] + 1) / 2 | prior_rho_a, prior_rho_b);
    }
    spread ~ lognormal(prior_spread_mu, prior_spread_sigma);
    power ~ normal(prior_power_mu, prior_power_sigma);
    // Each cell's two offsets are bivariate normal with sds tau and correlation rho
    for (l in 1:N_lead) {
        row_vector[N_cell] zh = cell_hurdle[l] / tau_hurdle[l];
        row_vector[N_cell] za = (cell_amount[l] / tau_amount[l] - rho_cell[l] * zh)
                                / sqrt(1 - square(rho_cell[l]));
        target += std_normal_lpdf(zh) + std_normal_lpdf(za)
                  - N_cell * (log(tau_hurdle[l]) + log(tau_amount[l])
                              + 0.5 * log1m(square(rho_cell[l])));
    }
    tau_hurdle ~ normal(0, prior_tau_sigma_hurdle);
    tau_amount ~ normal(0, prior_tau_sigma_amount);
    if (use_likelihood) {
        for (l in 1:N_lead) {
            target += reduce_sum_static(hurdle_log_lik,
                                        segment(lead_rows, lead_start[l], lead_count[l]),
                                        grainsize, did_rain, cell_idx, Q_h, X,
                                        alpha_hurdle[l], cell_hurdle[l]', theta_hurdle[l]',
                                        beta_hurdle[l]');
            target += reduce_sum_static(amount_log_lik,
                                        segment(wet_rows, wet_start[l], wet_count[l]),
                                        grainsize, Y, cell_idx, hrrr, Q_a, X,
                                        alpha_amount[l], cell_amount[l]', coef_amount[l],
                                        theta_amount[l]', beta_amount[l]', spread[l], power[l]);
        }
    }
}
