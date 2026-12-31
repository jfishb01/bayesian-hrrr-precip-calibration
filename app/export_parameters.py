"""Save the fits of the app's model version (MODEL_VERSION in app/model.py), replacing the ones
there now.

python -m app.export_parameters

Needs the version's fits on this computer.
"""

from app import model

if __name__ == "__main__":
    model.save()
    size = model.PARAMETERS_FILE.stat().st_size / 1e6
    print(f"Saved {model.MODEL_VERSION} to {model.PARAMETERS_FILE} ({size:.1f} MB)")
