"""HydroSnow AI — Temporal Change & Elevation-band Analysis runner.

Executes:
  - Cross-date common footprint analysis
  - Pairwise snow-cover change classification (persistent snow, loss, gain, snow-free)
  - Strict assertion that change class sums equal common footprint count
  - Copernicus DEM 30m reprojection to 20m grid
  - SCA/FSCA by 500m elevation band per date
  - Visualisations and GeoTIFF exports
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import reproject, Resampling

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from temporal.change import common_footprint, classify_change, sca_table, CHANGE_LABELS
from terrain.elev_bands import sca_by_elevation
from viz.maps import plot_change_map
from viz.charts import plot_sca_by_date, plot_elevation_sca
from export.rasters import save_raster
from export.tables import save_json, save_csv


def main():
    print("=" * 70)
    print("TEMPORAL CHANGE & TERRAIN ELEVATION-BAND ANALYSIS")
    print("=" * 70)

    dates = ["2024-01-19", "2024-03-09", "2024-03-19"]
    rast_dir = PROJECT_ROOT / "outputs" / "rasters"
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    tbl_dir = PROJECT_ROOT / "outputs" / "tables"

    # 1. Load snow maps and valid masks
    snow_maps = {}
    valid_masks = {}
    transforms = {}
    crss = {}

    for d in dates:
        sm_path = rast_dir / f"snow_map_{d}.tif"
        vm_path = rast_dir / f"valid_mask_{d}.tif"
        with rasterio.open(sm_path) as src:
            snow_maps[d] = src.read(1).astype(np.uint8)
            transforms[d] = src.transform
            crss[d] = src.crs
        with rasterio.open(vm_path) as src:
            valid_masks[d] = src.read(1).astype(bool)

    ref_transform = transforms[dates[0]]
    ref_crs = crss[dates[0]]
    pixel_area_m2 = abs(ref_transform.a) * abs(ref_transform.e)
    print(f"Loaded {len(dates)} dates. Grid pixel area: {pixel_area_m2:.1f} m²")

    # 2. Common footprint and SCA table
    common = common_footprint(list(valid_masks.values()))
    common_pixels = int(common.sum())
    common_area_km2 = common_pixels * pixel_area_m2 / 1e6
    print(f"Common valid footprint: {common_pixels:,} pixels ({common_area_km2:.1f} km²)")

    sca_stats = sca_table(snow_maps, valid_masks, pixel_area_m2)
    save_json(sca_stats, tbl_dir / "sca_temporal.json")
    plot_sca_by_date(sca_stats, fig_dir / "sca_by_date.png")

    print("\n--- SCA & FSCA Summary ---")
    for d, st in sca_stats["per_date"].items():
        print(f"  {d}:")
        print(f"    Scene:  FSCA = {st['FSCA_scene']:.3f} ({st['FSCA_scene']:.1%}), SCA = {st['SCA_km2_scene']:.1f} km²")
        print(f"    Common: FSCA = {st['FSCA_common']:.3f} ({st['FSCA_common']:.1%}), SCA = {st['SCA_km2_common']:.1f} km²")

    # 3. Pairwise snow-cover change
    pairs = [
        ("2024-01-19", "2024-03-09"),
        ("2024-03-09", "2024-03-19"),
        ("2024-01-19", "2024-03-19"),
    ]

    change_results = {}
    for d1, d2 in pairs:
        print(f"\nAnalyzing change: {d1} -> {d2}")
        pair_common = common_footprint([valid_masks[d1], valid_masks[d2]])
        change = classify_change(snow_maps[d1], snow_maps[d2], pair_common)

        # Assert sum equals common footprint
        valid_change_count = int((change != 255).sum())
        assert valid_change_count == int(pair_common.sum()), "Class counts do not sum to footprint!"

        pair_summary = {}
        for cls, name in CHANGE_LABELS.items():
            if cls == 255:
                continue
            cnt = int((change == cls).sum())
            frac = cnt / int(pair_common.sum()) if pair_common.sum() > 0 else 0
            km2 = cnt * pixel_area_m2 / 1e6
            pair_summary[name] = {"pixels": cnt, "fraction": frac, "area_km2": km2}
            print(f"  {name:22s}: {cnt:10,d} px ({frac:6.1%}) - {km2:6.1f} km²")

        change_results[f"{d1}_to_{d2}"] = pair_summary

        # Plot & export
        plot_change_map(
            change,
            title=f"Observed Snow-Cover Change: {d1} to {d2}",
            out_path=fig_dir / f"change_{d1}_to_{d2}.png",
        )
        save_raster(
            change.astype(np.float32),
            ref_transform,
            ref_crs,
            rast_dir / f"change_{d1}_to_{d2}.tif",
            nodata=255,
        )

    save_json(change_results, tbl_dir / "change_summary.json")

    # 4. Copernicus DEM Alignment & Elevation-band analysis
    print("\n" + "=" * 70)
    print("DEM ELEVATION-BAND ANALYSIS")
    print("=" * 70)

    dem_cache_path = PROJECT_ROOT / "data" / "cache" / "copernicus_dem_aligned.tif"
    ref_shape = snow_maps[dates[0]].shape

    if dem_cache_path.exists():
        print(f"Loading cached aligned DEM: {dem_cache_path}")
        with rasterio.open(dem_cache_path) as src:
            dem_aligned = src.read(1)
    else:
        print("Fetching and reprojecting Copernicus DEM 30m...")
        dem_url = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N32_00_E077_00_DEM/Copernicus_DSM_COG_10_N32_00_E077_00_DEM.tif"
        dem_aligned = np.empty(ref_shape, dtype=np.float32)
        with rasterio.open(dem_url) as src:
            reproject(
                source=rasterio.band(src, 1),
                destination=dem_aligned,
                src_transform=src.transform,
                src_crs=src.crs,
                dst_transform=ref_transform,
                dst_crs=ref_crs,
                resampling=Resampling.bilinear,
            )
        save_raster(dem_aligned, ref_transform, ref_crs, dem_cache_path)
        save_raster(dem_aligned, ref_transform, ref_crs, rast_dir / "dem_20m.tif")
        print(f"Saved aligned DEM to {dem_cache_path}")

    valid_elev = dem_aligned[~np.isnan(dem_aligned) & (dem_aligned > 0)]
    print(f"DEM stats: min={valid_elev.min():.1f}m, max={valid_elev.max():.1f}m, mean={valid_elev.mean():.1f}m")

    # Run elevation band analysis (500m bands)
    elev_df = sca_by_elevation(snow_maps, valid_masks, dem_aligned, pixel_area_m2, band_width_m=500)
    save_csv(elev_df, tbl_dir / "elevation_band_sca.csv")
    plot_elevation_sca(elev_df, fig_dir / "elevation_band_fsca.png")
    print(f"Elevation-band analysis saved to {tbl_dir / 'elevation_band_sca.csv'}")

    print("\nElevation bands (500m):")
    pvt = elev_df.pivot(index="elev_min", columns="date", values="FSCA")
    print(pvt.map(lambda x: f"{x:.1%}" if pd.notnull(x) else "N/A").to_string())

    print("\nTemporal & Terrain Analysis Complete!")


if __name__ == "__main__":
    main()
