"""Download the HRRR and MRMS data for one watershed into its cache.

python -m ingestion.download -w winooski_river_basin
"""

import argparse

import pandas as pd

import model_config

from . import constants, hrrr, mrms, watershed_geometries


def download_watershed(
    watershed: str, start: str | pd.Timestamp, end: str | pd.Timestamp
) -> None:
    """Cache HRRR and MRMS for valid times in [start, end] (UTC), skipping what's already cached.

    watershed: a key of constants.WATERSHEDS.
    """
    cache_dir = constants.cache_dir(watershed)
    buffer_cells = constants.WATERSHEDS[watershed].cache_buffer_cells
    hrrr.download_forecasts(
        constants.HRRR_FORECAST_ID,
        watershed_geometries.load_watershed(watershed),
        start,
        end,
        constants.HRRR_VARS,
        cache_dir,
        buffer_cells,
    )
    # MRMS covers the whole cached HRRR grid plus a margin, so loads can use any buffer.
    bbox = hrrr.latlon_bbox(
        hrrr.load_grid(cache_dir, buffer_cells),
        constants.MRMS_MARGIN_DEG,
    )
    mrms.download(
        constants.MRMS_ID,
        bbox,
        start,
        end,
        constants.MRMS_VARS + constants.MRMS_PREDICTOR_VARS,
        cache_dir,
    )


def main():
    parser = argparse.ArgumentParser(
        description="Download HRRR and MRMS data for a watershed plus its buffer cells. "
        "Files that already exist are skipped, so a stopped download can be rerun."
    )
    parser.add_argument(
        "-w", "--watershed", required=True, choices=sorted(constants.WATERSHEDS)
    )
    parser.add_argument(
        "--start",
        type=pd.Timestamp,
        help="First valid time (UTC). Without --start and --end, downloads every "
        "train, validation and test window in model_config",
    )
    parser.add_argument("--end", type=pd.Timestamp, help="Last valid time (UTC)")
    args = parser.parse_args()
    if (args.start is None) != (args.end is None):
        parser.error("--start and --end must be given together")

    if args.start is not None:
        windows = [(args.start, args.end)]
    else:
        windows = (
            model_config.TRAIN_WINDOWS
            + model_config.VALIDATION_WINDOWS
            + model_config.TEST_WINDOWS
        )
    for start, end in windows:
        print(f"{args.watershed}: {start} to {end}")
        download_watershed(args.watershed, start, end)


if __name__ == "__main__":
    main()
