"""HydroSnow AI — Fetch and cache raster assets.

Uses rasterio windowed reads clipped to the AOI to avoid downloading full
tiles. Saves clipped GeoTIFFs with provenance metadata.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import rasterio
from rasterio.windows import from_bounds
from rasterio.crs import CRS
from shapely.geometry import box

# Required for public COGs on AWS
os.environ["AWS_NO_SIGN_REQUEST"] = "YES"
os.environ["GDAL_HTTP_TIMEOUT"] = "30"
os.environ["GDAL_HTTP_MAX_RETRY"] = "5"
os.environ["GDAL_HTTP_RETRY_DELAY"] = "3"


# Map from logical band names to expected STAC asset keys
# (verified at runtime — see discover_asset_keys)
BAND_ASSET_MAP = {
    "B02": ["blue", "B02", "b02"],
    "B03": ["green", "B03", "b03"],
    "B04": ["red", "B04", "b04"],
    "B08": ["nir", "B08", "b08", "nir08"],
    "B11": ["swir16", "B11", "b11"],
    "B12": ["swir22", "B12", "b12"],
    "SCL": ["scl", "SCL"],
}


def discover_asset_key(item, band: str) -> str:
    """Find the actual asset key for a logical band name."""
    candidates = BAND_ASSET_MAP.get(band, [band])
    for c in candidates:
        if c in item.assets:
            return c
    raise KeyError(
        f"Cannot find asset for band {band} in item {item.id}. "
        f"Available: {list(item.assets.keys())}"
    )


def get_asset_href(item, band: str) -> str:
    """Return the href for a band asset."""
    key = discover_asset_key(item, band)
    return item.assets[key].href


def fetch_clipped_band(
    href: str,
    bbox: list[float],
    bbox_crs: CRS | str = "EPSG:4326",
) -> tuple[np.ndarray, dict]:
    """Read a windowed region from a COG, clipped to bbox.

    Returns (data_array, profile) where data_array is 2D.
    """
    with rasterio.open(href) as src:
        # Transform bbox to raster CRS if needed
        if str(bbox_crs) != str(src.crs):
            from pyproj import Transformer
            transformer = Transformer.from_crs(
                bbox_crs, src.crs, always_xy=True
            )
            x0, y0 = transformer.transform(bbox[0], bbox[1])
            x1, y1 = transformer.transform(bbox[2], bbox[3])
            native_bbox = [
                min(x0, x1), min(y0, y1),
                max(x0, x1), max(y0, y1),
            ]
        else:
            native_bbox = bbox

        window = from_bounds(*native_bbox, src.transform)
        data = src.read(1, window=window)
        win_transform = rasterio.windows.transform(window, src.transform)
        profile = src.profile.copy()
        profile.update(
            width=data.shape[1],
            height=data.shape[0],
            transform=win_transform,
        )
    return data, profile


def save_clipped_band(
    data: np.ndarray,
    profile: dict,
    out_path: Path,
) -> Path:
    """Write a 2D array as a single-band GeoTIFF."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    profile = profile.copy()
    profile.update(count=1, compress="deflate", driver="GTiff")
    # Clean up tiling if dimensions are smaller than block size
    if "blockxsize" in profile and profile["blockxsize"] > data.shape[1]:
        profile.pop("blockxsize", None)
        profile.pop("blockysize", None)
        profile["tiled"] = False
    elif "blockysize" in profile and profile["blockysize"] > data.shape[0]:
        profile.pop("blockxsize", None)
        profile.pop("blockysize", None)
        profile["tiled"] = False
    with rasterio.open(out_path, "w", **profile) as dst:
        dst.write(data, 1)
    return out_path


def fetch_and_cache_scene(
    item,
    bbox: list[float],
    bands: list[str],
    cache_dir: Path,
    offset: int = 0,
) -> dict[str, Any]:
    """Fetch all bands for one scene, save to cache, write provenance.

    Returns provenance dict.
    """
    scene_id = item.id
    dt_str = item.properties.get("datetime", "unknown")
    scene_dir = cache_dir / scene_id
    scene_dir.mkdir(parents=True, exist_ok=True)

    provenance = {
        "item_id": scene_id,
        "collection": item.collection_id,
        "datetime": dt_str,
        "processing_baseline": item.properties.get("s2:processing_baseline", "unknown"),
        "reflectance_offset": offset,
        "query_bbox": bbox,
        "retrieval_time": datetime.now(timezone.utc).isoformat(),
        "assets": {},
    }

    for band in bands:
        out_path = scene_dir / f"{band}.tif"
        if out_path.exists() and out_path.stat().st_size > 1000:
            print(f"    Band {band} already cached at {out_path.name}")
            with rasterio.open(out_path) as src:
                shape = [src.height, src.width]
                dtype = str(src.dtypes[0])
            href = get_asset_href(item, band)
            provenance["assets"][band] = {
                "href": href,
                "local_path": str(out_path),
                "shape": shape,
                "dtype": dtype,
            }
            continue

        href = get_asset_href(item, band)
        data, profile = fetch_clipped_band(href, bbox)
        save_clipped_band(data, profile, out_path)
        provenance["assets"][band] = {
            "href": href,
            "local_path": str(out_path),
            "shape": list(data.shape),
            "dtype": str(data.dtype),
        }

    # Write provenance
    prov_path = scene_dir / "provenance.json"
    with open(prov_path, "w", encoding="utf-8") as f:
        json.dump(provenance, f, indent=2)

    return provenance
