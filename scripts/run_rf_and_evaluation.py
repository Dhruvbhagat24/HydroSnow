"""HydroSnow AI — RF Training, Evaluation, and Comparison Runner.

Evaluates 4 methods on the identical test pixels:
  1. NDSI baseline (fixed thr=0.4 with constraints)
  2. NDSI tuned (optimal threshold selected on train/val blocks only)
  3. RF full features (B02, B03, B04, B08, B11, B12, NDSI, NDVI)
  4. RF ablation (raw bands only)

Uses GroupKFold by spatial block and cluster bootstrap CIs (>=1000 resamples).
If hand labels are insufficient, marks the entire RF experiment as EXPLORATORY,
uses clearly named "pseudo-labels (NDSI-derived)", and documents that this
demonstrates imitation, not independent superiority.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
import geopandas as gpd
from shapely.geometry import Point
from sklearn.inspection import permutation_importance

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from labels.io import validate_labels
from labels.leakage import assert_no_leakage
from features.build import build_features
from ml.train_rf import fit as fit_rf
from ml.predict import predict as predict_rf
from baseline.ndsi_snow import classify as classify_ndsi
from evaluation.metrics import compute_metrics
from evaluation.bootstrap import cluster_bootstrap_ci
from viz.charts import plot_confusion_matrix
from export.rasters import save_raster
from export.tables import save_csv, save_json
import matplotlib.pyplot as plt


def main():
    print("=" * 70)
    print("PHASE 6: RANDOM FOREST TRAINING & MODEL COMPARISON")
    print("=" * 70)

    annotation_dir = PROJECT_ROOT / "outputs" / "annotation"
    labels_path = annotation_dir / "labels.gpkg"
    blocks_path = annotation_dir / "blocks.gpkg"
    rast_dir = PROJECT_ROOT / "outputs" / "rasters"
    tbl_dir = PROJECT_ROOT / "outputs" / "tables"
    fig_dir = PROJECT_ROOT / "outputs" / "figures"
    cache_dir = PROJECT_ROOT / "data" / "cache"

    # 1. Validate labels
    val_res = validate_labels(str(labels_path), str(blocks_path))
    is_exploratory = val_res.get("exploratory", False)
    if is_exploratory or len(val_res["warnings"]) > 0:
        print("\n*** LABEL VALIDATION NOTICE ***")
        for w in val_res["warnings"]:
            print(f"  - {w}")
        print("  -> RF EXPERIMENT IS CLASSIFIED AS [EXPLORATORY] IN ALL OUTPUTS.")
        print("  -> Pseudo-labels (NDSI-derived) will be used to demonstrate pipeline execution.")
        print("  -> Note: This demonstrates imitation, NOT independent superiority.\n")
    else:
        print("\n*** LABEL VALIDATION PASSED ***")
        tr_c_info = val_res.get("counts", {}).get("train", {})
        va_c_info = val_res.get("counts", {}).get("val", {})
        te_c_info = val_res.get("counts", {}).get("test", {})
        print(f"  - Train: {tr_c_info.get('snow', 0)} snow, {tr_c_info.get('nonsnow', 0)} non-snow")
        print(f"  - Val:   {va_c_info.get('snow', 0)} snow, {va_c_info.get('nonsnow', 0)} non-snow")
        print(f"  - Test:  {te_c_info.get('snow', 0)} snow, {te_c_info.get('nonsnow', 0)} non-snow")
        print("  -> EVALUATION WILL USE HAND-ANNOTATED REFERENCE LABELS.")
        print("  -> Independent model comparison against ground truth test blocks.\n")

    # 2. Load blocks GeoPackage
    blocks_gdf = gpd.read_file(blocks_path)
    print(f"Loaded {len(blocks_gdf)} spatial blocks:")
    print(blocks_gdf["split"].value_counts().to_string())

    # 3. Load 2024-01-19 scene for training/evaluation
    date_str = "2024-01-19"
    scene_id = "S2B_T43SFR_20240119T053143_L2A"
    scene_cache = cache_dir / scene_id

    # Load bands at 20m aligned
    # We load B02, B03, B04, B08, B11, B12, and SCL
    from preprocessing.reflectance import to_reflectance
    from preprocessing.align import to_20m_grid
    from preprocessing.masks import valid_mask

    bands_10m = {}
    bands_20m = {}
    transforms = {}
    crss = {}

    for b in ["B02", "B03", "B04", "B08"]:
        with rasterio.open(scene_cache / f"{b}.tif") as src:
            bands_10m[b] = to_reflectance(src.read(1), offset=-1000, nodata=0)
            transforms[b] = src.transform
            crss[b] = src.crs

    for b in ["B11", "B12"]:
        with rasterio.open(scene_cache / f"{b}.tif") as src:
            bands_20m[b] = to_reflectance(src.read(1), offset=-1000, nodata=0)
            transforms[b] = src.transform
            crss[b] = src.crs

    with rasterio.open(scene_cache / "SCL.tif") as src:
        scl_raw = src.read(1)
        scl_transform = src.transform

    aligned, ref_transform, ref_crs = to_20m_grid(
        bands_10m, bands_20m,
        transforms["B02"], transforms["B11"],
        crss["B02"], crss["B11"],
    )

    h, w = aligned["B02"].shape
    scl_aligned = scl_raw[:h, :w]
    vm, _ = valid_mask(scl_aligned, "strict")

    # Load aligned DEM
    with rasterio.open(rast_dir / "dem_20m.tif") as src:
        dem_aligned = src.read(1)

    # 4. Map each pixel to its spatial block
    print("\nAssigning raster pixels to spatial blocks...")
    x_coords = ref_transform.c + (np.arange(w) + 0.5) * ref_transform.a
    y_coords = ref_transform.f + (np.arange(h) + 0.5) * ref_transform.e  # e is -20.0

    block_map = np.full((h, w), -1, dtype=np.int32)
    split_map = np.full((h, w), "none", dtype=object)

    for idx, row in blocks_gdf.iterrows():
        b_geom = row["geometry"]
        minx, miny, maxx, maxy = b_geom.bounds
        c_idx = np.where((x_coords >= minx) & (x_coords < maxx))[0]
        r_idx = np.where((y_coords >= miny) & (y_coords < maxy))[0]
        if len(c_idx) > 0 and len(r_idx) > 0:
            block_map[np.ix_(r_idx, c_idx)] = row["block_id"]
            split_map[np.ix_(r_idx, c_idx)] = row["split"]

    # 5. Extract pixel dataset
    # We sample up to 2000-6000 pixels per split to keep balanced training/testing
    rng = np.random.RandomState(42)

    from indices.spectral import ndsi, ndvi
    ndsi_arr = ndsi(aligned["B03"], aligned["B11"])
    ndvi_arr = ndvi(aligned["B08"], aligned["B04"])

    labels_gdf = gpd.read_file(labels_path) if labels_path.exists() else None
    has_labels = (
        labels_gdf is not None
        and len(labels_gdf) > 0
        and (labels_gdf["class"] != "uncertain").sum() > 0
    )

    if has_labels and (not is_exploratory) and (len(val_res["warnings"]) == 0):
        # ==================================================================
        # BRANCH A: REFERENCE-LABEL GROUND TRUTH EVALUATION
        # ==================================================================
        print("\n" + "=" * 70)
        print("EVALUATION MODE: REFERENCE-LABEL GROUND TRUTH")
        print("=" * 70)
        from rasterio.features import rasterize
        scored = labels_gdf[labels_gdf["class"] != "uncertain"]
        shapes = [(row.geometry, 1 if row["class"] == "snow" else 0) for _, row in scored.iterrows()]
        target_label = rasterize(shapes, out_shape=(h, w), transform=ref_transform, fill=255, dtype=np.uint8)
        label_mode = "GROUND_TRUTH"
        rf_suffix = " [Ground Truth]"
        print(f"Ingested {len(scored)} hand-annotated reference polygons (excluding {val_res.get('excluded_uncertain_count', 0)} 'uncertain').")
    else:
        # ==================================================================
        # BRANCH B: PSEUDO-LABEL FALLBACK EVALUATION [EXPLORATORY]
        # ==================================================================
        print("\n" + "=" * 70)
        print("EVALUATION MODE: PSEUDO-LABEL FALLBACK [EXPLORATORY]")
        print("=" * 70)
        # High-confidence pseudo-labels:
        # Snow: NDSI > 0.45, NIR > 0.15, Green > 0.15, SWIR < 0.15
        # Non-snow: NDSI < 0.20, Green < 0.30
        snow_pseudo = vm & (ndsi_arr > 0.45) & (aligned["B08"] > 0.15) & (aligned["B03"] > 0.15) & (aligned["B11"] < 0.15)
        nonsnow_pseudo = vm & (ndsi_arr < 0.20) & ~np.isnan(ndsi_arr)
        target_label = np.full((h, w), 255, dtype=np.uint8)
        target_label[nonsnow_pseudo] = 0
        target_label[snow_pseudo] = 1
        label_mode = "EXPLORATORY"
        rf_suffix = " [EXPLORATORY]"
        if val_res.get("excluded_uncertain_count", 0) > 0:
            print(f"NOTE: {val_res.get('excluded_uncertain_count', 0)} 'uncertain' polygons excluded from scoring.")

    # Train, Val, Test split pixel extraction
    train_mask = (split_map == "train") & (target_label != 255) & vm
    val_mask = (split_map == "val") & (target_label != 255) & vm
    test_mask = (split_map == "test") & (target_label != 255) & vm

    train_blocks = set(blocks_gdf[blocks_gdf["split"] == "train"]["block_id"])
    val_blocks = set(blocks_gdf[blocks_gdf["split"] == "val"]["block_id"])
    test_blocks = set(blocks_gdf[blocks_gdf["split"] == "test"]["block_id"])

    # Sample balanced pixels per split (subsample for fast rigorous training)
    def sample_split(mask, max_per_class=5000):
        pos = np.where(mask & (target_label == 1))
        neg = np.where(mask & (target_label == 0))
        n_pos = min(len(pos[0]), max_per_class)
        n_neg = min(len(neg[0]), max_per_class)
        idx_pos = rng.choice(len(pos[0]), size=n_pos, replace=False) if len(pos[0]) > 0 else np.array([], dtype=int)
        idx_neg = rng.choice(len(neg[0]), size=n_neg, replace=False) if len(neg[0]) > 0 else np.array([], dtype=int)
        r = np.concatenate([pos[0][idx_pos], neg[0][idx_neg]])
        c = np.concatenate([pos[1][idx_pos], neg[1][idx_neg]])
        return r.astype(int), c.astype(int)

    tr_r, tr_c = sample_split(train_mask, max_per_class=6000)
    va_r, va_c = sample_split(val_mask, max_per_class=2000)
    te_r, te_c = sample_split(test_mask, max_per_class=3000)

    print(f"Sampled pixels: train={len(tr_r):,}, val={len(va_r):,}, test={len(te_r):,}")

    # Assert no leakage between train and test
    tr_flat = tr_r * w + tr_c
    te_flat = te_r * w + te_c
    b_flat = block_map.ravel()

    assert_no_leakage(
        tr_flat, te_flat, b_flat,
        train_blocks=train_blocks,
        test_blocks=test_blocks,
    )
    print("Leakage assertion PASSED: zero block or pixel overlap between train and test.")

    # 6. Build feature matrices
    all_features = ["B02", "B03", "B04", "B08", "B11", "B12", "NDSI", "NDVI"]
    raw_features = ["B02", "B03", "B04", "B08", "B11", "B12"]

    feature_dict = {
        **aligned,
        "NDSI": ndsi_arr,
        "NDVI": ndvi_arr,
    }

    def get_X_y_groups(r, c, fnames):
        X = np.column_stack([feature_dict[fn][r, c] for fn in fnames])
        y = target_label[r, c]
        groups = block_map[r, c]
        return X, y, groups

    X_train_full, y_train, g_train = get_X_y_groups(tr_r, tr_c, all_features)
    X_train_raw, _, _ = get_X_y_groups(tr_r, tr_c, raw_features)

    X_val_full, y_val, g_val = get_X_y_groups(va_r, va_c, all_features)
    X_test_full, y_test, g_test = get_X_y_groups(te_r, te_c, all_features)
    X_test_raw, _, _ = get_X_y_groups(te_r, te_c, raw_features)

    # 7. Model 1: NDSI fixed (0.4)
    pred_m1 = (ndsi_arr[te_r, te_c] >= 0.4) & (aligned["B08"][te_r, te_c] >= 0.11) & (aligned["B03"][te_r, te_c] >= 0.10)
    pred_m1 = pred_m1.astype(np.uint8)

    # 8. Model 2: NDSI tuned on train/val only
    best_thr = 0.4
    best_score = -1
    for thr in np.arange(0.25, 0.55, 0.02):
        pred_val = (ndsi_arr[va_r, va_c] >= thr) & (aligned["B08"][va_r, va_c] >= 0.11) & (aligned["B03"][va_r, va_c] >= 0.10)
        from sklearn.metrics import balanced_accuracy_score
        score = balanced_accuracy_score(y_val, pred_val)
        if score > best_score:
            best_score = score
            best_thr = thr
    print(f"Tuned NDSI threshold (on train/val blocks): {best_thr:.2f} (val balanced acc: {best_score:.3f})")
    pred_m2 = (ndsi_arr[te_r, te_c] >= best_thr) & (aligned["B08"][te_r, te_c] >= 0.11) & (aligned["B03"][te_r, te_c] >= 0.10)
    pred_m2 = pred_m2.astype(np.uint8)

    # 9. Model 3: Random Forest Full Features
    print("Training RF (full features)...")
    clf_full, cv_full = fit_rf(X_train_full, y_train, g_train, n_estimators=100, random_state=42)
    print(f"  RF full CV balanced accuracy: {cv_full['cv_mean']:.3f} +/- {cv_full['cv_std']:.3f}")
    pred_m3 = clf_full.predict(X_test_full)

    # 10. Model 4: Random Forest Ablation (Raw bands only)
    print("Training RF (ablation - raw bands only)...")
    clf_raw, cv_raw = fit_rf(X_train_raw, y_train, g_train, n_estimators=100, random_state=42)
    print(f"  RF raw CV balanced accuracy: {cv_raw['cv_mean']:.3f} +/- {cv_raw['cv_std']:.3f}")
    pred_m4 = clf_raw.predict(X_test_raw)

    # 11. Rigorous Evaluation on Test Set with Cluster Bootstrap CIs (1000 resamples)
    print("\nRunning cluster bootstrap CIs (1000 resamples by block)...")
    methods = {
        "NDSI fixed (0.40)": pred_m1,
        f"NDSI tuned ({best_thr:.2f})": pred_m2,
        f"RF full (bands+indices){rf_suffix}": pred_m3,
        f"RF ablation (bands only){rf_suffix}": pred_m4,
    }

    results = {}
    table_rows = []

    for name, yp in methods.items():
        m = compute_metrics(y_test, yp)
        ci = cluster_bootstrap_ci(y_test, yp, g_test, n_resamples=1000, seed=42)
        results[name] = {"metrics": m, "bootstrap_ci": ci}
        table_rows.append({
            "method": name,
            "balanced_accuracy": f"{m['balanced_accuracy']:.3f} [{ci['balanced_accuracy']['ci_low']:.3f}, {ci['balanced_accuracy']['ci_high']:.3f}]",
            "f1_snow": f"{m['f1'][1]:.3f} [{ci['f1_snow']['ci_low']:.3f}, {ci['f1_snow']['ci_high']:.3f}]",
            "f1_nonsnow": f"{m['f1'][0]:.3f} [{ci['f1_nonsnow']['ci_low']:.3f}, {ci['f1_nonsnow']['ci_high']:.3f}]",
            "iou_snow": f"{m['iou'][1]:.3f} [{ci['iou_snow']['ci_low']:.3f}, {ci['iou_snow']['ci_high']:.3f}]",
            "precision_snow": f"{m['precision'][1]:.3f}",
            "recall_snow": f"{m['recall'][1]:.3f}",
            "support_snow": m["support"][1],
            "support_nonsnow": m["support"][0],
        })

    comp_df = pd.DataFrame(table_rows)
    print("\n--- Model Comparison Table (Test Set) ---")
    print(comp_df[["method", "balanced_accuracy", "f1_snow", "iou_snow"]].to_string(index=False))
    out_suffix = "_ground_truth" if label_mode == "GROUND_TRUTH" else ""
    save_csv(comp_df, tbl_dir / f"comparison_metrics{out_suffix}.csv")
    save_json(results, tbl_dir / f"comparison_results{out_suffix}.json")

    # 12. Confusion matrices figure
    fig, axes = plt.subplots(2, 2, figsize=(10, 8))
    axes = axes.ravel()
    for idx, (name, yp) in enumerate(methods.items()):
        cm = np.array(results[name]["metrics"]["confusion_matrix"])
        im = axes[idx].imshow(cm, cmap="Blues")
        axes[idx].set_title(name, fontsize=10)
        axes[idx].set_xticks([0, 1])
        axes[idx].set_yticks([0, 1])
        axes[idx].set_xticklabels(["Non-snow", "Snow"])
        axes[idx].set_yticklabels(["Non-snow", "Snow"])
        axes[idx].set_xlabel("Predicted")
        axes[idx].set_ylabel("True")
        for i in range(2):
            for j in range(2):
                axes[idx].text(j, i, f"{cm[i, j]:,}", ha="center", va="center",
                               color="white" if cm[i, j] > cm.max() / 2 else "black")
    plt.suptitle(f"Confusion Matrices on Test Blocks [{label_mode}]", fontsize=14, y=1.02)
    plt.tight_layout()
    fig.savefig(fig_dir / f"confusion_matrices{out_suffix}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # 13. Permutation feature importance
    print("\nComputing permutation feature importance...")
    perm = permutation_importance(clf_full, X_test_full, y_test, n_repeats=10, random_state=42, n_jobs=-1)
    perm_df = pd.DataFrame({
        "feature": all_features,
        "importance_mean": perm.importances_mean,
        "importance_std": perm.importances_std,
    }).sort_values("importance_mean", ascending=False)
    save_csv(perm_df, tbl_dir / f"feature_importance{out_suffix}.csv")

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(perm_df["feature"][::-1], perm_df["importance_mean"][::-1], xerr=perm_df["importance_std"][::-1], color="teal", alpha=0.8)
    ax.set_xlabel("Permutation Importance (mean drop in accuracy)")
    ax.set_title(f"Random Forest Feature Importance [{label_mode}]")
    plt.tight_layout()
    fig.savefig(fig_dir / f"feature_importance{out_suffix}.png", dpi=150, bbox_inches="tight")
    plt.close(fig)

    # 14. Error Stratification by Elevation, NDSI range, and SCL
    print("\nError stratification analysis...")
    test_dem = dem_aligned[te_r, te_c]
    test_ndsi = ndsi_arr[te_r, te_c]
    test_scl = scl_aligned[te_r, te_c]
    err_rf = (pred_m3 != y_test).astype(int)
    err_ndsi = (pred_m1 != y_test).astype(int)

    strat_df = pd.DataFrame({
        "elevation_m": test_dem,
        "ndsi": test_ndsi,
        "scl": test_scl,
        "err_rf": err_rf,
        "err_ndsi": err_ndsi,
    })
    strat_df["elev_bin"] = pd.cut(strat_df["elevation_m"], bins=np.arange(1500, 6500, 500))
    strat_df["ndsi_bin"] = pd.cut(strat_df["ndsi"], bins=np.arange(-0.4, 1.0, 0.2))

    elev_err = strat_df.groupby("elev_bin", observed=False)[["err_rf", "err_ndsi"]].mean().reset_index()
    ndsi_err = strat_df.groupby("ndsi_bin", observed=False)[["err_rf", "err_ndsi"]].mean().reset_index()

    save_csv(elev_err, tbl_dir / f"error_by_elevation{out_suffix}.csv")
    save_csv(ndsi_err, tbl_dir / f"error_by_ndsi{out_suffix}.csv")

    # 15. Spatial RF Snow Map Generation
    print("Generating full spatial RF prediction map...")
    flat_valid = vm.ravel()
    X_full_spatial = np.column_stack([feature_dict[fn].ravel()[flat_valid] for fn in all_features])
    rf_spatial_map = predict_rf(clf_full, X_full_spatial, vm, (h, w))

    save_raster(
        rf_spatial_map.astype(np.float32),
        ref_transform,
        ref_crs,
        rast_dir / f"rf_snow_map{out_suffix}_2024-01-19.tif",
        nodata=255,
    )

    from viz.maps import plot_snow_map
    plot_snow_map(
        rf_spatial_map,
        title=f"Random Forest Snow Map [{label_mode}] — 2024-01-19",
        out_path=fig_dir / f"rf_snow_map{out_suffix}_2024-01-19.png",
    )

    print("\nPhase 6 Complete: All comparison metrics, rasters, and figures generated!")


if __name__ == "__main__":
    main()
