import os
import sys
from pathlib import Path

import cmdstanpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import model_config

# Apple clang searches /usr/local/include before CmdStan's bundled Boost, so a Homebrew Boost
# there silently wins. -idirafter moves /usr/local/include to the end of the search.
MAKE_LOCAL = "CXXFLAGS += -idirafter /usr/local/include\n"

print(
    f"Installing CmdStan {model_config.CMDSTAN_VERSION}...This may take a few minutes and may not print any output until it is complete."
)
cmdstanpy.install_cmdstan(version=model_config.CMDSTAN_VERSION)

make_local = (
    Path.home() / ".cmdstan" / f"cmdstan-{model_config.CMDSTAN_VERSION}" / "make" / "local"
)
existing = make_local.read_text() if make_local.exists() else ""
if MAKE_LOCAL not in existing:
    make_local.write_text(existing + MAKE_LOCAL)
    print("Rebuilding CmdStan against its bundled Boost...")
    cmdstanpy.set_cmdstan_path(str(make_local.parent.parent))
    cmdstanpy.rebuild_cmdstan(cores=os.cpu_count() or 1)
