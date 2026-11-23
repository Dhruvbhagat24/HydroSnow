"""HydroSnow AI — Spatial block generation for train/val/test splits."""
from __future__ import annotations

import numpy as np
import geopandas as gpd
from shapely.geometry import box


def make_blocks(
    aoi_bounds: tuple[float, float, float, float],
    block_size_m: float = 4000,
    buffer_px: int = 1,
    pixel_size_m: float = 20.0,
    crs: str = "EPSG:32644",
    seed: int = 42,
) -> gpd.GeoDataFrame:
    """Create spatial blocks covering the AOI with train/val/test assignments.

    Parameters
    ----------
    aoi_bounds : (xmin, ymin, xmax, ymax)
        AOI bounds in the target CRS (metric).
    block_size_m : float
        Side length of each square block in metres.
    buffer_px : int
        Buffer in pixels between blocks of different splits.
    pixel_size_m : float
        Pixel size for buffer calculation.
    crs : str
        CRS of the bounds.
    seed : int
        Random seed for split assignment.

    Returns
    -------
    GeoDataFrame with columns: block_id, geometry, split, buffer_m.
    """
    xmin, ymin, xmax, ymax = aoi_bounds
    buffer_m = buffer_px * pixel_size_m

    blocks = []
    block_id = 0
    y = ymin
    while y < ymax:
        x = xmin
        while x < xmax:
            geom = box(x, y, min(x + block_size_m, xmax), min(y + block_size_m, ymax))
            blocks.append({"block_id": block_id, "geometry": geom})
            block_id += 1
            x += block_size_m
        y += block_size_m

    gdf = gpd.GeoDataFrame(blocks, crs=crs)

    # Random split assignment: ~60% train, ~20% val, ~20% test
    rng = np.random.RandomState(seed)
    n = len(gdf)
    splits = rng.choice(["train", "val", "test"], size=n, p=[0.6, 0.2, 0.2])
    gdf["split"] = splits
    gdf["buffer_m"] = buffer_m

    return gdf
