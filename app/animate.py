"""GIFs of hourly rain over the Winooski River basin and its surroundings."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap
from PIL import Image

from app import watersheds as ws
from ingestion import constants

# Fixed scale (mm), so GIFs can be compared with each other. Below the first level counts as dry.
LEVELS = [0.1, 0.5, 1, 2.5, 5, 10, 20, 40]
COLORS = ["#d3e6fc", "#a9cdf5", "#7fb2ee", "#5597e4", "#2f7bd3", "#1c5fae", "#134583", "#092850"]
DRY = "#f7f7f5"
MISSING = "#b5b5b0"
FRAME_MS = 700
LAST_FRAME_MS = 2000


def save_gif(
    path: Path, panels: dict[str, np.ndarray], x: np.ndarray, y: np.ndarray, crs: str, watersheds,
    watershed_id: str, init_time: pd.Timestamp, subtitle: str,
) -> None:
    """One frame per lead hour from 1, with the panels side by side. panels maps each title to
    rain in mm, (leads, cells) for the map's cells centred on x, y. Missing values are gray."""
    shapes = watersheds.to_crs(crs)
    others = shapes.drop(watershed_id)
    widths = [2 if i == ws.BASIN_ID else 1 for i in others.index]
    step = constants.HRRR_CELL_SIZE_M
    col, row = (np.rint((v - v.min()) / step).astype(int) for v in (x, y))
    x_edges = x.min() + step * (np.arange(col.max() + 2) - 0.5)
    y_edges = y.min() + step * (np.arange(row.max() + 2) - 0.5)
    cmap = ListedColormap(COLORS[:-1], under=DRY, over=COLORS[-1], bad=MISSING)
    norm = BoundaryNorm(LEVELS, len(LEVELS) - 1)

    # Sizes in inches
    n, map_w, gap, left, right, bottom, top = len(panels), 4.8, 0.15, 0.2, 1.0, 0.2, 1.35
    map_h = map_w * np.ptp(y_edges) / np.ptp(x_edges)
    width, height = left + n * map_w + (n - 1) * gap + right, bottom + map_h + top
    fig = plt.figure(figsize=(width, height), dpi=100)
    meshes, grids, axes = [], [], []
    for k, (title, rain) in enumerate(panels.items()):
        grid = np.full((len(rain), row.max() + 1, col.max() + 1), np.nan)
        grid[:, row, col] = rain
        ax = fig.add_axes([(left + k * (map_w + gap)) / width, bottom / height,
                           map_w / width, map_h / height])
        meshes.append(ax.pcolormesh(x_edges, y_edges, np.ma.masked_invalid(grid[0]), cmap=cmap, norm=norm))
        others.boundary.plot(ax=ax, color="black", linewidth=widths)
        shapes.loc[[watershed_id]].boundary.plot(ax=ax, color="#e00000", linewidth=2.5, zorder=5)
        ax.set_aspect("equal")
        ax.set(xlim=x_edges[[0, -1]], ylim=y_edges[[0, -1]])
        ax.set_axis_off()
        axes.append(ax)
        grids.append(grid)
    bar_ax = fig.add_axes([(width - right + 0.15) / width, (bottom + 0.1 * map_h) / height,
                           0.15 / width, 0.8 * map_h / height])
    bar = fig.colorbar(meshes[0], cax=bar_ax, extend="both", ticks=LEVELS)
    bar.ax.set_yticklabels([f"{v:g}" for v in LEVELS])
    bar.set_label("Rain in the hour (mm)")
    fig.text(left / width, 1 - 0.3 / height, watersheds.name[watershed_id], fontsize=13, weight="bold")
    fig.text(left / width, 1 - 0.55 / height, subtitle, fontsize=10)
    clock = fig.text(left / width, 1 - 0.85 / height, "", fontsize=12)

    frames = []
    for i in range(len(grids[0])):
        for ax, mesh, grid, title in zip(axes, meshes, grids, panels):
            mesh.set_array(np.ma.masked_invalid(grid[i]))
            note = " (no data)" if np.isnan(grid[i]).all() else ""
            ax.set_title(title + note, fontsize=11, loc="left")
        valid = (init_time + pd.Timedelta(hours=i + 1)).tz_localize("UTC").tz_convert("America/New_York")
        clock.set_text(f"Lead hour {i + 1}, ending {valid:%b %d %Y %-I%p}".replace("AM", "am").replace("PM", "pm") + " ET")
        fig.canvas.draw()
        frames.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3].copy()))
    plt.close(fig)
    # One palette for every frame, so colors don't flicker
    stacked = Image.fromarray(np.concatenate([np.asarray(f) for f in frames]))
    palette = stacked.quantize(256)
    frames = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    frames[0].save(
        path, save_all=True, append_images=frames[1:], loop=0,
        duration=[FRAME_MS] * (len(frames) - 1) + [LAST_FRAME_MS],
    )
