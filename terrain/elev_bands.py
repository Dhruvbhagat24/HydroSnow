"""HydroSnow AI — Elevation-band SCA analysis."""
from __future__ import annotations

import numpy as np
import pandas as pd


def sca_by_elevation(
    snow_maps: dict[str, np.ndarray],
    valid_masks: dict[str, np.ndarray],
    dem: np.ndarray,
    pixel_area_m2: float,
    band_width_m: float = 500,
) -> pd.DataFrame:
    """Compute SCA/FSCA per elevation band and per date.

    Parameters
    ----------
    snow_maps : dict date_label → uint8 (0/1/255)
    valid_masks : dict date_label → bool
    dem : 2D float32 — DEM aligned to snow map grid
    pixel_area_m2 : float
    band_width_m : float

    Returns
    -------
    DataFrame with columns: date, elev_min, elev_max, snow_pixels,
    valid_pixels, FSCA, SCA_km2.
    """
    valid_dem = dem[~np.isnan(dem)]
    if valid_dem.size == 0:
        return pd.DataFrame()

    elev_min = np.floor(valid_dem.min() / band_width_m) * band_width_m
    elev_max = np.ceil(valid_dem.max() / band_width_m) * band_width_m
    bands = np.arange(elev_min, elev_max + band_width_m, band_width_m)

    rows = []
    for date_label in snow_maps:
        sm = snow_maps[date_label]
        vm = valid_masks[date_label]
        for i in range(len(bands) - 1):
            lo, hi = bands[i], bands[i + 1]
            in_band = (dem >= lo) & (dem < hi) & ~np.isnan(dem)
            valid_in_band = in_band & vm
            snow_in_band = (sm == 1) & valid_in_band

            n_valid = int(valid_in_band.sum())
            n_snow = int(snow_in_band.sum())

            rows.append({
                "date": date_label,
                "elev_min": float(lo),
                "elev_max": float(hi),
                "snow_pixels": n_snow,
                "valid_pixels": n_valid,
                "FSCA": n_snow / n_valid if n_valid > 0 else np.nan,
                "SCA_km2": n_snow * pixel_area_m2 / 1e6,
            })

    return pd.DataFrame(rows)
