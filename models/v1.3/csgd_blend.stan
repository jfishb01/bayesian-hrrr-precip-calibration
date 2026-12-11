// Censored shifted gamma (Scheuerer & Hamill 2015) for hourly precipitation at one cell, with
// separate parameters at each lead time (no pooling). As v1.2, but HRRR and radar enter as one
// blended amount, log1p(w * radar + (1 - w) * hrrr), with the weight w fitted at each lead, so
// their effects no longer multiply. A latent Z ~ Gamma with mean m (log link) and sd c * sqrt(m).
// The amount is Z - shift, censored below at `censor`: amounts under it are reported as 0 mm. The
// shift is capped at shift_max. The likelihood is summed in parallel with reduce_sum_static, whose
// fixed chunking gives the same draws for any number of threads.
functions {
    vector latent_mean(array[] int rows, vector hrrr, vector radar, matrix X,
                       array[] int li, vector alpha, vector amount_coef, vector weight,
                       matrix beta) {
        vector[size(rows)] w = weight[li];
        vector[size(rows)] blend = log1p(w .* radar[rows] + (1 - w) .* hrrr[rows]);
        return exp(alpha[li] + amount_coef[li] .* blend + rows_dot_product(X[rows], beta[li]));
    }
    real partial_log_lik(array[] int rows, int start, int end, vector Y, vector hrrr,
                         vector radar, matrix X, array[] int lead_idx, vector alpha,
                         vector amount_coef, vector weight, matrix beta, vector spread,
                         vector shift, real censor) {
        array[size(rows)] int li = lead_idx[rows];
        vector[size(rows)] m = latent_mean(rows, hrrr, radar, X, li, alpha, amount_coef,
                                           weight, beta);
        vector[size(rows)] shape = m ./ square(spread[li]);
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
    int<lower=1> K; // number of other predictors
    matrix[N, K] X;
    vector<lower=0>[N] hrrr;  // HRRR forecast amount (mm)
    vector<lower=0>[N] radar;  // radar-only amount in the hour ending at init (mm)
    vector<lower=0>[N] Y;
    int<lower=1> N_lead;
    array[N] int<lower=1, upper=N_lead> lead_idx;

    real<lower=0> censor;  // mm; amounts below this are treated as no rain

    real prior_alpha_mu;  // log of the latent mean
    real<lower=0> prior_alpha_sigma;
    real prior_amount_mu;  // coefficient on the blended amount
    real<lower=0> prior_amount_sigma;
    real<lower=0> prior_weight_a;  // beta prior on the radar weight
    real<lower=0> prior_weight_b;
    vector[K] prior_beta_mu;
    vector<lower=0>[K] prior_beta_sigma;
    real prior_spread_mu;  // lognormal prior on c
    real<lower=0> prior_spread_sigma;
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
    vector[N_lead] amount_coef;
    vector<lower=0, upper=1>[N_lead] weight;  // w: share of the blend from radar
    matrix[N_lead, K] beta;
    vector<lower=0>[N_lead] spread;  // c: sd of the latent gamma is c * sqrt(m)
    vector<lower=0, upper=shift_max>[N_lead] shift;
}
model {
    alpha ~ normal(prior_alpha_mu, prior_alpha_sigma);
    amount_coef ~ normal(prior_amount_mu, prior_amount_sigma);
    weight ~ beta(prior_weight_a, prior_weight_b);
    for (l in 1:N_lead) beta[l]' ~ normal(prior_beta_mu, prior_beta_sigma);
    spread ~ lognormal(prior_spread_mu, prior_spread_sigma);
    shift ~ lognormal(prior_shift_mu, prior_shift_sigma);
    if (use_likelihood)
        target += reduce_sum_static(partial_log_lik, all_rows, grainsize, Y, hrrr, radar, X,
                                    lead_idx, alpha, amount_coef, weight, beta, spread, shift,
                                    censor);
}
generated quantities {
    array[N] real Y_rep;
    {
        vector[N] m = latent_mean(all_rows, hrrr, radar, X, lead_idx, alpha, amount_coef,
                                  weight, beta);
        vector[N] shape = m ./ square(spread[lead_idx]);
        vector[N] rate = shape ./ m;
        for (n in 1:N) {
            real y = gamma_rng(shape[n], rate[n]) - shift[lead_idx[n]];
            Y_rep[n] = y < censor ? 0 : y;
        }
    }
}
