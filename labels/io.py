"""HydroSnow AI — Label I/O and validation."""
from __future__ import annotations

import geopandas as gpd


VALID_CLASSES = {"snow", "bare", "veg", "water", "shadow", "uncertain"}


def validate_labels(
    labels_path: str,
    blocks_path: str,
    min_train_snow: int = 25,
    min_train_nonsnow: int = 25,
    min_test_snow: int = 15,
    min_test_nonsnow: int = 15,
) -> dict:
    """Validate hand-annotated labels.

    Checks:
      - CRS matches blocks
      - Geometry validity
      - Class names are in VALID_CLASSES
      - Minimum polygon counts per split

    Returns dict with status, counts, warnings.
    """
    labels = gpd.read_file(labels_path)
    blocks = gpd.read_file(blocks_path)

    result = {"valid": True, "exploratory": False, "warnings": [], "counts": {}}

    # CRS check
    if labels.crs != blocks.crs:
        result["warnings"].append(
            f"CRS mismatch: labels={labels.crs}, blocks={blocks.crs}"
        )

    # Geometry validity
    invalid_geom = ~labels.geometry.is_valid
    if invalid_geom.any():
        result["warnings"].append(
            f"{invalid_geom.sum()} invalid geometries found"
        )

    # Class names
    if "class" not in labels.columns:
        result["valid"] = False
        result["warnings"].append("Missing 'class' column")
        return result

    unknown = set(labels["class"].unique()) - VALID_CLASSES
    if unknown:
        result["warnings"].append(f"Unknown classes: {unknown}")

    # Spatial join to assign blocks
    labels_with_blocks = gpd.sjoin(labels, blocks[["block_id", "split", "geometry"]])

    # Count uncertain polygons across the entire dataset (excluded from scoring)
    uncertain_total = int((labels["class"] == "uncertain").sum())
    result["excluded_uncertain_count"] = uncertain_total

    # Count per split and class (excluding 'uncertain' from both snow and non-snow pools)
    for split in ["train", "val", "test"]:
        split_labels = labels_with_blocks[labels_with_blocks["split"] == split]
        snow_count = (split_labels["class"] == "snow").sum()
        nonsnow_count = (
            (split_labels["class"] != "snow") & (split_labels["class"] != "uncertain")
        ).sum()
        uncertain_split = (split_labels["class"] == "uncertain").sum()
        result["counts"][split] = {
            "snow": int(snow_count),
            "nonsnow": int(nonsnow_count),
            "uncertain": int(uncertain_split),
            "total_scored": int(snow_count + nonsnow_count),
            "total_raw": int(len(split_labels)),
        }

    # Check minimums
    train_snow = result["counts"].get("train", {}).get("snow", 0)
    train_nonsnow = result["counts"].get("train", {}).get("nonsnow", 0)
    test_snow = result["counts"].get("test", {}).get("snow", 0)
    test_nonsnow = result["counts"].get("test", {}).get("nonsnow", 0)

    insufficient = False
    if train_snow < min_train_snow:
        result["warnings"].append(
            f"Train snow polygons ({train_snow}) < minimum ({min_train_snow})"
        )
        insufficient = True
    if train_nonsnow < min_train_nonsnow:
        result["warnings"].append(
            f"Train non-snow polygons ({train_nonsnow}) < minimum ({min_train_nonsnow})"
        )
        insufficient = True
    if test_snow < min_test_snow:
        result["warnings"].append(
            f"Test snow polygons ({test_snow}) < minimum ({min_test_snow})"
        )
        insufficient = True
    if test_nonsnow < min_test_nonsnow:
        result["warnings"].append(
            f"Test non-snow polygons ({test_nonsnow}) < minimum ({min_test_nonsnow})"
        )
        insufficient = True

    if insufficient:
        result["exploratory"] = True

    return result
