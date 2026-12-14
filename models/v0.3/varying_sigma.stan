// Hurdle model for hourly precipitation at one cell and lead time with sigma allowed to vary with HRRR forecasted precipitation.
// Part 1 (hurdle): whether the hour had rainfall (Y >= rain_threshold), logistic regression on X.
// Part 2 (amount): for hours with rainfall, the excess over the threshold, Y - rain_threshold, is lognormal
// with a log-scale mean linear in X. Dry hours are predicted as exactly 0 mm.
// Note that the HRRR precipitation forecast must be the first predictor in the X matrix
data {
    int<lower=1> N; // number of rows
    int<lower=1> K; // number of predictors
    matrix[N, K] X;
    vector<lower=0>[N] Y;

    real<lower=0> rain_threshold;  // mm; hours at or above this are determined to have rainfall

    // Hurdle (logit scale)
    real prior_alpha_mu_hurdle;
    real<lower=0> prior_alpha_sigma_hurdle;
    vector[K] prior_beta_mu_hurdle;
    vector<lower=0>[K] prior_beta_sigma_hurdle;

    // Precip quantity above hurdle (log-mm scale)
    real prior_alpha_mu_amount;
    real<lower=0> prior_alpha_sigma_amount;
    vector[K] prior_beta_mu_amount;
    vector<lower=0>[K] prior_beta_sigma_amount;

    // Changing spread with precipitation forecast amount
    // alpha params define spread when HRRR forecasts no precip
    real prior_alpha_mu_spread;
    real<lower=0> prior_alpha_sigma_spread;
    // beta params define change in log sigma per log1p(HRRR precip forecast)
    real prior_beta_mu_spread;
    real<lower=0> prior_beta_sigma_spread;

    int<lower=0, upper=1> use_likelihood;
}
transformed data {
    array[N] int<lower=0, upper=1> did_rain;
    for (n in 1:N) {
        did_rain[n] = Y[n] >= rain_threshold;
    }
    int<lower=0, upper=N> N_amount = sum(did_rain);
    array[N_amount] int<lower=1, upper=N> did_rain_rows;
    {
        int i = 1;
        for (n in 1:N) {
            if (did_rain[n]) {
                did_rain_rows[i] = n;
                i += 1;
            }
        }
    }
    // Excess over the threshold. An hour exactly at the threshold has excess 0, which the
    // lognormal can't take, so floor it at a negligible amount.
    vector[N_amount] precip_quantity = fmax(Y[did_rain_rows] - rain_threshold, 1e-3);
}
parameters {
    real alpha_hurdle;
    vector[K] beta_hurdle;
    real alpha_amount;
    vector[K] beta_amount;
    real alpha_spread;
    real beta_spread;
}
model {
    // Per-row values are locals, not transformed parameters, so they aren't written out with every draw.
    vector[N] eta = alpha_hurdle + X * beta_hurdle;  // logit P(did_rain)
    vector[N] mu = alpha_amount + X * beta_amount;   // log-scale mean of the did_rain-hour excess
    vector[N] sigma = exp(alpha_spread + beta_spread * X[:, 1]);  // Let sigma vary with the forecasted precipitation amount
    alpha_hurdle ~ normal(prior_alpha_mu_hurdle, prior_alpha_sigma_hurdle);
    beta_hurdle ~ normal(prior_beta_mu_hurdle, prior_beta_sigma_hurdle);
    alpha_amount ~ normal(prior_alpha_mu_amount, prior_alpha_sigma_amount);
    beta_amount ~ normal(prior_beta_mu_amount, prior_beta_sigma_amount);
    alpha_spread ~ normal(prior_alpha_mu_spread, prior_alpha_sigma_spread);
    beta_spread ~ normal(prior_beta_mu_spread, prior_beta_sigma_spread);
    if (use_likelihood) {
        did_rain ~ bernoulli_logit(eta);
        precip_quantity ~ lognormal(mu[did_rain_rows], sigma[did_rain_rows]);
    }
}
generated quantities {
    array[N] real Y_rep;
    {
        vector[N] eta = alpha_hurdle + X * beta_hurdle;  // logit P(did_rain)
        vector[N] mu = alpha_amount + X * beta_amount;   // log-scale mean of the did_rain-hour excess
        vector[N] sigma = exp(alpha_spread + beta_spread * X[:, 1]);  // Let sigma vary with the forecasted precipitation amount
        for (n in 1:N) {
            Y_rep[n] = bernoulli_logit_rng(eta[n]) ? rain_threshold + lognormal_rng(mu[n], sigma[n]) : 0;
        }
    }
}
