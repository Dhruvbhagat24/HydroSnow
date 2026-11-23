"""HydroSnow AI — Cluster bootstrap confidence intervals by block."""
from __future__ import annotations

import numpy as np
from evaluation.metrics import compute_metrics


def cluster_bootstrap_ci(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    block_ids: np.ndarray,
    n_resamples: int = 1000,
    confidence: float = 0.95,
    seed: int = 42,
) -> dict:
    """Compute bootstrap CIs by resampling blocks.

    Parameters
    ----------
    y_true, y_pred : 1D arrays
    block_ids : 1D array — block assignment per sample
    n_resamples : int
    confidence : float
    seed : int

    Returns
    -------
    dict with metric name → {mean, ci_low, ci_high}.
    """
    rng = np.random.RandomState(seed)
    unique_blocks = np.unique(block_ids)
    n_blocks = len(unique_blocks)
    alpha = 1 - confidence

    metric_names = ["balanced_accuracy", "f1_snow", "f1_nonsnow", "iou_snow", "iou_nonsnow"]
    boot_results = {m: [] for m in metric_names}

    for _ in range(n_resamples):
        # Resample blocks with replacement
        sampled_blocks = rng.choice(unique_blocks, size=n_blocks, replace=True)
        # Gather all pixels from sampled blocks
        indices = []
        for b in sampled_blocks:
            indices.append(np.where(block_ids == b)[0])
        indices = np.concatenate(indices)

        if len(indices) == 0:
            continue

        yt = y_true[indices]
        yp = y_pred[indices]

        if len(np.unique(yt)) < 2:
            continue  # Skip degenerate samples

        m = compute_metrics(yt, yp)
        boot_results["balanced_accuracy"].append(m["balanced_accuracy"])
        boot_results["f1_snow"].append(m["f1"][1] if len(m["f1"]) > 1 else np.nan)
        boot_results["f1_nonsnow"].append(m["f1"][0])
        boot_results["iou_snow"].append(m["iou"][1] if len(m["iou"]) > 1 else np.nan)
        boot_results["iou_nonsnow"].append(m["iou"][0])

    # Compute CIs
    ci = {}
    for name, vals in boot_results.items():
        vals = np.array(vals)
        vals = vals[~np.isnan(vals)]
        if len(vals) == 0:
            ci[name] = {"mean": np.nan, "ci_low": np.nan, "ci_high": np.nan}
        else:
            ci[name] = {
                "mean": float(np.mean(vals)),
                "ci_low": float(np.percentile(vals, 100 * alpha / 2)),
                "ci_high": float(np.percentile(vals, 100 * (1 - alpha / 2))),
            }

    return ci
