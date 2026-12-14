// Censored shifted gamma (Scheuerer & Hamill 2015) for hourly precipitation at one cell and lead time.
// A latent Z ~ Gamma with mean m and sd c * sqrt(m) (log link on m). The amount is Z - shift,
// censored below at `censor`: amounts under it are reported as 0 mm. One distribution gives both
// the chance of rain and the amount, so there is no separate hurdle.
data {
    int<lower=1> N; // number of rows
    int<lower=1> K; // number of predictors
    matrix[N, K] X;
    vector<lower=0>[N] Y;

    real<lower=0> censor;  // mm; amounts below this are treated as no rain

    real prior_alpha_mu;  // log of the latent mean
    real<lower=0> prior_alpha_sigma;
    vector[K] prior_beta_mu;
    vector<lower=0>[K] prior_beta_sigma;
    real prior_spread_mu;  // lognormal prior on c
    real<lower=0> prior_spread_sigma;
    real prior_shift_mu;  // lognormal prior on the shift (mm)
    real<lower=0> prior_shift_sigma;

    int<lower=0, upper=1> use_likelihood;
}
transformed data {
    int N_wet = 0;
    for (n in 1:N) N_wet += Y[n] >= censor;
    array[N_wet] int wet_rows;
    array[N - N_wet] int dry_rows;
    {
        int i = 1;
        int j = 1;
        for (n in 1:N) {
            if (Y[n] >= censor) { wet_rows[i] = n; i += 1; }
            else { dry_rows[j] = n; j += 1; }
        }
    }
}
parameters {
    real alpha;
    vector[K] beta;
    real<lower=0> spread;  // c: sd of the latent gamma is c * sqrt(m)
    real<lower=0> shift;
}
model {
    // Per-row values are locals, not transformed parameters, so they aren't written out with every draw.
    vector[N] m = exp(alpha + X * beta);
    vector[N] shape = m / square(spread);
    vector[N] rate = shape ./ m;
    alpha ~ normal(prior_alpha_mu, prior_alpha_sigma);
    beta ~ normal(prior_beta_mu, prior_beta_sigma);
    spread ~ lognormal(prior_spread_mu, prior_spread_sigma);
    shift ~ lognormal(prior_shift_mu, prior_shift_sigma);
    if (use_likelihood) {
        target += gamma_lpdf(Y[wet_rows] + shift | shape[wet_rows], rate[wet_rows]);
        for (j in 1:(N - N_wet)) {
            int n = dry_rows[j];
            target += gamma_lcdf(censor + shift | shape[n], rate[n]);
        }
    }
}
generated quantities {
    array[N] real Y_rep;
    {
        vector[N] m = exp(alpha + X * beta);
        vector[N] shape = m / square(spread);
        vector[N] rate = shape ./ m;
        for (n in 1:N) {
            real y = gamma_rng(shape[n], rate[n]) - shift;
            Y_rep[n] = y < censor ? 0 : y;
        }
    }
}
