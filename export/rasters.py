"""HydroSnow AI — Raster export utilities."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio


def save_raster(
    data: np.ndarray,
    transform,
    crs,
    out_path: Path,
    dtype: str = "float32",
    nodata: float | int | None = None,
    compress: str = "deflate",
) -> Path:
    """Save a 2D array as a GeoTIFF."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    h, w = data.shape
    profile = {
        "driver": "GTiff",
        "dtype": dtype,
        "count": 1,
        "height": h,
        "width": w,
        "crs": crs,
        "transform": transform,
        "compress": compress,
    }
    if nodata is not None:
        profile["nodata"] = nodata
    with rasterio.open(out_path, "w", **profile) as dst:
        dst.write(data.astype(dtype), 1)
    return out_path
