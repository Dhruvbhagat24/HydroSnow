"""HydroSnow AI — Random Forest training."""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold, cross_val_score


def fit(
    X: np.ndarray,
    y: np.ndarray,
    groups: np.ndarray,
    n_estimators: int = 200,
    max_depth: int | None = None,
    class_weight: str = "balanced_subsample",
    random_state: int = 42,
    cv_folds: int = 5,
) -> tuple[RandomForestClassifier, dict]:
    """Train a Random Forest with GroupKFold cross-validation.

    Parameters
    ----------
    X : (n_samples, n_features) array
    y : (n_samples,) array — class labels
    groups : (n_samples,) array — block IDs for GroupKFold
    Returns (model, cv_results).
    """
    clf = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        class_weight=class_weight,
        random_state=random_state,
        n_jobs=-1,
    )

    # Cross-validation
    n_unique_groups = len(np.unique(groups))
    actual_folds = min(cv_folds, n_unique_groups)
    if actual_folds < 2:
        # Not enough groups for CV — just fit
        clf.fit(X, y)
        return clf, {"cv_scores": [], "cv_mean": np.nan, "cv_std": np.nan, "n_folds": 0}

    gkf = GroupKFold(n_splits=actual_folds)
    scores = cross_val_score(clf, X, y, groups=groups, cv=gkf, scoring="balanced_accuracy")

    # Fit on all data
    clf.fit(X, y)

    return clf, {
        "cv_scores": scores.tolist(),
        "cv_mean": float(scores.mean()),
        "cv_std": float(scores.std()),
        "n_folds": actual_folds,
    }
