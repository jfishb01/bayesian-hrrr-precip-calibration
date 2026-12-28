"""Save a model version's fits for the app, replacing the ones there now.

python -m app.export_parameters v3.2

The app then runs that version. Needs the version's fits on this computer.
"""

import argparse

import numpy as np

from app import models


def main():
    parser = argparse.ArgumentParser(description="Save a model version's fits for the app.")
    parser.add_argument("version", choices=models.versions())
    version = parser.parse_args().version
    arrays = models.module(version, "export").collect()
    np.savez_compressed(models.PARAMETERS_FILE, version=version, **arrays)
    size = models.PARAMETERS_FILE.stat().st_size / 1e6
    print(f"Saved {version} to {models.PARAMETERS_FILE} ({size:.1f} MB). The app now runs {version}.")


if __name__ == "__main__":
    main()
