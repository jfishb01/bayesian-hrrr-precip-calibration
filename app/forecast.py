"""Forecast hourly rain over a watershed at a chosen percentile, from one HRRR run.

python -m app.forecast -w "Mad River" -t 2024-07-10T18 -l 1-12 -p 90

Simulates storms with the basin model, ranks them by watershed-average total over the lead range
and saves the one at the requested percentile. --gif also animates it next to
raw HRRR and the observed rain for the same hours.
"""

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

import model_config
from app import models
from app import watersheds as ws
from ingestion import constants, hrrr, mrms

OUTPUT_DIR = Path("outputs")
WINDOWS = (
    model_config.TRAIN_WINDOWS + model_config.VALIDATION_WINDOWS + model_config.TEST_WINDOWS
)


def parse_time(text: str) -> pd.Timestamp:
    """An HRRR run's start in UTC. Times with an offset are converted, others are taken as UTC."""
    try:
        time = pd.Timestamp(text)
    except ValueError:
        time = pd.NaT
    if pd.isna(time):
        raise argparse.ArgumentTypeError(f"{text!r} isn't a time like 2024-07-10T18")
    if time.tzinfo is not None:
        time = time.tz_convert("UTC").tz_localize(None)
    if time != time.floor("h"):
        raise argparse.ArgumentTypeError("HRRR runs start on the hour")
    return time


def parse_leads(text: str) -> range:
    """Lead hours from "1-12" or "6"."""
    match = re.fullmatch(r"\s*(\d+)(?:\s*-\s*(\d+))?\s*", text)
    first, last = (int(match[1]), int(match[2] or match[1])) if match else (0, 0)
    if not 1 <= first <= last <= constants.HRRR_MAX_LEAD_HOURS:
        raise argparse.ArgumentTypeError(
            f"{text!r} isn't a range within 1-{constants.HRRR_MAX_LEAD_HOURS}, like 1-12"
        )
    return range(first, last + 1)


def parse_percentile(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = np.nan
    if not 0 < value < 100:
        raise argparse.ArgumentTypeError("The percentile must be between 0 and 100")
    return value


def check_window(init_time: pd.Timestamp, leads: range) -> None:
    """Every forecast hour must fall in one of the downloaded summers."""
    first, last = (init_time + pd.Timedelta(hours=h) for h in (leads[0], leads[-1]))
    if not any(start <= first and last <= end for start, end in WINDOWS):
        years = [start.year for start, _ in WINDOWS]
        raise ValueError(
            f"The forecast hours ({first:%Y-%m-%d %H:%M} to {last:%Y-%m-%d %H:%M} UTC) must fall "
            f"in June to August of {min(years)} to {max(years)}"
        )


def observed_allowed(init_time: pd.Timestamp) -> bool:
    """Observed rain isn't shown for the held-out test summers, which stay unseen until the model
    is final."""
    return not any(start.year == init_time.year for start, _ in model_config.TEST_WINDOWS)


def load_observed(grid: xr.Dataset, init_time: pd.Timestamp, n_leads: int) -> xr.DataArray:
    """MRMS rain (mm) on the HRRR grid for the hours ending 1 to n_leads hours after init_time.
    Hours without observations are missing."""
    times = pd.date_range(init_time + pd.Timedelta(hours=1), periods=n_leads, freq="h")
    raw = mrms.load(
        constants.cache_dir(ws.BASIN), times[0], times[-1], constants.MRMS_VARS, grid
    )
    rain = mrms.rate_to_hourly_mm(mrms.regrid_to_grid(raw, grid)[constants.MRMS_VARS[0]])
    return rain.reindex(time=times)


def pick_storm(hourly: np.ndarray, percentile: float) -> int:
    """The storm at the percentile of total rain. hourly is watershed averages (storms, leads)."""
    order = np.argsort(hourly.sum(1), kind="stable")
    return order[round(percentile / 100 * (len(order) - 1))]


def forecast(
    run: xr.Dataset, watershed_id: str, watersheds, leads: range, percentile: float,
    gif_path: Path | None = None,
) -> xr.Dataset:
    """The storm at `percentile` for one HRRR run, on (lead_hour, y, x) over the basin and a
    margin around it. Only the watershed's cells decide which storm it is. gif_path animates the
    same storm over all lead hours, side by side with raw HRRR and observed rain."""
    version = models.saved_version()
    sim = models.module(version, "simulate")  # slow import, so bad arguments fail fast
    params = models.load_parameters()
    crs = run.spatial_ref.attrs["crs_wkt"]
    x, y = sim.map_cells(params)
    shares = ws.cell_shares(watersheds.loc[[watershed_id]], crs, x, y)
    cells = np.flatnonzero(shares > 1e-9)
    weights = shares[cells] / shares[cells].sum()
    init_time = pd.Timestamp(run.init_time.values)
    averages = sim.simulate(run, leads, cells, params) @ weights
    i = pick_storm(averages, percentile)
    hourly = averages[i]
    # The chosen storm again, over the whole map
    map_leads = leads if gif_path is None else range(1, sim.N_LEADS + 1)
    whole = sim.simulate(run, map_leads, np.arange(len(x)), params, [i])[0]
    storm = whole[leads[0] - map_leads[0] :][: len(leads)]
    if gif_path is not None:
        from app.animate import save_gif

        def on_map(rain):
            """(hours, y, x) on the HRRR grid to (hours, map cells)."""
            points = {"y": xr.DataArray(y, dims="cell"), "x": xr.DataArray(x, dims="cell")}
            return rain.sel(points, method="nearest", tolerance=1).values

        amount = run[constants.HRRR_VARS[0]].sel(lead_time=[pd.Timedelta(hours=h) for h in map_leads])
        panels = {
            f"Model {version}, percentile {percentile:g} storm": whole,
            "Raw HRRR": on_map(amount.transpose("lead_time", "y", "x")),
        }
        if observed_allowed(init_time):
            panels["Observed (MRMS)"] = on_map(load_observed(run, init_time, len(map_leads)))
        hours = f"lead hours {leads[0]}-{leads[-1]}" if len(leads) > 1 else f"lead hour {leads[0]}"
        save_gif(
            gif_path, panels, x, y, crs, watersheds, watershed_id, init_time,
            f"HRRR run started {init_time:%b %d %Y %H:%M} UTC. Percentile ranked by total rain in "
            f"the red outline over {hours}",
        )

    step = constants.HRRR_CELL_SIZE_M
    row, col = (np.rint((v - v.min()) / step).astype(int) for v in (y, x))
    ys = y.min() + step * np.arange(row.max() + 1)
    xs = x.min() + step * np.arange(col.max() + 1)
    rain = np.full((len(leads), len(ys), len(xs)), np.nan, np.float32)
    rain[:, row, col] = storm
    share, basin_share = np.zeros((2, len(ys), len(xs)))
    share[row, col] = shares
    basin_share[row, col] = ws.cell_shares(watersheds.loc[[ws.BASIN_ID]], crs, x, y)
    grid = run[["latitude", "longitude"]].sel(y=ys, x=xs, method="nearest")
    return xr.Dataset(
        {
            "precipitation": (
                ("lead_hour", "y", "x"), rain,
                {"units": "mm", "long_name": "rain in the hour ending at valid_time"},
            ),
            "watershed_average": (
                "lead_hour", hourly,
                {"units": "mm", "long_name": "watershed-average rain in the hour"},
            ),
            "share_inside": (("y", "x"), share, {"long_name": "share of cell in the watershed"}),
            "share_in_basin": (
                ("y", "x"), basin_share,
                {
                    "long_name": "share of cell in the Winooski River basin",
                    "comment": "the model wasn't fitted or tested on cells where this is 0",
                },
            ),
        },
        coords={
            "lead_hour": np.array(leads, np.int32),
            "valid_time": ("lead_hour", [init_time + pd.Timedelta(hours=h) for h in leads]),
            "y": ("y", ys, {"units": "m"}),
            "x": ("x", xs, {"units": "m"}),
            "latitude": (("y", "x"), grid.latitude.transpose("y", "x").values),
            "longitude": (("y", "x"), grid.longitude.transpose("y", "x").values),
        },
        attrs={
            "model_version": version,
            "watershed": watersheds.name[watershed_id],
            "watershed_id": watershed_id,
            "analysis_time_utc": f"{init_time:%Y-%m-%dT%H:%M}",
            "percentile": percentile,
            "total_mm": float(hourly.sum()),
            "storms_simulated": sim.N_STORMS,
            "crs_wkt": crs,
        },
    )


def main():
    parser = argparse.ArgumentParser(
        description="Save the forecast storm at a percentile of watershed-average rain."
    )
    parser.add_argument("-w", "--watershed", help="Name or ID (see --list)")
    parser.add_argument(
        "-t", "--analysis-time", type=parse_time,
        help="Start of the HRRR run, in UTC unless it has an offset, e.g. 2024-07-10T18",
    )
    parser.add_argument("-l", "--leads", type=parse_leads, help="Lead hours, e.g. 1-12 or 6")
    parser.add_argument("-p", "--percentile", type=parse_percentile, help="e.g. 90")
    parser.add_argument("-o", "--output", type=Path, help="NetCDF file (default: in outputs/)")
    parser.add_argument(
        "--gif", action="store_true",
        help="Also save a GIF of the storm, raw HRRR and observed rain over all 18 lead hours",
    )
    parser.add_argument("--list", action="store_true", help="List the watersheds and exit")
    args = parser.parse_args()
    watersheds = ws.load_all()
    if args.list:
        print(ws.listing(watersheds))
        return
    required = ("watershed", "analysis_time", "leads", "percentile")
    missing = [f"--{r.replace('_', '-')}" for r in required if getattr(args, r) is None]
    if missing:
        parser.error(f"missing {', '.join(missing)}")
    leads = args.leads

    try:
        watershed_id = ws.find(args.watershed, watersheds)
        check_window(args.analysis_time, leads)
        if args.gif:
            try:
                check_window(args.analysis_time, range(1, constants.HRRR_MAX_LEAD_HOURS + 1))
            except ValueError as e:
                raise ValueError(f"--gif shows all {constants.HRRR_MAX_LEAD_HOURS} lead hours. {e}")
        path = args.output or OUTPUT_DIR / (
            f"{watershed_id}_{args.analysis_time:%Y%m%dT%H}_f{leads[0]:02d}-{leads[-1]:02d}"
            f"_p{args.percentile:g}_{models.saved_version()}.nc"
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        gif_path = path.with_suffix(".gif") if args.gif else None
        run = hrrr.load_run(
            constants.cache_dir(ws.BASIN), args.analysis_time, constants.HRRR_VARS,
            model_config.BUFFER_CELLS,
        )
        result = forecast(run, watershed_id, watersheds, leads, args.percentile, gif_path)
    except (ValueError, FileNotFoundError) as e:
        raise SystemExit(f"error: {e}")

    result.to_netcdf(path)
    print(f"{result.watershed} ({watershed_id}), HRRR run {args.analysis_time:%Y-%m-%d %H:%M} UTC")
    hours = f"lead hours {leads[0]}-{leads[-1]}" if len(leads) > 1 else f"lead hour {leads[0]}"
    print(f"Model {result.model_version}")
    print(f"Percentile {args.percentile:g} over {hours}: {result.total_mm:.1f} mm watershed average")
    print(f"Saved to {path}")
    if gif_path is not None:
        print(f"Saved GIF to {gif_path}")
        if not observed_allowed(args.analysis_time):
            print(f"Observed rain isn't shown, {args.analysis_time.year} is a held-out test summer")


if __name__ == "__main__":
    main()
