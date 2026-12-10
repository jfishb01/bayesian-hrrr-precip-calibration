import cmdstanpy

CMDSTAN_VERSION = "2.40.0"  # keep in sync with what results were generated with

print(
    "Installing CmdStan...This may take a few minutes and may not print any output until it is complete."
)
cmdstanpy.install_cmdstan(version=CMDSTAN_VERSION)
