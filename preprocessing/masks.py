"""HydroSnow AI — SCL-based cloud/invalid masking.

Sentinel-2 Scene Classification Layer (SCL) classes:
  0: NO_DATA
  1: SATURATED_OR_DEFECTIVE
  2: CAST_SHADOW (flagged)
  3: CLOUD_SHADOW
  4: VEGETATION
  5: BARE_SOIL
  6: WATER
  7: UNCLASSIFIED (flagged)
  8: CLOUD_MEDIUM_PROBABILITY
  9: CLOUD_HIGH_PROBABILITY
 10: THIN_CIRRUS
 11: SNOW_ICE
"""
from __future__ import annotations

import numpy as np


SCL_LABELS = {
    0: "NO_DATA",
    1: "SATURATED_OR_DEFECTIVE",
    2: "CAST_SHADOW",
    3: "CLOUD_SHADOW",
    4: "VEGETATION",
    5: "BARE_SOIL",
    6: "WATER",
    7: "UNCLASSIFIED",
    8: "CLOUD_MEDIUM_PROBABILITY",
    9: "CLOUD_HIGH_PROBABILITY",
    10: "THIN_CIRRUS",
    11: "SNOW_ICE",
}

# Classes always invalid in strict mode
STRICT_INVALID = {0, 1, 3, 8, 9, 10}
# Flagged classes — counted but not necessarily masked
FLAGGED = {2, 7}


def valid_mask(
    scl: np.ndarray,
    variant: str = "strict",
    ndsi: np.ndarray | None = None,
    swir: np.ndarray | None = None,
    ndsi_threshold: float = 0.4,
    swir_max: float = 0.18,
) -> tuple[np.ndarray, dict]:
    """Create a boolean valid mask from the SCL layer.

    Parameters
    ----------
    scl : array (uint8)
        SCL classification map.
    variant : str
        'strict' — mask all of {0,1,3,8,9,10}; flag {2,7}.
        'snow_aware' — like strict, but retain SCL 8/9 pixels where
                       NDSI >= threshold and SWIR < swir_max (likely
                       snow misclassified as cloud).
    ndsi, swir : arrays (float32), optional
        Required only for snow_aware variant.
    ndsi_threshold, swir_max : float
        Thresholds for snow_aware recovery.

    Returns
    -------
    valid : bool array
        True where pixel is valid (usable).
    report : dict
        Per-class counts and masked fractions.
    """
    total = scl.size

    # Count per class
    class_counts = {}
    for cls in range(12):
        class_counts[cls] = int((scl == cls).sum())

    # Build mask
    invalid = np.zeros(scl.shape, dtype=bool)
    for cls in STRICT_INVALID:
        invalid |= (scl == cls)

    # Snow-aware recovery
    recovered = 0
    if variant == "snow_aware":
        if ndsi is None or swir is None:
            raise ValueError("snow_aware variant requires ndsi and swir arrays")
        # Pixels classified as cloud (8,9) but look like snow
        cloud_mask = (scl == 8) | (scl == 9)
        snow_like = cloud_mask & (ndsi >= ndsi_threshold) & (swir < swir_max)
        recovered = int(snow_like.sum())
        invalid &= ~snow_like  # un-mask these

    valid = ~invalid

    # Report
    masked_count = int(invalid.sum())
    flagged_count = sum(class_counts.get(c, 0) for c in FLAGGED)
    report = {
        "total_pixels": total,
        "valid_pixels": int(valid.sum()),
        "masked_pixels": masked_count,
        "masked_fraction": masked_count / total if total > 0 else 0.0,
        "flagged_pixels": flagged_count,
        "flagged_fraction": flagged_count / total if total > 0 else 0.0,
        "recovered_snow_pixels": recovered,
        "class_counts": class_counts,
        "variant": variant,
    }

    return valid, report
