"""HydroSnow AI — RF prediction."""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import RandomForestClassifier


def predict(
    clf: RandomForestClassifier,
    X: np.ndarray,
    valid_mask: np.ndarray,
    shape_2d: tuple[int, int],
) -> np.ndarray:
    """Apply trained RF to produce a spatial snow map.

    Parameters
    ----------
    clf : trained model
    X : (n_valid, n_features) — features for valid pixels
    valid_mask : 2D bool array
    shape_2d : (height, width)

    Returns
    -------
    uint8 2D array: 0=non-snow, 1=snow, 255=invalid.
    """
    result = np.full(shape_2d, 255, dtype=np.uint8)
    preds = clf.predict(X)
    result[valid_mask] = preds.astype(np.uint8)
    return result
