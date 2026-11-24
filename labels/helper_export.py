"""HydroSnow AI — Export helper images for manual annotation.

Creates true-colour and false-colour GeoTIFFs, blocks GeoPackage, and
an empty labels GeoPackage for annotation in QGIS.

IMPORTANT: The annotation helper must NOT include any NDSI or snow-map
layers, to avoid biasing the annotator.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
import geopandas as gpd
from shapely.geometry import box


def _normalise_for_display(arr: np.ndarray, pmin: float = 2, pmax: float = 98) -> np.ndarray:
    """Percentile-stretch a band for display (0–255 uint8)."""
    valid = arr[~np.isnan(arr)]
    if valid.size == 0:
        return np.zeros(arr.shape, dtype=np.uint8)
    lo = np.percentile(valid, pmin)
    hi = np.percentile(valid, pmax)
    stretched = np.clip((arr - lo) / (hi - lo + 1e-10), 0, 1)
    result = (stretched * 255).astype(np.uint8)
    result[np.isnan(arr)] = 0
    return result


def export_for_annotation(
    bands: dict[str, np.ndarray],
    transform,
    crs,
    blocks_gdf: gpd.GeoDataFrame,
    out_dir: Path,
) -> dict[str, Path]:
    """Export annotation helper files.

    Parameters
    ----------
    bands : dict
        Must include B02, B03, B04, B08, B11, B12.
    transform : Affine
    crs : CRS
    blocks_gdf : GeoDataFrame
        Spatial blocks with split assignments.
    out_dir : Path

    Returns
    -------
    dict mapping file type to path.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    h, w = bands["B04"].shape
    outputs = {}

    # 1. True-colour RGB (B04, B03, B02)
    rgb_path = out_dir / "true_colour_rgb.tif"
    profile = {
        "driver": "GTiff",
        "dtype": "uint8",
        "count": 3,
        "height": h,
        "width": w,
        "crs": crs,
        "transform": transform,
        "compress": "deflate",
    }
    with rasterio.open(rgb_path, "w", **profile) as dst:
        dst.write(_normalise_for_display(bands["B04"]), 1)  # R
        dst.write(_normalise_for_display(bands["B03"]), 2)  # G
        dst.write(_normalise_for_display(bands["B02"]), 3)  # B
    outputs["true_colour"] = rgb_path

    # 2. False-colour SWIR-NIR-Red (B12, B08, B04) — snow appears bright cyan / turquoise
    fc_path = out_dir / "false_colour_swir_nir_red.tif"
    with rasterio.open(fc_path, "w", **profile) as dst:
        dst.write(_normalise_for_display(bands["B12"]), 1)  # R=SWIR
        dst.write(_normalise_for_display(bands["B08"]), 2)  # G=NIR
        dst.write(_normalise_for_display(bands["B04"]), 3)  # B=Red
    outputs["false_colour"] = fc_path

    # 3. Blocks GeoPackage
    blocks_path = out_dir / "blocks.gpkg"
    blocks_gdf.to_file(blocks_path, driver="GPKG")
    outputs["blocks"] = blocks_path

    # 4. Empty labels GeoPackage with explicit Polygon geometry type
    import os
    import pandas as pd
    import pyogrio
    labels_path = out_dir / "labels.gpkg"
    if labels_path.exists():
        os.remove(labels_path)
    empty_labels = gpd.GeoDataFrame(
        {
            "class": pd.Series(dtype="str"),
            "notes": pd.Series(dtype="str"),
            "geometry": gpd.GeoSeries([], dtype="geometry"),
        },
        geometry="geometry",
        crs=crs,
    )
    pyogrio.write_dataframe(
        empty_labels,
        labels_path,
        driver="GPKG",
        layer="labels",
        geometry_type="Polygon",
    )
    outputs["labels"] = labels_path

    # 5. Print QGIS instructions
    print("\n" + "=" * 70)
    print("ANNOTATION INSTRUCTIONS (QGIS)")
    print("=" * 70)
    print(f"""
1. Open QGIS and load the following layers:
   - True colour: {rgb_path}
   - False colour: {fc_path}
   - Blocks:       {blocks_path}
   - Labels:       {labels_path}

2. Style the blocks layer with 'split' column colouring:
   - train = green, val = yellow, test = red

3. Toggle Edit Mode on the 'labels' layer.

4. For each block, digitise polygons:
   - Set 'class' to one of: snow, bare, veg, water, shadow, uncertain
   - In false colour (B12, B08, B04): Snow is BRIGHT CYAN / TURQUOISE; water and deep cast shadow are dark navy/black; rock/soil is reddish-orange/brown.
   - Use 'shadow' ONLY for terrain you are confident is snow-free (e.g. bare rock or soil in shadow).
   - Use 'uncertain' for ANY ambiguous shadowed area where snow cannot be reliably distinguished. These are automatically excluded from scoring.
   - Only label shadowed snow as 'snow' when clearly continuous with sunlit snow.
   - Check your first five polygons against true colour (true_colour_rgb.tif) before continuing.
   - Draw many modest, well-distributed polygons rather than a few giant ones to avoid dominating pixel weights.
   - Required split counts for valid evaluation:
     * Train blocks (green): ≥25 snow and ≥25 non-snow polygons
     * Test blocks (red): strictly ≥15 snow and ≥15 non-snow polygons (decisive evaluation condition)
   - Note on independence: Labels are independent of the NDSI threshold, but derived from the same S2 optical imagery.
   - With 15 test blocks, cluster bootstrap confidence intervals will reflect spatial autocorrelation and cluster variance.

5. Save edits and export to: {labels_path}

6. Important: Use ONLY the true-colour and false-colour images for
   annotation. Do NOT use any NDSI or snow classification layers.
""")
    print("=" * 70)

    return outputs
