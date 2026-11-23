"""HydroSnow AI — Chart visualisations."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


def plot_sensitivity(
    df: pd.DataFrame,
    out_path: Path | None = None,
) -> None:
    """Plot NDSI threshold sensitivity — FSCA vs threshold."""
    fig, ax = plt.subplots(figsize=(8, 5))
    for constrained, grp in df.groupby("constraints"):
        label = "With constraints" if constrained else "NDSI only"
        style = "-o" if constrained else "--s"
        ax.plot(grp["threshold"], grp["FSCA"], style, label=label)
    ax.set_xlabel("NDSI Threshold")
    ax.set_ylabel("FSCA (Fractional Snow-Covered Area)")
    ax.set_title("NDSI Threshold Sensitivity")
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {out_path}")
    plt.close(fig)


def plot_sca_by_date(
    sca_data: dict[str, Any],
    out_path: Path | None = None,
) -> None:
    """Plot SCA/FSCA per date with cloud fraction."""
    dates = list(sca_data["per_date"].keys())
    fsca_scene = [sca_data["per_date"][d]["FSCA_scene"] for d in dates]
    fsca_common = [sca_data["per_date"][d]["FSCA_common"] for d in dates]

    fig, ax = plt.subplots(figsize=(8, 5))
    x = range(len(dates))
    ax.bar([i - 0.15 for i in x], fsca_scene, 0.3, label="FSCA (full scene)", alpha=0.7)
    ax.bar([i + 0.15 for i in x], fsca_common, 0.3, label="FSCA (common footprint)", alpha=0.7)
    ax.set_xticks(list(x))
    ax.set_xticklabels(dates, rotation=15)
    ax.set_ylabel("FSCA")
    ax.set_title("Snow-Covered Area by Date")
    ax.legend()
    ax.grid(True, alpha=0.3, axis="y")
    plt.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {out_path}")
    plt.close(fig)


def plot_elevation_sca(
    df: pd.DataFrame,
    out_path: Path | None = None,
) -> None:
    """Plot FSCA by elevation band per date."""
    if df.empty:
        return
    fig, ax = plt.subplots(figsize=(10, 6))
    for date_label, grp in df.groupby("date"):
        mid = (grp["elev_min"] + grp["elev_max"]) / 2
        ax.plot(mid, grp["FSCA"], "-o", label=date_label, markersize=4)
    ax.set_xlabel("Elevation (m a.s.l.)")
    ax.set_ylabel("FSCA")
    ax.set_title("Snow-Covered Area by Elevation Band")
    ax.legend()
    ax.grid(True, alpha=0.3)
    plt.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {out_path}")
    plt.close(fig)


def plot_confusion_matrix(
    cm: list[list[int]],
    labels: list[str] = None,
    title: str = "Confusion Matrix",
    out_path: Path | None = None,
) -> None:
    """Plot a confusion matrix heatmap."""
    if labels is None:
        labels = ["Non-snow", "Snow"]
    cm_arr = np.array(cm)
    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(cm_arr, cmap="Blues")
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels)
    ax.set_yticklabels(labels)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_title(title)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, str(cm_arr[i, j]), ha="center", va="center",
                    color="white" if cm_arr[i, j] > cm_arr.max() / 2 else "black")
    plt.colorbar(im, ax=ax, shrink=0.7)
    plt.tight_layout()
    if out_path:
        fig.savefig(out_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {out_path}")
    plt.close(fig)
