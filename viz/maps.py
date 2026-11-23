"""HydroSnow AI — Map visualisations."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches


def plot_rgb(
    r: np.ndarray, g: np.ndarray, b: np.ndarray,
    title: str = "True Colour (B04-B03-B02)",
    out_path: Path | None = None,
    pmin: float = 2, pmax: float = 98,
) -> None:
    """Plot a true-colour RGB composite."""
    def stretch(arr):
        v = arr[~np.isnan(arr)]
        if v.size == 0:
            return np.zeros(arr.shape)
        lo, hi = np.percentile(v, pmin), np.percentile(v, pmax)
        return np.clip((arr - lo) / (hi - lo + 1e-10), 0, 1)

    rgb = np.dstack([stretch(r), stretch(g), stretch(b)])
    rgb = np.nan_to_num(rgb, 0)

    fig, ax = plt.subplots(1, 1, figsize=(10, 10))
    ax.imshow(rgb)
    ax.set_title(title)
    ax.set_xlabel("Column (pixels)")
    ax.set_ylabel("Row (pixels)")
    plt.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {out_path}")
    plt.close(fig)


def plot_ndsi(
    ndsi_arr: np.ndarray,
    title: str = "NDSI",
    out_path: Path | None = None,
) -> None:
    """Plot NDSI heatmap."""
    fig, ax = plt.subplots(1, 1, figsize=(10, 10))
    im = ax.imshow(ndsi_arr, cmap="RdYlBu", vmin=-1, vmax=1)
    ax.set_title(title)
    plt.colorbar(im, ax=ax, label="NDSI", shrink=0.7)
    plt.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {out_path}")
    plt.close(fig)


def plot_snow_map(
    snow: np.ndarray,
    title: str = "Snow Classification",
    out_path: Path | None = None,
) -> None:
    """Plot snow classification map (0=non-snow, 1=snow, 255=invalid)."""
    display = np.full(snow.shape + (3,), 0.5, dtype=float)  # grey = invalid
    display[snow == 0] = [0.6, 0.4, 0.2]   # brown = non-snow
    display[snow == 1] = [0.8, 0.9, 1.0]   # light blue = snow

    fig, ax = plt.subplots(1, 1, figsize=(10, 10))
    ax.imshow(display)
    ax.set_title(title)
    patches = [
        mpatches.Patch(color=[0.8, 0.9, 1.0], label="Snow"),
        mpatches.Patch(color=[0.6, 0.4, 0.2], label="Non-snow"),
        mpatches.Patch(color=[0.5, 0.5, 0.5], label="Invalid"),
    ]
    ax.legend(handles=patches, loc="lower right")
    plt.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {out_path}")
    plt.close(fig)


def plot_change_map(
    change: np.ndarray,
    title: str = "Observed Snow-Cover Change",
    out_path: Path | None = None,
) -> None:
    """Plot change map (0=persistent free, 1=loss, 2=gain, 3=persistent snow)."""
    display = np.full(change.shape + (3,), 0.5, dtype=float)
    display[change == 0] = [0.8, 0.7, 0.5]   # tan = persistent snow-free
    display[change == 1] = [1.0, 0.3, 0.2]   # red = snow loss
    display[change == 2] = [0.2, 0.5, 1.0]   # blue = snow gain
    display[change == 3] = [0.9, 0.95, 1.0]  # white-blue = persistent snow

    fig, ax = plt.subplots(1, 1, figsize=(10, 10))
    ax.imshow(display)
    ax.set_title(title)
    patches = [
        mpatches.Patch(color=[0.9, 0.95, 1.0], label="Persistent snow"),
        mpatches.Patch(color=[1.0, 0.3, 0.2], label="Snow loss"),
        mpatches.Patch(color=[0.2, 0.5, 1.0], label="Snow gain"),
        mpatches.Patch(color=[0.8, 0.7, 0.5], label="Persistent snow-free"),
        mpatches.Patch(color=[0.5, 0.5, 0.5], label="Invalid"),
    ]
    ax.legend(handles=patches, loc="lower right")
    plt.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {out_path}")
    plt.close(fig)
