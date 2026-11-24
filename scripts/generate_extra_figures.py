"""HydroSnow AI — Specialized Figures Generator.

Generates:
  1. outputs/figures/study_area_map.png (Study area context with DEM, blocks, UTM grid)
  2. outputs/figures/data_quality_uncertainty.png (Cloud fractions, SCL classes, sensitivity envelope)
  3. outputs/figures/reference_vs_predictions.png (Sample patch showing True Color, False Color, NDSI, RF)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

PROJECT_ROOT = Path(__file__).resolve().parent.parent

def generate_study_area_map():
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    rast_dir = PROJECT_ROOT / "outputs" / "rasters"
    blocks_path = PROJECT_ROOT / "outputs" / "annotation" / "blocks.gpkg"

    blocks_gdf = gpd.read_file(blocks_path)
    with rasterio.open(rast_dir / "dem_20m.tif") as src:
        dem = src.read(1)
        extent = [src.bounds.left / 1000, src.bounds.right / 1000, src.bounds.bottom / 1000, src.bounds.top / 1000]

    fig, ax = plt.subplots(figsize=(10, 11))
    im = ax.imshow(dem, extent=extent, cmap="terrain", origin="upper")
    cbar = plt.colorbar(im, ax=ax, shrink=0.7, label="Elevation (m a.s.l.)")

    # Overlay blocks with split styling
    color_map = {"train": "green", "val": "gold", "test": "red"}
    for split, color in color_map.items():
        subset = blocks_gdf[blocks_gdf["split"] == split]
        # Convert bounds to km for alignment
        for geom in subset.geometry:
            minx, miny, maxx, maxy = geom.bounds
            rect = plt.Rectangle(
                (minx / 1000, miny / 1000), (maxx - minx) / 1000, (maxy - miny) / 1000,
                fill=False, edgecolor=color, linewidth=1.5, alpha=0.8
            )
            ax.add_patch(rect)

    patches = [
        mpatches.Patch(edgecolor="green", facecolor="none", linewidth=1.5, label="Train Blocks (47)"),
        mpatches.Patch(edgecolor="gold", facecolor="none", linewidth=1.5, label="Validation Blocks (10)"),
        mpatches.Patch(edgecolor="red", facecolor="none", linewidth=1.5, label="Test Blocks (15)"),
    ]
    ax.legend(handles=patches, loc="upper right", framealpha=0.9)
    ax.set_title("HydroSnow AI — Study Area & Spatial Cross-Validation Blocks\nUpper Beas Basin (Himachal Pradesh) — EPSG:32643 (UTM 43N)", fontsize=12)
    ax.set_xlabel("UTM Easting (km)")
    ax.set_ylabel("UTM Northing (km)")
    ax.grid(True, linestyle="--", alpha=0.4)

    plt.tight_layout()
    out_path = fig_dir / "study_area_map.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {out_path}")


def generate_data_quality_uncertainty():
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    tbl_dir = PROJECT_ROOT / "outputs" / "tables"

    # Load sensitivity curves
    dates = ["2024-01-19", "2024-03-09", "2024-03-19"]
    dfs = {d: pd.read_csv(tbl_dir / f"sensitivity_{d}.csv") for d in dates}
    sca_data = json.load(open(tbl_dir / "sca_temporal.json"))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Left: Sensitivity envelopes across dates
    for d in dates:
        df = dfs[d]
        c_true = df[df["constraints"] == True]
        c_false = df[df["constraints"] == False]
        ax1.plot(c_true["threshold"], c_true["FSCA"], "-o", label=f"{d} (constrained)")
        ax1.fill_between(c_true["threshold"], c_true["FSCA"], c_false["FSCA"], alpha=0.15)

    ax1.axvline(0.40, color="gray", linestyle="--", label="Default thr=0.40")
    ax1.set_xlabel("NDSI Threshold")
    ax1.set_ylabel("Fractional Snow-Covered Area (FSCA)")
    ax1.set_title("NDSI Threshold Sensitivity & Constraint Envelopes")
    ax1.legend(fontsize=9)
    ax1.grid(True, alpha=0.3)

    # Right: Data quality & SCL footprint summary
    dates_labels = [f"{d}\n(cloud: {sca_data['per_date'][d].get('cloud_cover', '<1%')})" for d in dates]
    fsca_scene = [sca_data["per_date"][d]["FSCA_scene"] * 100 for d in dates]
    fsca_common = [sca_data["per_date"][d]["FSCA_common"] * 100 for d in dates]

    x = np.arange(len(dates))
    ax2.bar(x - 0.18, fsca_scene, 0.35, label="FSCA Full Scene (%)", color="cornflowerblue")
    ax2.bar(x + 0.18, fsca_common, 0.35, label="FSCA Common Footprint (%)", color="navy")
    ax2.set_xticks(x)
    ax2.set_xticklabels(["2024-01-19\n(Mid-Winter)", "2024-03-09\n(Post-Storm)", "2024-03-19\n(Transition)"])
    ax2.set_ylabel("Snow Cover (%)")
    ax2.set_title("Snow-Cover Comparison: Scene vs Common Valid Footprint")
    ax2.legend()
    ax2.grid(True, axis="y", alpha=0.3)

    plt.suptitle("HydroSnow AI — Data Quality and Uncertainty Analysis", fontsize=14, y=1.02)
    plt.tight_layout()
    out_path = fig_dir / "data_quality_uncertainty.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {out_path}")


def generate_reference_vs_predictions():
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    rast_dir = PROJECT_ROOT / "outputs" / "rasters"
    cache_dir = PROJECT_ROOT / "data" / "cache" / "S2B_T43SFR_20240119T053143_L2A"

    # Crop a detailed 400x400 patch around snow line (e.g., row 800:1200, col 300:700)
    r0, r1, c0, c1 = 800, 1200, 300, 700

    with rasterio.open(cache_dir / "B04.tif") as s_r, rasterio.open(cache_dir / "B03.tif") as s_g, rasterio.open(cache_dir / "B02.tif") as s_b:
        r = s_r.read(1)[r0*2:r1*2, c0*2:c1*2].astype(float)
        g = s_g.read(1)[r0*2:r1*2, c0*2:c1*2].astype(float)
        b = s_b.read(1)[r0*2:r1*2, c0*2:c1*2].astype(float)

    def stretch(arr):
        v = arr[arr > 0]
        lo, hi = np.percentile(v, 2), np.percentile(v, 98)
        return np.clip((arr - lo) / (hi - lo + 1e-6), 0, 1)

    rgb = np.dstack([stretch(r), stretch(g), stretch(b)])

    with rasterio.open(rast_dir / "ndsi_2024-01-19.tif") as src:
        ndsi_crop = src.read(1)[r0:r1, c0:c1]

    with rasterio.open(rast_dir / "snow_map_2024-01-19.tif") as src:
        snow_crop = src.read(1)[r0:r1, c0:c1]

    with rasterio.open(rast_dir / "rf_snow_map_2024-01-19.tif") as src:
        rf_crop = src.read(1)[r0:r1, c0:c1]

    fig, axes = plt.subplots(1, 4, figsize=(16, 4))
    axes[0].imshow(rgb)
    axes[0].set_title("True Colour RGB (B04-B03-B02)")
    axes[0].axis("off")

    im1 = axes[1].imshow(ndsi_crop, cmap="RdYlBu", vmin=-0.6, vmax=0.9)
    axes[1].set_title("NDSI Heatmap")
    axes[1].axis("off")
    plt.colorbar(im1, ax=axes[1], shrink=0.7)

    axes[2].imshow(snow_crop == 1, cmap="Blues")
    axes[2].set_title("NDSI Baseline Snow Map")
    axes[2].axis("off")

    axes[3].imshow(rf_crop == 1, cmap="Blues")
    axes[3].set_title("Random Forest [EXPLORATORY]")
    axes[3].axis("off")

    plt.suptitle("Spatial Detail Comparison — Snow Line Transition Zone (2024-01-19)", fontsize=13)
    plt.tight_layout()
    out_path = fig_dir / "reference_vs_predictions.png"
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    generate_study_area_map()
    generate_data_quality_uncertainty()
    generate_reference_vs_predictions()
