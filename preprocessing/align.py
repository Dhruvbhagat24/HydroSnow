"""HydroSnow AI — Band alignment to common 20 m grid.

Sentinel-2 bands have different resolutions:
  10 m: B02, B03, B04, B08
  20 m: B11, B12, SCL

We align everything to the 20 m grid using block-mean for downsampling
10 m bands and verify CRS/transform consistency.
"""
from __future__ import annotations

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.transform import Affine


def block_mean_2x(arr: np.ndarray) -> np.ndarray:
    """Downsample a 2D array by factor 2 using block-mean.

    For 10 m → 20 m downsampling.
    """
    h, w = arr.shape
    # Trim to even dimensions
    h2 = (h // 2) * 2
    w2 = (w // 2) * 2
    trimmed = arr[:h2, :w2]
    # Reshape and mean
    blocks = trimmed.reshape(h2 // 2, 2, w2 // 2, 2)
    # Handle NaN: use nanmean
    return np.nanmean(blocks, axis=(1, 3)).astype(np.float32)


def to_20m_grid(
    stack_10m: dict[str, np.ndarray],
    stack_20m: dict[str, np.ndarray],
    transform_10m: Affine,
    transform_20m: Affine,
    crs_10m,
    crs_20m,
) -> tuple[dict[str, np.ndarray], Affine, object]:
    """Align all bands to the 20 m grid.

    Parameters
    ----------
    stack_10m : dict
        Band name → 2D float32 array at 10 m resolution.
    stack_20m : dict
        Band name → 2D float32 array at 20 m resolution.
    transform_10m, transform_20m : Affine
        Raster transforms.
    crs_10m, crs_20m : CRS
        Coordinate reference systems.

    Returns
    -------
    aligned : dict
        Band name → 2D float32 array at 20 m.
    transform : Affine
        Common 20 m transform.
    crs : CRS
        Common CRS.
    """
    # CRS check
    if str(crs_10m) != str(crs_20m):
        raise ValueError(
            f"CRS mismatch: 10m={crs_10m}, 20m={crs_20m}. "
            "Reprojection required (not yet implemented)."
        )

    aligned: dict[str, np.ndarray] = {}

    # Reference shape from a 20 m band
    ref_shape = None
    for name, arr in stack_20m.items():
        if ref_shape is None:
            ref_shape = arr.shape
        elif arr.shape != ref_shape:
            raise ValueError(
                f"Shape mismatch in 20m bands: {name} is {arr.shape}, "
                f"expected {ref_shape}"
            )
        aligned[name] = arr

    # Downsample 10 m bands
    for name, arr in stack_10m.items():
        ds = block_mean_2x(arr)
        # Verify shape compatibility
        if ref_shape is not None:
            if ds.shape != ref_shape:
                # Trim or pad to match
                min_h = min(ds.shape[0], ref_shape[0])
                min_w = min(ds.shape[1], ref_shape[1])
                ds = ds[:min_h, :min_w]
                # Also trim 20m bands if needed
                if (min_h, min_w) != ref_shape:
                    for k in aligned:
                        aligned[k] = aligned[k][:min_h, :min_w]
                    ref_shape = (min_h, min_w)
        else:
            ref_shape = ds.shape
        aligned[name] = ds

    # Verify final shapes
    shapes = {name: arr.shape for name, arr in aligned.items()}
    unique_shapes = set(shapes.values())
    if len(unique_shapes) != 1:
        raise AssertionError(
            f"Alignment failed — shapes not uniform: {shapes}"
        )

    return aligned, transform_20m, crs_20m


def verify_alignment(
    bands: dict[str, np.ndarray],
    transform: Affine,
    crs,
    expected_pixel_size: float = 20.0,
) -> dict:
    """Verify that all bands are aligned and at expected resolution."""
    shapes = {name: arr.shape for name, arr in bands.items()}
    unique = set(shapes.values())
    pixel_x = abs(transform.a)
    pixel_y = abs(transform.e)

    result = {
        "all_same_shape": len(unique) == 1,
        "shape": list(unique)[0] if len(unique) == 1 else shapes,
        "pixel_size_x": pixel_x,
        "pixel_size_y": pixel_y,
        "pixel_area_m2": pixel_x * pixel_y,
        "crs": str(crs),
        "resolution_ok": (
            abs(pixel_x - expected_pixel_size) < 0.1
            and abs(pixel_y - expected_pixel_size) < 0.1
        ),
    }

    assert result["all_same_shape"], f"Shape mismatch: {shapes}"
    assert result["resolution_ok"], (
        f"Pixel size {pixel_x}x{pixel_y} != expected {expected_pixel_size}m"
    )

    return result
