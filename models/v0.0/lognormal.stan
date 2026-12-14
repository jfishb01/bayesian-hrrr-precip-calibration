data {
    int<lower=1> N; // number of rows
    int<lower=1> K; // number of predictors
    matrix[N, K] X;
    vector<lower=0>[N] Y;

    real prior_alpha_mu;
    real<lower=0> prior_alpha_sigma;
    vector[K] prior_beta_mu;
    vector<lower=0>[K] prior_beta_sigma;
    real<lower=0> prior_sigma;

    int<lower=0, upper=1> use_likelihood;
}
parameters {
    real alpha;
    vector[K] beta;
    real<lower=0> sigma;
}
model {
    // Per-row values are locals, not transformed parameters, so they aren't written out with every draw.
    vector[N] mu = alpha + X * beta;
    alpha ~ normal(prior_alpha_mu, prior_alpha_sigma);
    beta ~ normal(prior_beta_mu, prior_beta_sigma);
    sigma ~ exponential(prior_sigma);
    if (use_likelihood) {
        Y ~ lognormal(mu, sigma);
    }
}
generated quantities {
    array[N] real Y_rep;
    {
        vector[N] mu = alpha + X * beta;
        Y_rep = lognormal_rng(mu, sigma);
    }
}
