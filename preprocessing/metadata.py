"""HydroSnow AI — Metadata handling for processing baselines and offsets."""
from __future__ import annotations


def get_reflectance_offset(item) -> int:
    """Determine the DN-to-reflectance offset for a STAC item.

    Sentinel-2 processing baselines >= 04.00 introduced a -1000 offset
    for reflectance bands. The correct formula is:
        reflectance = (DN + offset) / 10000

    We check both s2:processing_baseline and raster:bands metadata.
    """
    props = item.properties if hasattr(item, "properties") else item

    # Method 1: Check processing baseline version
    baseline = props.get("s2:processing_baseline", "unknown")
    if baseline != "unknown":
        try:
            if float(baseline) >= 4.0:
                return -1000
        except (ValueError, TypeError):
            pass

    # Method 2: Check raster:bands in assets
    if hasattr(item, "assets"):
        for asset in item.assets.values():
            bands = asset.extra_fields.get("raster:bands", [])
            for band in bands:
                if "offset" in band:
                    return int(band["offset"])

    return 0


def get_scale_factor(item) -> float:
    """Return the scale factor (always 1e-4 for Sentinel-2)."""
    return 1e-4
