// Hurdle model for hourly precipitation over a block of cells at one lead time, with one set of
// parameters shared by every cell. v2.0 with an extended generalized Pareto amount in place of
// the gamma.
// Both parts use the v1.3 blended amount, log1p(w * radar + (1 - w) * hrrr), each with its own
// weight, plus the other predictors X.
// Part 1 (hurdle): whether the hour had rainfall (Y >= rain_threshold), logistic regression.
// Part 2 (amount): for hours with rainfall, Y is extended generalized Pareto (Naveau et al. 2016,
// G(u) = u^kappa) with CDF [1 - (1 + xi y / sigma)^(-1/xi)]^kappa. The scale sigma has a log link,
// linear in the predictors, xi sets how heavy the upper tail is and kappa the shape of small
// amounts. Dry hours are predicted as exactly 0 mm.
// Each part's likelihood is summed in parallel with reduce_sum_static, whose fixed chunking gives
// the same draws for any number of threads. Predictive draws are made in Python
// (ModelV21.simulate) so every row of every draw isn't written to CSV.
functions {
    vector linear(array[] int rows, array[] int li, vector hrrr, vector radar, matrix X,
                  vector alpha, vector coef, vector weight, matrix beta) {
        vector[size(rows)] w = weight[li];
        return alpha[li] + coef[li] .* log1p(w .* radar[rows] + (1 - w) .* hrrr[rows])
               + rows_dot_product(X[rows], beta[li]);
    }
    real hurdle_log_lik(array[] int rows, int start, int end, array[] int did_rain,
                   array[] int lead_idx, vector hrrr, vector radar, matrix X, vector alpha,
                   vector coef, vector weight, matrix beta) {
        return bernoulli_logit_lpmf(did_rain[rows] | linear(rows, lead_idx[rows], hrrr, radar, X,
                                                             alpha, coef, weight, beta));
    }
    real amount_log_lik(array[] int rows, int start, int end, vector Y, array[] int lead_idx,
                   vector hrrr, vector radar, matrix X, vector alpha, vector coef,
                   vector weight, matrix beta, vector kappa, vector xi) {
        array[size(rows)] int li = lead_idx[rows];
        vector[size(rows)] log_sigma = linear(rows, li, hrrr, radar, X, alpha, coef, weight, beta);
        // z = log(1 + xi y / sigma); the GPD CDF is H = 1 - exp(-z / xi)
        vector[size(rows)] z = log1p(xi[li] .* Y[rows] ./ exp(log_sigma));
        vector[size(rows)] log_H = log1m_exp(-z ./ xi[li]);
        return sum(log(kappa[li]) + (kappa[li] - 1) .* log_H - log_sigma - (1 ./ xi[li] + 1) .* z);
    }
}
data {
    int<lower=1> N; // number of rows
    int<lower=1> K; // number of other predictors
    matrix[N, K] X;
    vector<lower=0>[N] hrrr;  // HRRR forecast amount (mm)
    vector<lower=0>[N] radar;  // radar-only amount in the hour ending at init (mm)
    vector<lower=0>[N] Y;
    int<lower=1> N_lead;
    array[N] int<lower=1, upper=N_lead> lead_idx;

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
    real prior_kappa_mu;  // lognormal prior on kappa
    real<lower=0> prior_kappa_sigma;
    real prior_xi_mu;  // normal prior on xi, within its bounds
    real<lower=0> prior_xi_sigma;
    real<lower=0> prior_weight_a;  // beta prior on both radar weights
    real<lower=0> prior_weight_b;

    int<lower=0, upper=1> use_likelihood;
    int<lower=1> grainsize;  // rows per chunk; fixed so results don't depend on thread count
}
transformed data {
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
}
parameters {
    vector[N_lead] alpha_hurdle;
    vector[N_lead] coef_hurdle;
    vector<lower=0, upper=1>[N_lead] weight_hurdle;  // share of the blend from radar
    matrix[N_lead, K] beta_hurdle;
    vector[N_lead] alpha_amount;
    vector[N_lead] coef_amount;
    vector<lower=0, upper=1>[N_lead] weight_amount;
    matrix[N_lead, K] beta_amount;
    vector<lower=0>[N_lead] kappa;  // shape of small amounts (1 is a plain GPD)
    // Tail shape. Above 0.5 the amount has no finite variance; near 0 it is exponential
    vector<lower=0.01, upper=0.5>[N_lead] xi;
}
model {
    alpha_hurdle ~ normal(prior_alpha_mu_hurdle, prior_alpha_sigma_hurdle);
    coef_hurdle ~ normal(prior_coef_mu_hurdle, prior_coef_sigma_hurdle);
    alpha_amount ~ normal(prior_alpha_mu_amount, prior_alpha_sigma_amount);
    coef_amount ~ normal(prior_coef_mu_amount, prior_coef_sigma_amount);
    for (l in 1:N_lead) {
        beta_hurdle[l]' ~ normal(prior_beta_mu_hurdle, prior_beta_sigma_hurdle);
        beta_amount[l]' ~ normal(prior_beta_mu_amount, prior_beta_sigma_amount);
    }
    weight_hurdle ~ beta(prior_weight_a, prior_weight_b);
    weight_amount ~ beta(prior_weight_a, prior_weight_b);
    kappa ~ lognormal(prior_kappa_mu, prior_kappa_sigma);
    xi ~ normal(prior_xi_mu, prior_xi_sigma);
    if (use_likelihood) {
        target += reduce_sum_static(hurdle_log_lik, all_rows, grainsize, did_rain, lead_idx, hrrr,
                                    radar, X, alpha_hurdle, coef_hurdle, weight_hurdle,
                                    beta_hurdle);
        target += reduce_sum_static(amount_log_lik, wet_rows, grainsize, Y, lead_idx, hrrr, radar, X,
                                    alpha_amount, coef_amount, weight_amount, beta_amount, kappa,
                                    xi);
    }
}
