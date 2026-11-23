"""HydroSnow AI — Feature building for ML."""
from __future__ import annotations

import numpy as np

from indices.spectral import ndsi, ndvi


def build_features(
    bands: dict[str, np.ndarray],
    feature_names: list[str],
    valid_mask: np.ndarray,
) -> tuple[np.ndarray, list[str]]:
    """Build a feature matrix from band stacks.

    Parameters
    ----------
    bands : dict
        Band name → 2D float32 array (at 20 m).
    feature_names : list of str
        Ordered feature names (e.g., B02, B03, ..., NDSI, NDVI).
    valid_mask : bool array (2D)
        True where pixels are valid.

    Returns
    -------
    X : ndarray shape (n_valid, n_features)
    names : list of str
    """
    # Compute derived indices if needed
    derived = {}
    if "NDSI" in feature_names:
        derived["NDSI"] = ndsi(bands["B03"], bands["B11"])
    if "NDVI" in feature_names:
        derived["NDVI"] = ndvi(bands["B08"], bands["B04"])

    # Stack
    all_data = {**bands, **derived}

    flat_mask = valid_mask.ravel()
    n_valid = int(flat_mask.sum())
    n_features = len(feature_names)
    X = np.empty((n_valid, n_features), dtype=np.float32)

    for i, fname in enumerate(feature_names):
        if fname not in all_data:
            raise KeyError(f"Feature '{fname}' not available. Have: {list(all_data.keys())}")
        X[:, i] = all_data[fname].ravel()[flat_mask]

    return X, feature_names
