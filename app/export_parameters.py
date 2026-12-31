"""Save the fits of the app's model version (models.MODEL_VERSION), replacing the ones there now.

python -m app.export_parameters

Needs the version's fits on this computer.
"""

import numpy as np

from app import models


def main():
    version = models.MODEL_VERSION
    arrays = models.module(version, "export").collect()
    np.savez_compressed(models.PARAMETERS_FILE, version=version, **arrays)
    size = models.PARAMETERS_FILE.stat().st_size / 1e6
    print(f"Saved {version} to {models.PARAMETERS_FILE} ({size:.1f} MB)")


if __name__ == "__main__":
    main()
