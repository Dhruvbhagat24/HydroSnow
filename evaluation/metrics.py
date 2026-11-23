"""HydroSnow AI — Evaluation metrics."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    confusion_matrix,
    precision_recall_fscore_support,
    balanced_accuracy_score,
)


def compute_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    labels: list[int] | None = None,
) -> dict:
    """Compute classification metrics.

    Returns confusion matrix, precision, recall, F1, IoU, balanced accuracy.
    """
    if labels is None:
        labels = [0, 1]  # non-snow, snow

    cm = confusion_matrix(y_true, y_pred, labels=labels)
    prec, rec, f1, sup = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=0
    )
    bal_acc = balanced_accuracy_score(y_true, y_pred)

    # IoU per class
    iou = []
    for i in range(len(labels)):
        tp = cm[i, i]
        fp = cm[:, i].sum() - tp
        fn = cm[i, :].sum() - tp
        iou_val = tp / (tp + fp + fn) if (tp + fp + fn) > 0 else 0.0
        iou.append(iou_val)

    return {
        "confusion_matrix": cm.tolist(),
        "precision": prec.tolist(),
        "recall": rec.tolist(),
        "f1": f1.tolist(),
        "iou": iou,
        "balanced_accuracy": float(bal_acc),
        "support": sup.tolist() if sup is not None else [],
        "labels": labels,
    }
