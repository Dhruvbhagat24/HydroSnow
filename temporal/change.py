"""HydroSnow AI — Temporal change analysis.

Computes SCA/FSCA change between dates over a common valid footprint.
Uses "observed snow-cover change" — never "melt".
"""
from __future__ import annotations

import numpy as np


def common_footprint(valids: list[np.ndarray]) -> np.ndarray:
    """Intersect multiple valid masks to find the common footprint.

    Parameters
    ----------
    valids : list of 2D bool arrays

    Returns
    -------
    bool array — True where ALL dates are valid.
    """
    result = valids[0].copy()
    for v in valids[1:]:
        assert v.shape == result.shape, (
            f"Shape mismatch: {v.shape} vs {result.shape}"
        )
        result &= v
    return result


def classify_change(
    a: np.ndarray,
    b: np.ndarray,
    common: np.ndarray,
) -> np.ndarray:
    """Classify snow-cover change between two dates.

    Parameters
    ----------
    a : uint8 array — snow map for date A (0/1/255)
    b : uint8 array — snow map for date B (0/1/255)
    common : bool array — common valid footprint

    Returns
    -------
    uint8 array:
        0 = persistent snow-free
        1 = snow loss (snow → no-snow)
        2 = snow gain (no-snow → snow)
        3 = persistent snow
        255 = invalid (outside common footprint)
    """
    result = np.full(a.shape, 255, dtype=np.uint8)

    # Only classify common valid pixels
    snow_a = (a == 1) & common
    snow_b = (b == 1) & common
    nosnow_a = (a == 0) & common
    nosnow_b = (b == 0) & common

    result[nosnow_a & nosnow_b] = 0  # persistent snow-free
    result[snow_a & nosnow_b] = 1    # snow loss
    result[nosnow_a & snow_b] = 2    # snow gain
    result[snow_a & snow_b] = 3      # persistent snow

    # Assert class counts sum to common footprint
    common_count = int(common.sum())
    class_count = int((result != 255).sum())
    assert class_count == common_count, (
        f"Change class count ({class_count}) != common footprint ({common_count})"
    )

    return result


CHANGE_LABELS = {
    0: "persistent snow-free",
    1: "snow loss",
    2: "snow gain",
    3: "persistent snow",
    255: "invalid",
}


def sca_table(
    masks: dict[str, np.ndarray],
    valid_masks: dict[str, np.ndarray],
    pixel_area_m2: float,
) -> dict:
    """Compute SCA/FSCA per date and over common footprint.

    Parameters
    ----------
    masks : dict of date_label → uint8 snow map (0/1/255)
    valid_masks : dict of date_label → bool array
    pixel_area_m2 : float

    Returns
    -------
    dict with per-date and common-footprint SCA/FSCA.
    """
    dates = list(masks.keys())
    common = common_footprint(list(valid_masks.values()))

    result = {
        "per_date": {},
        "common_footprint": {
            "valid_pixels": int(common.sum()),
            "area_km2": int(common.sum()) * pixel_area_m2 / 1e6,
        },
    }

    for date_label in dates:
        m = masks[date_label]
        v = valid_masks[date_label]

        # Full scene
        snow_all = int(((m == 1) & v).sum())
        valid_all = int(v.sum())

        # Common footprint only
        snow_common = int(((m == 1) & common).sum())
        valid_common = int(common.sum())

        result["per_date"][date_label] = {
            "snow_pixels_scene": snow_all,
            "valid_pixels_scene": valid_all,
            "FSCA_scene": snow_all / valid_all if valid_all > 0 else None,
            "SCA_km2_scene": snow_all * pixel_area_m2 / 1e6,
            "snow_pixels_common": snow_common,
            "FSCA_common": snow_common / valid_common if valid_common > 0 else None,
            "SCA_km2_common": snow_common * pixel_area_m2 / 1e6,
        }

    return result
