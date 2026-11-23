"""HydroSnow AI — DN to reflectance conversion.

Applies the formula: reflectance = (DN + offset) * scale
Default scale = 1e-4 for Sentinel-2.
"""
from __future__ import annotations

import numpy as np


def to_reflectance(
    dn: np.ndarray,
    offset: int | float,
    scale: float = 1e-4,
    nodata: int | float | None = 0,
) -> np.ndarray:
    """Convert digital numbers to surface reflectance.

    Parameters
    ----------
    dn : array
        Raw DN values (uint16 typically).
    offset : int or float
        Additive offset before scaling (e.g., 0 or -1000).
    scale : float
        Multiplicative scale factor (default 1e-4).
    nodata : int or float or None
        Value to treat as nodata → NaN.

    Returns
    -------
    np.ndarray
        Float32 reflectance array, NaN at nodata positions.
    """
    result = np.empty(dn.shape, dtype=np.float32)

    # Identify nodata
    if nodata is not None:
        mask = dn == nodata
    else:
        mask = np.zeros(dn.shape, dtype=bool)

    # Compute reflectance
    result[:] = (dn.astype(np.float64) + offset) * scale
    result[mask] = np.nan

    return result


def assert_reflectance_sanity(
    refl: np.ndarray,
    band_name: str = "",
    max_valid: float = 1.2,
    min_valid: float = -0.05,
) -> dict:
    """Check that reflectance values are physically plausible.

    Returns a dict with statistics.
    Raises AssertionError if sanity checks fail badly.
    """
    valid = refl[~np.isnan(refl)]
    if valid.size == 0:
        raise AssertionError(f"All-NaN reflectance for band {band_name}")

    stats = {
        "band": band_name,
        "min": float(np.nanmin(valid)),
        "max": float(np.nanmax(valid)),
        "mean": float(np.nanmean(valid)),
        "median": float(np.nanmedian(valid)),
        "nan_fraction": float(np.isnan(refl).sum() / refl.size),
        "in_range_fraction": float(
            ((valid >= min_valid) & (valid <= max_valid)).sum() / valid.size
        ),
    }

    # Hard check: at least 50% of valid pixels should be in plausible range
    if stats["in_range_fraction"] < 0.5:
        raise AssertionError(
            f"Reflectance sanity FAILED for {band_name}: "
            f"only {stats['in_range_fraction']:.1%} of pixels in "
            f"[{min_valid}, {max_valid}]. Stats: {stats}"
        )

    return stats
