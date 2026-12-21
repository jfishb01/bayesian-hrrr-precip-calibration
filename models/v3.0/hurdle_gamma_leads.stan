// Hurdle model for hourly precipitation over a block of cells at every lead time. v2.6 with
// every parameter separate by lead, the cell offsets and their sd and correlation included, so
// the leads share nothing and each lead's posterior is the one a fit at that lead alone gives.
// Per lead: per-cell intercepts (partially pooled, correlated) and J standardized neighbourhood
// predictors in both parts, the HRRR max and wet share in three rings and the distance to the
// nearest rain, in the same hour and in the hours before and after.
// The neighbourhood predictors enter through a QR decomposition done per lead in Python
// (Z = Q R within each lead's rows), and the sampler works on theta = R * nbhd; the priors are on
// nbhd, the coefficients per sd of each predictor.
// Both parts use the v1.3 blended amount, log1p(w * radar + (1 - w) * hrrr), each with its own
// weight, plus Q and the other predictors X.
// Part 1 (hurdle): whether the hour had rainfall (Y >= rain_threshold), logistic regression.
// Part 2 (amount): for hours with rainfall, Y is gamma with mean m (log link) and sd c * m^p.
// Dry hours are predicted as exactly 0 mm.
// Each lead's rows are summed separately, the chance of rain with Stan's GLM likelihood, each in
// parallel with reduce_sum_static, whose fixed chunking gives the same draws for any number of
// threads. Predictive draws are made in Python (ModelV30.simulate).
functions {
    vector base(array[] int rows, array[] int cell_idx, vector hrrr, vector radar,
                real alpha, vector cell, real coef, real weight) {
        return alpha + cell[cell_idx[rows]]
               + coef * log1p(weight * radar[rows] + (1 - weight) * hrrr[rows]);
    }
    real hurdle_log_lik(array[] int rows, int start, int end, int l, array[] int did_rain,
                        array[] int cell_idx, vector hrrr, vector radar, matrix Q, matrix X,
                        real alpha, vector cell, real coef, real weight, vector theta,
                        vector beta) {
        return bernoulli_logit_glm_lpmf(did_rain[rows] | append_col(Q[rows], X[rows]),
                                        base(rows, cell_idx, hrrr, radar, alpha, cell, coef,
                                             weight),
                                        append_row(theta, beta));
    }
    real amount_log_lik(array[] int rows, int start, int end, int l, vector Y,
                        array[] int cell_idx, vector hrrr, vector radar, matrix Q, matrix X,
                        real alpha, vector cell, real coef, real weight, vector theta,
                        vector beta, real spread, real power) {
        vector[size(rows)] log_m = base(rows, cell_idx, hrrr, radar, alpha, cell, coef, weight)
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
    vector<lower=0>[N] radar;  // radar-only amount in the hour ending at init (mm)
    int<lower=1> J; // number of neighbourhood predictors
    matrix[N, J] Q;  // per-lead thin QR of the standardized neighbourhood predictors
    vector<lower=0>[N] Y;
    int<lower=1> N_lead;
    array[N_lead] matrix[J, J] R_inv;  // per lead: nbhd = R^-1 theta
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
    // Cell offsets by lead, non-centred: cell = tau * (correlated standard normals)
    matrix[N_lead, N_cell] z_hurdle;
    matrix[N_lead, N_cell] z_amount;
    vector<lower=0>[N_lead] tau_hurdle;  // sd of the cells' chance of rain intercepts (logit)
    vector<lower=0>[N_lead] tau_amount;  // sd of the cells' amount intercepts (log scale)
    vector<lower=-1, upper=1>[N_lead] rho_cell;  // correlation between a cell's two offsets
}
transformed parameters {
    matrix[N_lead, N_cell] cell_hurdle;
    matrix[N_lead, N_cell] cell_amount;
    // Coefficients per sd of each neighbourhood predictor (a linear map, so no Jacobian)
    matrix[N_lead, J] nbhd_hurdle;
    matrix[N_lead, J] nbhd_amount;
    for (l in 1:N_lead) {
        cell_hurdle[l] = tau_hurdle[l] * z_hurdle[l];
        cell_amount[l] = tau_amount[l] * (rho_cell[l] * z_hurdle[l]
                                          + sqrt(1 - square(rho_cell[l])) * z_amount[l]);
        nbhd_hurdle[l] = theta_hurdle[l] * R_inv[l]';
        nbhd_amount[l] = theta_amount[l] * R_inv[l]';
    }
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
        target += beta_lpdf((rho_cell[l] + 1) / 2 | prior_rho_a, prior_rho_b);
    }
    weight_hurdle ~ beta(prior_weight_a, prior_weight_b);
    weight_amount ~ beta(prior_weight_a, prior_weight_b);
    spread ~ lognormal(prior_spread_mu, prior_spread_sigma);
    power ~ normal(prior_power_mu, prior_power_sigma);
    to_vector(z_hurdle) ~ std_normal();
    to_vector(z_amount) ~ std_normal();
    tau_hurdle ~ normal(0, prior_tau_sigma_hurdle);
    tau_amount ~ normal(0, prior_tau_sigma_amount);
    if (use_likelihood) {
        for (l in 1:N_lead) {
            target += reduce_sum_static(hurdle_log_lik,
                                        segment(lead_rows, lead_start[l], lead_count[l]),
                                        grainsize, l, did_rain, cell_idx, hrrr, radar, Q, X,
                                        alpha_hurdle[l], cell_hurdle[l]', coef_hurdle[l],
                                        weight_hurdle[l], theta_hurdle[l]', beta_hurdle[l]');
            target += reduce_sum_static(amount_log_lik,
                                        segment(wet_rows, wet_start[l], wet_count[l]),
                                        grainsize, l, Y, cell_idx, hrrr, radar, Q, X,
                                        alpha_amount[l], cell_amount[l]', coef_amount[l],
                                        weight_amount[l], theta_amount[l]', beta_amount[l]',
                                        spread[l], power[l]);
        }
    }
}
