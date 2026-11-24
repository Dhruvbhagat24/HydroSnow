"""HydroSnow AI — Interactive Streamlit Dashboard.

Interactive web visualization for satellite snow-cover mapping and change
analysis in the Upper Beas Basin, Himachal Pradesh.
"""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st
import pandas as pd
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="HydroSnow AI — Himalayan Snow Mapping",
    page_icon="❄️",
    layout="wide",
)

st.title("❄️ HydroSnow AI: Satellite Snow-Cover Mapping Prototype")
st.caption(
    "Independent student prototype inspired by open remote sensing themes. "
    "Upper Beas Basin (Himachal Pradesh, India) — Sentinel-2 L2A & Copernicus DEM GLO-30. "
    "No ISRO endorsement or involvement."
)

# Sidebar
st.sidebar.header("Navigation & Options")
page = st.sidebar.radio(
    "Select Section",
    [
        "Study Area & Elevation",
        "Multi-Spectral Snow Mapping",
        "Observed Snow-Cover Change",
        "Elevation-Band Hypsometry",
        "Model Comparison & ML Rigor",
        "Data Quality & Provenance",
    ],
)

fig_dir = PROJECT_ROOT / "outputs" / "figures"
tbl_dir = PROJECT_ROOT / "outputs" / "tables"

# 1. Study Area
if page == "Study Area & Elevation":
    st.subheader("📍 Study Area: Upper Beas Basin (MGRS Tile: 43SFR, EPSG:32643)")
    col1, col2 = st.columns([2, 1])
    with col1:
        st.image(str(fig_dir / "study_area_map.png"), use_container_width=True)
    with col2:
        st.markdown(
            """
            ### Geographical Context
            - **Basin**: Upper Beas (Himachal Pradesh)
            - **Bounding Box**: `[77.0° E, 32.1° N]` to `[77.6° E, 32.6° N]`
            - **Common Valid Footprint**: **961.0 km²** (2,402,381 pixels @ 20 m)
            - **Elevation Range**: 1,655 m to 6,170 m a.s.l.
            - **Cross-Validation Blocks**: 72 spatial blocks (4,000 m grid)
              - Train: 47 blocks (green)
              - Validation: 10 blocks (gold)
              - Test: 15 blocks (red)
              - 1-pixel buffer gap to prevent spatial autocorrelation leakage
            """
        )

# 2. Multi-Spectral Snow Mapping
elif page == "Multi-Spectral Snow Mapping":
    st.subheader("🛰️ Multi-Spectral Observation & NDSI Baseline")
    date = st.selectbox(
        "Select Satellite Observation Epoch",
        ["2024-01-19 (Mid-Winter)", "2024-03-09 (Post-Storm)", "2024-03-19 (Spring Transition)"],
    )
    date_key = date.split()[0]

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**True Colour RGB (B04-B03-B02) — {date_key}**")
        st.image(str(fig_dir / f"rgb_{date_key}.png"), use_container_width=True)
    with col2:
        st.markdown(f"**False Colour SWIR-NIR-Red (B12-B08-B04) — {date_key}**")
        st.image(str(fig_dir / f"false_colour_{date_key}.png"), use_container_width=True)

    col3, col4 = st.columns(2)
    with col3:
        st.markdown(f"**NDSI Heatmap — {date_key}**")
        st.image(str(fig_dir / f"ndsi_{date_key}.png"), use_container_width=True)
    with col4:
        st.markdown(f"**NDSI Snow Map (thr=0.40) — {date_key}**")
        st.image(str(fig_dir / f"snow_map_{date_key}.png"), use_container_width=True)

    st.markdown("---")
    st.markdown(f"**NDSI Threshold Sensitivity Curve — {date_key}**")
    st.image(str(fig_dir / f"sensitivity_{date_key}.png"), width=700)

# 3. Observed Snow-Cover Change
elif page == "Observed Snow-Cover Change":
    st.subheader("🔄 Observed Snow-Cover Dynamics (Common Footprint: 961.0 km²)")
    st.info(
        "Scientific Honesty Note: Optical satellites observe surface reflectance. Changes in area reflect "
        "'observed snow-cover change', not direct 'snowmelt volume'."
    )
    pair = st.selectbox(
        "Select Temporal Transition Pair",
        [
            "2024-01-19 -> 2024-03-09 (Post-Storm Accumulation)",
            "2024-03-09 -> 2024-03-19 (Spring Transition)",
            "2024-01-19 -> 2024-03-19 (Full Observed Interval)",
        ],
    )
    if "01-19 -> 2024-03-09" in pair:
        img_name = "change_2024-01-19_to_2024-03-09.png"
    elif "03-09 -> 2024-03-19" in pair:
        img_name = "change_2024-03-09_to_2024-03-19.png"
    else:
        img_name = "change_2024-01-19_to_2024-03-19.png"

    col1, col2 = st.columns([2, 1])
    with col1:
        st.image(str(fig_dir / img_name), use_container_width=True)
    with col2:
        st.image(str(fig_dir / "sca_by_date.png"), use_container_width=True)

    with open(tbl_dir / "change_summary.json") as f:
        change_json = json.load(f)
    st.markdown("### Transition Statistics Table")
    st.json(change_json)

# 4. Elevation-Band Hypsometry
elif page == "Elevation-Band Hypsometry":
    st.subheader("⛰️ Cryospheric Hypsometry (Copernicus DEM 30m / 500m Bands)")
    col1, col2 = st.columns([2, 1])
    with col1:
        st.image(str(fig_dir / "elevation_band_fsca.png"), use_container_width=True)
    with col2:
        elev_df = pd.read_csv(tbl_dir / "elevation_band_sca.csv")
        pvt = elev_df.pivot(index="elev_min", columns="date", values="FSCA")
        st.markdown("### FSCA per 500 m Elevation Band")
        st.dataframe(pvt.style.format("{:.1%}"))

# 5. Model Comparison
elif page == "Model Comparison & ML Rigor":
    st.subheader("🤖 Method Comparison & Algorithmic Evaluation")

    gt_metrics_path = tbl_dir / "comparison_metrics_ground_truth.csv"
    if gt_metrics_path.exists():
        st.success(
            "Primary ML Result: Evaluated against 108 manually digitized reference polygons (54 snow, 54 non-snow) "
            "across 1,443 spatially held-out test pixels with 1,000 cluster bootstrap resamples. "
            "NDSI layers were strictly hidden during annotation."
        )

        st.markdown("### Reference-Based Test Set Performance (1,443 Held-Out Pixels across 5 Blocks)")
        comp_df = pd.read_csv(gt_metrics_path)
        st.dataframe(comp_df, use_container_width=True)

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Reference Polygons", "108 (54 Snow / 54 Non-Snow)")
        m2.metric("Train Set", "55 Polygons (2,137 px; 6 blocks)")
        m3.metric("Validation Set", "20 Polygons (812 px; 2 blocks)")
        m4.metric("Test Set", "33 Polygons (1,443 px; 5 blocks)")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Confusion Matrices (Held-Out Test Set)**")
            st.image(str(fig_dir / "confusion_matrices_ground_truth.png"), use_container_width=True)
        with col2:
            st.markdown("**Permutation Feature Importance (RF Full)**")
            st.image(str(fig_dir / "feature_importance_ground_truth.png"), use_container_width=True)

        st.markdown("### Basin-Wide Random Forest Snow Map (2024-01-19)")
        st.image(str(fig_dir / "rf_snow_map_ground_truth_2024-01-19.png"), use_container_width=True)

        st.markdown(
            """
            ### Key Scientific Findings:
            1. **Comparable Performance (No Convincing Evidence of RF Superiority)**:
               - Fixed NDSI (0.40): Balanced Accuracy = **0.998** [95% CI: 0.994, 1.000], FP = 3, FN = 0.
               - RF Full (Bands+Indices): Balanced Accuracy = **0.999** [95% CI: 0.996, 1.000], FP = 2, FN = 0.
               - Across 1,443 test pixels, the two models differ by only **1 false positive pixel**. Overlapping bootstrap CIs provide no convincing evidence of RF superiority over NDSI.
            2. **Threshold Tuning Degradation**:
               - Tuning NDSI on validation blocks selected $\\tau = 0.25$, which increased test set false positives from 3 to 9 (Precision dropped from 0.996 to 0.988) without improving recall (already 1.000).
            3. **Raw Bands Ablation**:
               - Random Forest trained solely on raw bands (B02-B12) without pre-calculated indices achieved identical performance (FP = 2, FN = 0), suggesting raw spectral features were sufficient for the selected samples without manual index engineering.
            4. **Cautious Interpretation of Bootstrap CIs**:
               - Because evaluated test pixels originate from only 5 spatial blocks, cluster bootstrapping across these 5 clusters does not create additional independent geographical observations; confidence intervals should therefore be interpreted cautiously.
            """
        )

        with st.expander("🔬 View Preliminary Algorithmic Imitation Experiment (Pseudo-Labels)"):
            st.warning(
                "This preliminary experiment evaluated models against 6,000 pseudo-labeled test pixels generated "
                "by the NDSI rule itself. Permutation of NDSI dropped balanced accuracy by 0.4991 (to chance level 0.50). "
                "This demonstrated algorithmic rule imitation, not independent truth."
            )
            pseudo_df = pd.read_csv(tbl_dir / "comparison_metrics.csv")
            st.dataframe(pseudo_df, use_container_width=True)
            pcol1, pcol2 = st.columns(2)
            with pcol1:
                st.image(str(fig_dir / "confusion_matrices.png"), use_container_width=True)
            with pcol2:
                st.image(str(fig_dir / "feature_importance.png"), use_container_width=True)
    else:
        st.warning(
            "Scientific Validity Notice: RF models were trained and evaluated on pseudo-labels (NDSI-derived) "
            "under spatial-block GroupKFold and are classified as [EXPLORATORY]."
        )
        comp_df = pd.read_csv(tbl_dir / "comparison_metrics.csv")
        st.dataframe(comp_df)
        st.image(str(fig_dir / "confusion_matrices.png"), use_container_width=True)

    st.markdown("### Spatial Detail Comparison (Transition Zone)")
    st.image(str(fig_dir / "reference_vs_predictions.png"), use_container_width=True)

    with st.expander("⚠️ Scientific Limitations & Caveats"):
        st.markdown(
            """
            - **Same-Image Photointerpretation**: Reference labels were digitized from Sentinel-2 false/true colour composites rather than in-situ snow depth sensors or high-resolution airborne lidar.
            - **Reference Sample Size**: 108 polygons (4,392 total pixels across 13 blocks). Test partition (5 blocks, 1,443 pixels) lacks open water bodies and dense forest classes.
            - **Spatial Autocorrelation**: Contiguous polygon pixels exhibit spatial autocorrelation, contributing to high metric values (>0.99).
            - **Class Imbalance in Training**: Training partition contains 1,814 snow pixels vs 323 non-snow pixels (~5.6:1 ratio).
            - **Cautious Interpretation of Bootstrap CIs**: Evaluated test pixels originate from 5 spatial blocks; cluster bootstrapping 1,000 times resamples among 5 geographical clusters and does not create new geographical observations. CIs must be interpreted cautiously.
            - **Geographic Scope**: Validated specifically for the Upper Beas Basin during winter/spring 2024.
            """
        )

# 6. Provenance
elif page == "Data Quality & Provenance":
    st.subheader("🛡️ Provenance & Audit Metadata")
    st.image(str(fig_dir / "data_quality_uncertainty.png"), use_container_width=True)
    with open(PROJECT_ROOT / "outputs" / "provenance" / "provenance.json") as f:
        prov = json.load(f)
    st.json(prov)
