"""HydroSnow AI — Leakage prevention between train/test spatial blocks."""
from __future__ import annotations

import numpy as np


def assert_no_leakage(
    train_idx: np.ndarray,
    test_idx: np.ndarray,
    block_ids: np.ndarray,
    train_blocks: set,
    test_blocks: set,
    buffer_blocks: set | None = None,
) -> None:
    """Assert that train and test pixels do not share blocks or violate buffers.

    Parameters
    ----------
    train_idx : array of int
        Pixel indices used for training.
    test_idx : array of int
        Pixel indices used for testing.
    block_ids : array of int
        Block assignment per pixel (same length as the raster flattened).
    train_blocks, test_blocks : set of int
        Block IDs assigned to each split.
    buffer_blocks : set of int, optional
        Block IDs in the buffer zone (not used for either split).

    Raises
    ------
    AssertionError if leakage is detected.
    """
    # No block overlap
    shared_blocks = train_blocks & test_blocks
    if shared_blocks:
        raise AssertionError(
            f"Block leakage: blocks {shared_blocks} appear in both train and test"
        )

    # Buffer block violation
    if buffer_blocks:
        train_in_buffer = train_blocks & buffer_blocks
        test_in_buffer = test_blocks & buffer_blocks
        if train_in_buffer:
            raise AssertionError(
                f"Buffer leakage: train uses buffer blocks {train_in_buffer}"
            )
        if test_in_buffer:
            raise AssertionError(
                f"Buffer leakage: test uses buffer blocks {test_in_buffer}"
            )

    # No pixel overlap
    train_set = set(train_idx.tolist())
    test_set = set(test_idx.tolist())
    overlap = train_set & test_set
    if overlap:
        raise AssertionError(
            f"Pixel leakage: {len(overlap)} pixels in both train and test"
        )

    # Verify block assignments
    train_pixel_blocks = set(block_ids[train_idx].tolist())
    test_pixel_blocks = set(block_ids[test_idx].tolist())
    block_overlap = train_pixel_blocks & test_pixel_blocks
    if block_overlap:
        raise AssertionError(
            f"Block assignment leakage: pixels from blocks {block_overlap} "
            "appear in both train and test"
        )
