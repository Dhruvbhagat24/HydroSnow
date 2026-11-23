"""HydroSnow AI — NDSI-based snow classification baseline.

MODIS-heritage parameters (Hall et al., 2002; Riggs et al., 2016):
  - NDSI threshold = 0.4
  - NIR minimum reflectance = 0.11 (excludes dark targets / water)
  - Green minimum reflectance = 0.10 (excludes dark targets)

These parameters should be verified against the literature for the
specific study area and sensor (Sentinel-2 vs MODIS).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from indices.spectral import ndsi as compute_ndsi


def classify(
    ndsi_arr: np.ndarray,
    nir: np.ndarray,
    green: np.ndarray,
    valid: np.ndarray,
    thr: float = 0.4,
    nir_min: float = 0.11,
    green_min: float = 0.10,
) -> np.ndarray:
    """Classify snow/non-snow from NDSI with reflectance constraints.

    Parameters
    ----------
    ndsi_arr : float32 array
        NDSI values.
    nir : float32 array
        NIR reflectance.
    green : float32 array
        Green reflectance.
    valid : bool array
        Valid-pixel mask (True = usable).
    thr : float
        NDSI threshold.
    nir_min : float
        Minimum NIR reflectance.
    green_min : float
        Minimum Green reflectance.

    Returns
    -------
    uint8 array
        0 = non-snow, 1 = snow, 255 = invalid.
    """
    result = np.full(ndsi_arr.shape, 255, dtype=np.uint8)

    # Only classify valid pixels
    usable = valid & ~np.isnan(ndsi_arr) & ~np.isnan(nir) & ~np.isnan(green)
    result[usable] = 0  # default non-snow

    # Snow where all conditions met
    snow = usable & (ndsi_arr >= thr) & (nir >= nir_min) & (green >= green_min)
    result[snow] = 1

    return result


def compute_sca_fsca(
    snow_map: np.ndarray,
    valid_mask: np.ndarray,
    pixel_area_m2: float,
) -> dict:
    """Compute Snow-Covered Area and Fractional SCA.

    Parameters
    ----------
    snow_map : uint8 array
        0=non-snow, 1=snow, 255=invalid.
    valid_mask : bool array
        True where pixel is valid.
    pixel_area_m2 : float
        Area of a single pixel in m².

    Returns
    -------
    dict with SCA_km2, FSCA, snow_pixels, valid_pixels, etc.
    """
    snow_pixels = int(((snow_map == 1) & valid_mask).sum())
    nonsnow_pixels = int(((snow_map == 0) & valid_mask).sum())
    valid_pixels = int(valid_mask.sum())
    total_pixels = snow_map.size

    fsca = snow_pixels / valid_pixels if valid_pixels > 0 else np.nan
    sca_km2 = snow_pixels * pixel_area_m2 / 1e6

    return {
        "snow_pixels": snow_pixels,
        "nonsnow_pixels": nonsnow_pixels,
        "valid_pixels": valid_pixels,
        "total_pixels": total_pixels,
        "invalid_pixels": total_pixels - valid_pixels,
        "FSCA": fsca,
        "SCA_km2": sca_km2,
        "pixel_area_m2": pixel_area_m2,
    }


def sensitivity(
    green: np.ndarray,
    swir: np.ndarray,
    nir: np.ndarray,
    valid: np.ndarray,
    pixel_area_m2: float,
    thr_range: tuple[float, float] = (0.20, 0.60),
    thr_step: float = 0.05,
    nir_min: float = 0.11,
    green_min: float = 0.10,
) -> pd.DataFrame:
    """Run NDSI threshold sensitivity analysis.

    Tests thresholds from thr_range[0] to thr_range[1] inclusive,
    with and without reflectance constraints.

    Returns a DataFrame with threshold, constraints flag, SCA, FSCA.
    """
    ndsi_arr = compute_ndsi(green, swir)
    thresholds = np.arange(thr_range[0], thr_range[1] + thr_step / 2, thr_step)
    rows = []

    for thr in thresholds:
        # With constraints
        snow_map = classify(ndsi_arr, nir, green, valid, thr, nir_min, green_min)
        stats = compute_sca_fsca(snow_map, valid, pixel_area_m2)
        rows.append({
            "threshold": round(float(thr), 2),
            "constraints": True,
            "nir_min": nir_min,
            "green_min": green_min,
            **stats,
        })

        # Without constraints (NDSI only)
        snow_map_nc = classify(ndsi_arr, nir, green, valid, thr, 0.0, 0.0)
        stats_nc = compute_sca_fsca(snow_map_nc, valid, pixel_area_m2)
        rows.append({
            "threshold": round(float(thr), 2),
            "constraints": False,
            "nir_min": 0.0,
            "green_min": 0.0,
            **stats_nc,
        })

    return pd.DataFrame(rows)
