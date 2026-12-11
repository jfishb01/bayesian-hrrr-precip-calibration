// Censored shifted gamma for hourly precipitation at one cell, with separate parameters at each
// lead time (no pooling). As v1.0, but the sd of the latent gamma is c * m^p with p fitted at each
// lead instead of fixed at 0.5. A latent Z ~ Gamma with mean m (log link) and sd c * m^p. The
// amount is Z - shift, censored below at `censor`: amounts under it are reported as 0 mm. The
// shift is capped at shift_max to rule out a high-shift mode. The likelihood is summed in
// parallel with reduce_sum_static, whose fixed chunking gives the same draws for any number of
// threads.
functions {
    // shape and rate for mean m and sd c * m^p
    vector gamma_shape(vector m, vector c, vector p) {
        return exp((2 - 2 * p) .* log(m)) ./ square(c);
    }
    real partial_log_lik(array[] int rows, int start, int end, vector Y, matrix X,
                         array[] int lead_idx, vector alpha, matrix beta, vector spread,
                         vector power, vector shift, real censor) {
        array[size(rows)] int li = lead_idx[rows];
        vector[size(rows)] m = exp(alpha[li] + rows_dot_product(X[rows], beta[li]));
        vector[size(rows)] shape = gamma_shape(m, spread[li], power[li]);
        vector[size(rows)] rate = shape ./ m;
        real lp = 0;
        for (i in 1:size(rows)) {
            int n = rows[i];
            if (Y[n] >= censor) lp += gamma_lpdf(Y[n] + shift[li[i]] | shape[i], rate[i]);
            else lp += gamma_lcdf(censor + shift[li[i]] | shape[i], rate[i]);
        }
        return lp;
    }
}
data {
    int<lower=1> N; // number of rows
    int<lower=1> K; // number of predictors
    matrix[N, K] X;
    vector<lower=0>[N] Y;
    int<lower=1> N_lead;
    array[N] int<lower=1, upper=N_lead> lead_idx;

    real<lower=0> censor;  // mm; amounts below this are treated as no rain

    real prior_alpha_mu;  // log of the latent mean
    real<lower=0> prior_alpha_sigma;
    vector[K] prior_beta_mu;
    vector<lower=0>[K] prior_beta_sigma;
    real prior_spread_mu;  // lognormal prior on c
    real<lower=0> prior_spread_sigma;
    real prior_power_mu;  // normal prior on p
    real<lower=0> prior_power_sigma;
    real prior_shift_mu;  // lognormal prior on the shift (mm)
    real<lower=0> prior_shift_sigma;
    real<lower=0> shift_max;  // mm

    int<lower=0, upper=1> use_likelihood;
    int<lower=1> grainsize;  // rows per chunk; fixed so results don't depend on thread count
}
transformed data {
    array[N] int all_rows = linspaced_int_array(N, 1, N);
}
parameters {
    vector[N_lead] alpha;
    matrix[N_lead, K] beta;
    vector<lower=0>[N_lead] spread;  // c: sd of the latent gamma is c * m^p
    vector[N_lead] power;  // p
    vector<lower=0, upper=shift_max>[N_lead] shift;
}
model {
    alpha ~ normal(prior_alpha_mu, prior_alpha_sigma);
    for (l in 1:N_lead) beta[l]' ~ normal(prior_beta_mu, prior_beta_sigma);
    spread ~ lognormal(prior_spread_mu, prior_spread_sigma);
    power ~ normal(prior_power_mu, prior_power_sigma);
    shift ~ lognormal(prior_shift_mu, prior_shift_sigma);
    if (use_likelihood)
        target += reduce_sum_static(partial_log_lik, all_rows, grainsize, Y, X, lead_idx,
                                    alpha, beta, spread, power, shift, censor);
}
generated quantities {
    array[N] real Y_rep;
    {
        vector[N] m = exp(alpha[lead_idx] + rows_dot_product(X, beta[lead_idx]));
        vector[N] shape = gamma_shape(m, spread[lead_idx], power[lead_idx]);
        vector[N] rate = shape ./ m;
        for (n in 1:N) {
            real y = gamma_rng(shape[n], rate[n]) - shift[lead_idx[n]];
            Y_rep[n] = y < censor ? 0 : y;
        }
    }
}
