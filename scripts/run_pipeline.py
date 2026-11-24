#!/usr/bin/env python
"""HydroSnow AI — Main pipeline script.

Runs the full processing pipeline:
  Phase 1: STAC search and scene selection
  Phase 2: Fetch and cache
  Phase 3: Preprocessing and reflectance
  Phase 4: NDSI baseline, sensitivity, SCA/FSCA
  Phase 5: Annotation helper export (then pause for labelling)
  Phase 6: RF training and evaluation (after labels)
  Phase 7: Temporal change and elevation bands
  Phase 8: Figures and report

Usage:
    python scripts/run_pipeline.py [--phase N] [--config path/to/study.yaml]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd
import yaml

os.environ["AWS_NO_SIGN_REQUEST"] = "YES"


def load_config(config_path: Path | None = None) -> dict:
    if config_path is None:
        config_path = PROJECT_ROOT / "config" / "study.yaml"
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


# ======================================================================
# PHASE 1: STAC Search and Scene Selection
# ======================================================================

def phase1_stac_search(cfg: dict) -> pd.DataFrame:
    """Query STAC and produce scene candidate table."""
    from acquisition.scene_select import build_candidate_table, rank_candidates

    print("\n" + "=" * 70)
    print("PHASE 1: STAC Search and Scene Selection")
    print("=" * 70)

    stac_url = cfg["stac"]["primary_url"]
    date_range = f"{cfg['stac']['date_range_start']}/{cfg['stac']['date_range_end']}"
    max_cloud = cfg["stac"]["max_cloud_cover"]

    # Build candidate table
    candidates = build_candidate_table(
        stac_url, cfg["aois"], date_range, max_cloud
    )

    if candidates.empty:
        print("ERROR: No candidates found!")
        return candidates

    # Save full candidates
    out_dir = PROJECT_ROOT / "outputs" / "tables"
    out_dir.mkdir(parents=True, exist_ok=True)
    candidates.to_csv(out_dir / "scene_candidates_full.csv", index=False)
    print(f"Saved {len(candidates)} candidates to scene_candidates_full.csv")

    # Rank
    ranked = rank_candidates(
        candidates,
        max_aoi_cloud=cfg["scene_selection"]["max_aoi_cloud_fraction"],
        min_dates=cfg["scene_selection"]["min_dates_same_tile"],
    )
    ranked.to_csv(out_dir / "scene_candidates.csv", index=False)
    print(f"\nRanked {len(ranked)} tile-orbit groups:")
    print(ranked[["aoi_name", "mgrs_tile", "relative_orbit",
                   "low_cloud_scenes", "n_low_cloud_dates",
                   "min_cloud", "viable"]].to_string(index=False))

    # Select viable options
    viable = ranked[ranked["viable"]]
    if viable.empty:
        print("\nWARNING: No viable tile-orbit groups found!")
        print("Consider relaxing cloud cover threshold.")
    else:
        print(f"\n{len(viable)} viable groups found.")
        # Pick the best group
        best = viable.iloc[0]
        print(f"\nBest candidate: {best['aoi_name']} / "
              f"tile {best['mgrs_tile']} / orbit {best['relative_orbit']}")
        print(f"  Low-cloud dates: {best['n_low_cloud_dates']}")
        print(f"  Minimum cloud cover: {best['min_cloud']:.1f}%")
        print(f"  Available dates: {best['dates_available']}")

    return candidates


# ======================================================================
# PHASE 2: Fetch and Cache
# ======================================================================

def phase2_fetch(cfg: dict, candidates: pd.DataFrame, aoi_key: str,
                 tile: str, dates: list) -> dict:
    """Fetch and cache selected scenes."""
    from acquisition.stac_search import get_stac_client, find_s2_l2a_collection, search_items
    from acquisition.fetch import fetch_and_cache_scene, discover_asset_key
    from acquisition.stac_search import get_item_metadata

    print("\n" + "=" * 70)
    print("PHASE 2: Fetch and Cache")
    print("=" * 70)

    stac_url = cfg["stac"]["primary_url"]
    bbox = cfg["aois"][aoi_key]["bbox"]
    client = get_stac_client(stac_url)
    collection = find_s2_l2a_collection(client)

    bands = ["B02", "B03", "B04", "B08", "B11", "B12", "SCL"]
    cache_dir = PROJECT_ROOT / "data" / "cache"

    scene_data = {}
    for date_str in dates:
        print(f"\nFetching date: {date_str}")
        # Search for the specific date
        items = search_items(
            client, collection, bbox,
            datetime_range=f"{date_str}T00:00:00Z/{date_str}T23:59:59Z",
            max_items=10,
        )

        # Filter to the target tile
        matching = [
            it for it in items
            if tile in (it.properties.get("s2:mgrs_tile", "") or
                        it.properties.get("grid:code", "")) or (tile in it.id)
        ]

        if not matching:
            print(f"  WARNING: No items found for tile {tile} on {date_str}")
            # Try without tile filter
            if items:
                matching = items[:1]
                print(f"  Using first available: {matching[0].id}")
            else:
                continue

        item = matching[0]
        meta = get_item_metadata(item)
        print(f"  Item: {item.id}")
        print(f"  Processing baseline: {meta['processing_baseline']}")
        print(f"  Reflectance offset: {meta['reflectance_offset']}")
        print(f"  Cloud cover: {meta['cloud_cover']:.1f}%")

        # Discover actual asset keys
        for band in bands:
            key = discover_asset_key(item, band)
            print(f"    {band} → asset key: {key}")

        # Fetch
        provenance = fetch_and_cache_scene(
            item, bbox, bands, cache_dir,
            offset=meta["reflectance_offset"],
        )
        scene_data[date_str] = {
            "item": item,
            "meta": meta,
            "provenance": provenance,
        }
        print(f"  Cached to: {cache_dir / item.id}")

    return scene_data


# ======================================================================
# PHASE 3: Preprocessing
# ======================================================================

def phase3_preprocess(cfg: dict, scene_data: dict) -> dict:
    """Load cached bands, convert to reflectance, align, mask."""
    import rasterio
    from preprocessing.reflectance import to_reflectance, assert_reflectance_sanity
    from preprocessing.masks import valid_mask
    from preprocessing.align import to_20m_grid, verify_alignment

    print("\n" + "=" * 70)
    print("PHASE 3: Preprocessing")
    print("=" * 70)

    processed = {}

    for date_str, sdata in scene_data.items():
        print(f"\nProcessing: {date_str}")
        scene_dir = PROJECT_ROOT / "data" / "cache" / sdata["meta"]["id"]
        offset = sdata["meta"]["reflectance_offset"]

        # Load bands
        bands_10m = {}  # B02, B03, B04, B08
        bands_20m = {}  # B11, B12
        transforms = {}
        crss = {}

        for band in ["B02", "B03", "B04", "B08", "B11", "B12", "SCL"]:
            tif_path = scene_dir / f"{band}.tif"
            with rasterio.open(tif_path) as src:
                data = src.read(1)
                transform = src.transform
                crs = src.crs
                pixel_x = abs(transform.a)

            if band == "SCL":
                scl_data = data
                scl_transform = transform
                scl_crs = crs
            elif pixel_x < 15:  # 10m band
                # Convert to reflectance
                refl = to_reflectance(data, offset=offset, nodata=0)
                stats = assert_reflectance_sanity(refl, band)
                print(f"  {band} (10m): mean={stats['mean']:.3f}, "
                      f"range=[{stats['min']:.3f}, {stats['max']:.3f}], "
                      f"in_range={stats['in_range_fraction']:.1%}")
                bands_10m[band] = refl
                transforms[band] = transform
                crss[band] = crs
            else:  # 20m band
                refl = to_reflectance(data, offset=offset, nodata=0)
                stats = assert_reflectance_sanity(refl, band)
                print(f"  {band} (20m): mean={stats['mean']:.3f}, "
                      f"range=[{stats['min']:.3f}, {stats['max']:.3f}], "
                      f"in_range={stats['in_range_fraction']:.1%}")
                bands_20m[band] = refl
                transforms[band] = transform
                crss[band] = crs

        # Align to 20m grid
        ref_transform = transforms.get("B11", scl_transform)
        ref_crs = crss.get("B11", scl_crs)

        aligned, final_transform, final_crs = to_20m_grid(
            bands_10m, bands_20m, 
            transforms["B02"], ref_transform,
            crss["B02"], ref_crs,
        )

        # Verify alignment
        alignment = verify_alignment(aligned, final_transform, final_crs)
        print(f"  Alignment: shape={alignment['shape']}, "
              f"pixel={alignment['pixel_size_x']}x{alignment['pixel_size_y']}m, "
              f"area={alignment['pixel_area_m2']}m²")

        # Align SCL (already 20m — just match shapes)
        target_shape = alignment["shape"]
        scl_aligned = scl_data[:target_shape[0], :target_shape[1]]

        # Create valid masks
        from indices.spectral import ndsi as compute_ndsi
        ndsi_arr = compute_ndsi(aligned["B03"], aligned["B11"])

        valid_strict, report_strict = valid_mask(scl_aligned, "strict")
        valid_snow, report_snow = valid_mask(
            scl_aligned, "snow_aware",
            ndsi=ndsi_arr, swir=aligned["B11"],
            ndsi_threshold=cfg["scl_mask"]["snow_aware_ndsi_threshold"],
            swir_max=cfg["scl_mask"]["snow_aware_swir_max"],
        )

        print(f"  Strict mask: {report_strict['masked_fraction']:.1%} masked, "
              f"{report_strict['flagged_fraction']:.1%} flagged")
        print(f"  Snow-aware mask: {report_snow['masked_fraction']:.1%} masked, "
              f"recovered {report_snow['recovered_snow_pixels']} snow pixels")

        processed[date_str] = {
            "bands": aligned,
            "scl": scl_aligned,
            "transform": final_transform,
            "crs": final_crs,
            "valid_strict": valid_strict,
            "valid_snow_aware": valid_snow,
            "mask_report_strict": report_strict,
            "mask_report_snow": report_snow,
            "ndsi": ndsi_arr,
            "pixel_area_m2": alignment["pixel_area_m2"],
            "meta": sdata["meta"],
        }

    return processed


# ======================================================================
# PHASE 4: NDSI Baseline
# ======================================================================

def phase4_ndsi_baseline(cfg: dict, processed: dict) -> dict:
    """NDSI snow classification, sensitivity, SCA/FSCA, maps."""
    from indices.spectral import ndsi as compute_ndsi, ndvi as compute_ndvi
    from baseline.ndsi_snow import classify, compute_sca_fsca, sensitivity
    from viz.maps import plot_rgb, plot_ndsi, plot_snow_map
    from viz.charts import plot_sensitivity
    from export.rasters import save_raster
    from export.tables import save_csv, save_json

    print("\n" + "=" * 70)
    print("PHASE 4: NDSI Baseline Snow Classification")
    print("=" * 70)

    ndsi_cfg = cfg["ndsi"]
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    rast_dir = PROJECT_ROOT / "outputs" / "rasters"
    tbl_dir = PROJECT_ROOT / "outputs" / "tables"

    snow_maps = {}
    sca_results = {}

    for date_str, pdata in processed.items():
        print(f"\n--- {date_str} ---")
        bands = pdata["bands"]
        ndsi_arr = pdata["ndsi"]
        valid = pdata["valid_strict"]
        transform = pdata["transform"]
        crs = pdata["crs"]
        pixel_area = pdata["pixel_area_m2"]

        # NDVI
        ndvi_arr = compute_ndvi(bands["B08"], bands["B04"])

        # Classify
        snow_map = classify(
            ndsi_arr, bands["B08"], bands["B03"], valid,
            thr=ndsi_cfg["threshold"],
            nir_min=ndsi_cfg["nir_min"],
            green_min=ndsi_cfg["green_min"],
        )

        # SCA/FSCA
        sca = compute_sca_fsca(snow_map, valid, pixel_area)
        print(f"  FSCA = {sca['FSCA']:.3f} ({sca['FSCA']:.1%})")
        print(f"  SCA  = {sca['SCA_km2']:.1f} km²")
        print(f"  Snow pixels: {sca['snow_pixels']:,}")
        print(f"  Valid pixels: {sca['valid_pixels']:,}")

        # SCA difference between mask variants
        snow_map_sa = classify(
            ndsi_arr, bands["B08"], bands["B03"],
            pdata["valid_snow_aware"],
            thr=ndsi_cfg["threshold"],
            nir_min=ndsi_cfg["nir_min"],
            green_min=ndsi_cfg["green_min"],
        )
        sca_sa = compute_sca_fsca(snow_map_sa, pdata["valid_snow_aware"], pixel_area)
        print(f"  Snow-aware FSCA = {sca_sa['FSCA']:.3f} "
              f"(diff: {sca_sa['FSCA'] - sca['FSCA']:+.4f})")

        # Sensitivity analysis
        sens_df = sensitivity(
            bands["B03"], bands["B11"], bands["B08"], valid, pixel_area,
            thr_range=tuple(ndsi_cfg["sensitivity_range"]),
            thr_step=ndsi_cfg["sensitivity_step"],
            nir_min=ndsi_cfg["nir_min"],
            green_min=ndsi_cfg["green_min"],
        )
        save_csv(sens_df, tbl_dir / f"sensitivity_{date_str}.csv")
        plot_sensitivity(sens_df, fig_dir / f"sensitivity_{date_str}.png")

        # Visualisations
        plot_rgb(bands["B04"], bands["B03"], bands["B02"],
                 title=f"True Colour — {date_str}",
                 out_path=fig_dir / f"rgb_{date_str}.png")

        plot_rgb(bands["B12"], bands["B08"], bands["B04"],
                 title=f"False Colour (SWIR-NIR-Red) — {date_str}",
                 out_path=fig_dir / f"false_colour_{date_str}.png")

        plot_ndsi(ndsi_arr, title=f"NDSI — {date_str}",
                  out_path=fig_dir / f"ndsi_{date_str}.png")

        plot_snow_map(snow_map, title=f"NDSI Snow Map (thr={ndsi_cfg['threshold']}) — {date_str}",
                      out_path=fig_dir / f"snow_map_{date_str}.png")

        # Save rasters
        save_raster(ndsi_arr, transform, crs, rast_dir / f"ndsi_{date_str}.tif")
        save_raster(snow_map.astype(np.float32), transform, crs,
                    rast_dir / f"snow_map_{date_str}.tif", nodata=255)
        save_raster(valid.astype(np.uint8), transform, crs,
                    rast_dir / f"valid_mask_{date_str}.tif")

        snow_maps[date_str] = snow_map
        sca_results[date_str] = sca

    # Save combined SCA table
    save_json(sca_results, tbl_dir / "sca_results.json")

    return {"snow_maps": snow_maps, "sca_results": sca_results}


# ======================================================================
# PHASE 5: Annotation Helper
# ======================================================================

def phase5_annotation_helper(cfg: dict, processed: dict) -> None:
    """Export annotation helper files and pause for labelling."""
    from labels.blocks import make_blocks
    from labels.helper_export import export_for_annotation

    print("\n" + "=" * 70)
    print("PHASE 5: Annotation Helper Export")
    print("=" * 70)

    # Use the first date for annotation
    date_str = list(processed.keys())[0]
    pdata = processed[date_str]
    bands = pdata["bands"]
    transform = pdata["transform"]
    crs = pdata["crs"]

    # Compute AOI bounds in the raster CRS
    h, w = bands["B04"].shape
    xmin = transform.c
    ymax = transform.f
    xmax = xmin + w * abs(transform.a)
    ymin = ymax - h * abs(transform.e)

    blocks = make_blocks(
        (xmin, ymin, xmax, ymax),
        block_size_m=cfg["labels"]["block_size_m"],
        buffer_px=cfg["labels"]["buffer_px"],
        pixel_size_m=abs(transform.a),
        crs=str(crs),
    )

    out_dir = PROJECT_ROOT / "outputs" / "annotation"
    exports = export_for_annotation(bands, transform, crs, blocks, out_dir)

    print(f"\nExported files:")
    for k, v in exports.items():
        print(f"  {k}: {v}")

    print("\n*** PIPELINE PAUSED — Complete annotation in QGIS, then re-run with --phase 6 ***")


# ======================================================================
# PHASE 7: Temporal Change
# ======================================================================

def phase7_temporal_change(cfg: dict, processed: dict, snow_maps: dict) -> dict:
    """Compute temporal snow-cover change."""
    from temporal.change import sca_table, classify_change, common_footprint, CHANGE_LABELS
    from viz.maps import plot_change_map
    from viz.charts import plot_sca_by_date
    from export.rasters import save_raster
    from export.tables import save_json

    print("\n" + "=" * 70)
    print("PHASE 7: Temporal Snow-Cover Change")
    print("=" * 70)

    dates = list(processed.keys())
    if len(dates) < 2:
        print("Need at least 2 dates for change analysis. Skipping.")
        return {}

    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    rast_dir = PROJECT_ROOT / "outputs" / "rasters"
    tbl_dir = PROJECT_ROOT / "outputs" / "tables"

    valid_masks = {d: processed[d]["valid_strict"] for d in dates}
    pixel_area = processed[dates[0]]["pixel_area_m2"]

    # SCA table
    sca = sca_table(snow_maps, valid_masks, pixel_area)
    save_json(sca, tbl_dir / "sca_temporal.json")
    plot_sca_by_date(sca, fig_dir / "sca_by_date.png")

    print("\nSCA/FSCA per date:")
    for d, stats in sca["per_date"].items():
        print(f"  {d}: FSCA_scene={stats['FSCA_scene']:.3f}, "
              f"FSCA_common={stats['FSCA_common']:.3f}, "
              f"SCA={stats['SCA_km2_common']:.1f} km²")

    # Pairwise change maps
    for i in range(len(dates) - 1):
        d1, d2 = dates[i], dates[i + 1]
        common = common_footprint([valid_masks[d1], valid_masks[d2]])
        change = classify_change(snow_maps[d1], snow_maps[d2], common)

        # Report
        for cls, label in CHANGE_LABELS.items():
            if cls == 255:
                continue
            count = int((change == cls).sum())
            frac = count / int(common.sum()) if common.sum() > 0 else 0
            print(f"  {d1}→{d2} {label}: {count:,} px ({frac:.1%})")

        plot_change_map(
            change,
            title=f"Observed Snow-Cover Change: {d1} → {d2}",
            out_path=fig_dir / f"change_{d1}_to_{d2}.png",
        )
        save_raster(
            change.astype(np.float32),
            processed[d1]["transform"],
            processed[d1]["crs"],
            rast_dir / f"change_{d1}_to_{d2}.tif",
            nodata=255,
        )

    return sca


# ======================================================================
# MAIN
# ======================================================================

def main():
    parser = argparse.ArgumentParser(description="HydroSnow AI Pipeline")
    parser.add_argument("--phase", type=int, default=1, help="Starting phase (1-8)")
    parser.add_argument("--config", type=str, default=None, help="Config path")
    parser.add_argument("--aoi", type=str, default=None, help="AOI key to use")
    parser.add_argument("--tile", type=str, default=None, help="MGRS tile to use")
    parser.add_argument("--dates", nargs="+", default=None, help="Dates to fetch (YYYY-MM-DD)")
    args = parser.parse_args()

    cfg = load_config(Path(args.config) if args.config else None)
    print(f"HydroSnow AI Pipeline — Phase {args.phase}+")
    print(f"Config: {cfg['project']['name']} v{cfg['project']['version']}")

    candidates = None
    scene_data = None
    processed = None
    baseline_results = None

    if args.phase <= 1:
        candidates = phase1_stac_search(cfg)
        print("\n*** Phase 1 complete. Review scene_candidates.csv and "
              "re-run with --phase 2 --aoi <key> --tile <tile> --dates <d1> <d2> ***")
        return

    if args.phase <= 2:
        if not args.aoi or not args.tile or not args.dates:
            print("Phase 2 requires --aoi, --tile, and --dates arguments.")
            return
        scene_data = phase2_fetch(cfg, candidates, args.aoi, args.tile, args.dates)

    if args.phase <= 3:
        if scene_data is None:
            print("Phase 3 requires scene data from Phase 2.")
            return
        processed = phase3_preprocess(cfg, scene_data)

    if args.phase <= 4:
        if processed is None:
            print("Phase 4 requires preprocessed data from Phase 3.")
            return
        baseline_results = phase4_ndsi_baseline(cfg, processed)

    if args.phase <= 5:
        if processed is None:
            print("Phase 5 requires preprocessed data.")
            return
        phase5_annotation_helper(cfg, processed)
        return  # STOP for annotation

    if args.phase <= 7:
        if processed is not None and baseline_results is not None:
            phase7_temporal_change(
                cfg, processed, baseline_results["snow_maps"]
            )

    print("\n" + "=" * 70)
    print("Pipeline complete.")
    print("=" * 70)


if __name__ == "__main__":
    main()
