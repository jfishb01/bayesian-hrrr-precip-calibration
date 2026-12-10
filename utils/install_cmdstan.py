import sys
from pathlib import Path

import cmdstanpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import model_config

print(
    f"Installing CmdStan {model_config.CMDSTAN_VERSION}...This may take a few minutes and may not print any output until it is complete."
)
cmdstanpy.install_cmdstan(version=model_config.CMDSTAN_VERSION)
