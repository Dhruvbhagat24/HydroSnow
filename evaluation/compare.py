"""HydroSnow AI — Compare methods (NDSI baseline vs RF)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from evaluation.metrics import compute_metrics
from evaluation.bootstrap import cluster_bootstrap_ci


def evaluate(
    methods: dict[str, np.ndarray],
    y_true: np.ndarray,
    valid_mask: np.ndarray,
    block_ids: np.ndarray,
    n_bootstrap: int = 1000,
    seed: int = 42,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Evaluate multiple methods against the same test labels.

    Parameters
    ----------
    methods : dict
        Method name → 2D prediction array (uint8: 0/1/255).
    y_true : 1D array of test pixel labels
    valid_mask : 2D bool array (same test pixels for all methods)
    block_ids : 1D array of block IDs for test pixels
    n_bootstrap : int
    seed : int
    output_dir : Path, optional

    Returns
    -------
    dict of method → {metrics, bootstrap_ci}
    """
    results = {}

    for method_name, pred_map in methods.items():
        # Extract test predictions at valid positions
        y_pred = pred_map[valid_mask]

        # Drop any remaining invalid
        ok = (y_pred != 255) & ~np.isnan(y_true.astype(float))
        yt = y_true[ok]
        yp = y_pred[ok]
        bi = block_ids[ok]

        metrics = compute_metrics(yt, yp)
        ci = cluster_bootstrap_ci(yt, yp, bi, n_bootstrap, seed=seed)

        results[method_name] = {
            "metrics": metrics,
            "bootstrap_ci": ci,
            "n_test_pixels": int(ok.sum()),
        }

    if output_dir:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        with open(output_dir / "comparison_results.json", "w") as f:
            json.dump(results, f, indent=2, default=str)

    return results
