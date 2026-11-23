"""HydroSnow AI — Spectral indices.

Safe-division NDSI and NDVI with NaN handling.
"""
from __future__ import annotations

import numpy as np


def _safe_ratio(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Compute (a - b) / (a + b) with NaN where denominator is 0 or inputs NaN."""
    a = a.astype(np.float32)
    b = b.astype(np.float32)
    denom = a + b
    result = np.full(a.shape, np.nan, dtype=np.float32)
    valid = (denom != 0) & ~np.isnan(a) & ~np.isnan(b)
    result[valid] = (a[valid] - b[valid]) / denom[valid]
    return result


def ndsi(green: np.ndarray, swir: np.ndarray) -> np.ndarray:
    """Normalized Difference Snow Index.

    NDSI = (Green - SWIR1.6) / (Green + SWIR1.6)

    Parameters
    ----------
    green : array (float32)
        Green band reflectance (B03).
    swir : array (float32)
        SWIR 1.6 µm reflectance (B11).

    Returns
    -------
    ndsi : array (float32)
        Values in [-1, 1], NaN where invalid.
    """
    return _safe_ratio(green, swir)


def ndvi(nir: np.ndarray, red: np.ndarray) -> np.ndarray:
    """Normalized Difference Vegetation Index.

    NDVI = (NIR - Red) / (NIR + Red)

    Parameters
    ----------
    nir : array (float32)
        NIR band reflectance (B08).
    red : array (float32)
        Red band reflectance (B04).

    Returns
    -------
    ndvi : array (float32)
        Values in [-1, 1], NaN where invalid.
    """
    return _safe_ratio(nir, red)
