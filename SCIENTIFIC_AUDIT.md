# HydroSnow AI: Scientific Audit & Integrity Verification

**Project**: HydroSnow AI (Independent Academic Research Prototype)  
**Date of Audit**: November 2026  
**Auditor**: Automated Research Verification Engine & Technical Peer Review  
**Subject**: Radiometric accuracy, spatial rigor, classification integrity, and machine learning validity.

---

## 1. Project Framing, Disclaimer & Ethical Disclosure

| Check Item | Requirement | Verification Status | Evidence / Notes |
|---|---|---|---|
| **Institutional Affiliation** | Zero claim of ISRO endorsement, sponsorship, or involvement | **PASSED** | Explicit disclaimer in `report.md`, `STATUS.md`, `FINAL_RESULTS.md`, `README.md`, and `app.py`. Framed strictly as an independent student prototype inspired by open remote sensing themes. |
| **Reproducibility** | Full open-source code and data access without proprietary paywalls | **PASSED** | Public AWS STAC endpoints (`AWS_NO_SIGN_REQUEST=YES`), open-source libraries (`rasterio`, `geopandas`, `scikit-learn`), and automated test suite. |

---

## 2. Radiometric Calibration & Processing Baseline Audit

| Check Item | Requirement | Verification Status | Evidence / Notes |
|---|---|---|---|
| **Processing Baseline** | Identify Sentinel-2 baseline version and associated digital offsets | **PASSED** | All three scenes are ESA Processing Baseline `05.10`. |
| **Digital Offset Handling** | Apply $-1000 \text{ DN}$ offset prior to reflectance division | **PASSED** | Implemented as $\rho = (DN - 1000) / 10000$. Verified in `src/hydrosnow/preprocessing/reflectance.py` and unit test `test_reflectance_offset_logic`. |
| **Physical Impact Proof** | Prove that missing offset causes misclassification | **PASSED** | Thin snow with $\rho_{\text{Green}}=0.30, \rho_{\text{SWIR}}=0.10$ yields $\text{NDSI}=0.50$ (snow). Without offset, reflectances become $0.40, 0.20 \rightarrow \text{NDSI}=0.33$ (misclassified as non-snow). Verified mathematically and documented in report. |
| **Physical Value Bounds** | Assert realistic surface reflectance range | **PASSED** | $>96.3\%$ of valid pixels lie within $[-0.05, 1.20]$. Unit test `test_reflectance_physical_range` passes. |

---

## 3. Spatial Co-Registration & Metric Grid Alignment Audit

| Check Item | Requirement | Verification Status | Evidence / Notes |
|---|---|---|---|
| **CRS & Projection** | Equidistant metric projection suitable for area calculation | **PASSED** | EPSG:32643 (UTM Zone 43N). |
| **Pixel Resolution** | Consistent spatial resolution across all multi-spectral bands | **PASSED** | Exact $20.0 \text{ m} \times 20.0 \text{ m}$ pixel resolution ($400.0 \text{ m}²$ pixel area). |
| **Downsampling Method** | Conservative aggregation of 10 m bands (B02, B03, B04, B08) | **PASSED** | $2 \times 2$ block-averaging preserves radiometric energy flux. Verified in `test_downsample_2x_mean`. |
| **Grid Dimensions** | Co-registered array shape across all dates and DEM | **PASSED** | All processed rasters share identical shape $(2,336 \times 1,054)$ and exact affine transform. |

---

## 4. Multi-Temporal Footprint & Cloud Masking Audit

| Check Item | Requirement | Verification Status | Evidence / Notes |
|---|---|---|---|
| **Footprint Consistency** | Inter-date comparisons evaluated on common valid footprint | **PASSED** | Mutual valid intersection across all 3 dates is $2,402,381 \text{ pixels}$ ($960.95 \text{ km}²$). Eliminates dynamic edge artifacts. |
| **Strict Cloud Masking** | Exclude cloud and cloud shadow classes | **PASSED** | SCL classes 0, 1, 3, 8, 9, 10 strictly masked. Verified in `test_scl_strict_mask_excludes_invalid_classes`. |
| **Cloud-Snow Recovery Reconciliation** | Mathematically explain the $+0.16$ percentage point FSCA shift | **PASSED** | On 19 Mar, 15,602 pixels (6.24 km²) unmasked; 15,425 pixels (6.17 km²) classified as snow. Because $+15,425$ entered numerator and $+15,602$ entered denominator, FSCA moved from $73.815\%$ to $73.976\%$ ($+0.161$ percentage points). |

---

## 5. Threshold Sensitivity & Exclusion Reconciliation Audit

| Check Item | Requirement | Verification Status | Evidence / Notes |
|---|---|---|---|
| **Sensitivity Sweep** | Evaluate threshold robustness across $\tau \in [0.20, 0.60]$ | **PASSED** | Jan 19: 30.9%–39.4%; Mar 09: 76.5%–81.6%; Mar 19: 69.8%–76.2%. |
| **Excluded Area Reconciliation** | Explain $15.70 \text{ km}²$ vs $15.98 \text{ km}²$ discrepancy | **PASSED** | $15.70 \text{ km}²$ (39,245 px) applies non-negative reflectance ($\rho \ge 0.0$); $15.98 \text{ km}²$ (39,946 px) compares against unconstrained NDSI $\ge 0.40$ (701 px negative reflectance noise excluded). |
| **Excluded Pixel SCL Audit** | Audit the physical identity of excluded pixels | **PASSED** | Of 39,946 pixels: 91.2% are SCL 2 (cast shadow), 8.0% SCL 11 (snow in shadow), 0.6% SCL 6 (water), 0.2% SCL 5 (soil). Proves cutoffs filter shadow, not valley water. |

---

## 6. Winter Shadow Robustness Test Audit

| Check Item | Requirement | Verification Status | Evidence / Notes |
|---|---|---|---|
| **Shadow Test Execution** | Evaluate snow gain on pixels where $\text{SCL} \neq 2$ on both dates | **PASSED** | Mutual shadow-free area covers $709.62 \text{ km}²$ ($1,774,056 \text{ px}$). |
| **Gain Verification** | Verify that January-to-March snow gain is not an optical artifact | **PASSED** | Snow gain is $330.42 \text{ km}²$ (**46.56%**) on shadow-free terrain vs 43.56% on full footprint. Proves accumulation is physical. |
| **Cautionary Qualification** | Acknowledge SCL shadow mask imperfections | **PASSED** | Explicitly documented as a robustness check, noting that SCL 2 is imperfect and sun-facing slopes introduce seasonal bias. |

---

## 7. Hypsometric Distribution & Elevation-Loss Audit

| Check Item | Requirement | Verification Status | Evidence / Notes |
|---|---|---|---|
| **Elevation Stratification** | Stratify snow cover by 500 m elevation bands (Copernicus DEM) | **PASSED** | Evaluated across 10 elevation bands from 1,500 m to >6,000 m. |
| **Relative Loss Monotonicity** | Audit relative snow-cover decrease in Period 2 | **PASSED** | Strictly monotonic decrease with elevation: 71.5% (<2000m), 57.1% (2000–2500m), 21.1% (2500–3000m), down to 1.1% (5500–6000m). |
| **Sample Size Disclosure** | Acknowledge small initial snowpack in low-elevation bands | **PASSED** | Report explicitly notes that bands 1500–2000m and 2000–2500m had initial snowpacks of only 0.81 km² and 6.62 km² on 09 Mar. |
| **Persistent Snow-Free Area** | Avoid ungrounded physical assertions | **PASSED** | 202.8 km² persistent snow-free ground identified at 2,500–5,000 m. Physical mechanisms (e.g. wind scour) left unasserted due to lack of local weather stations. |

---

## 8. Spatial Partitioning & Zero-Leakage Audit

| Check Item | Requirement | Verification Status | Evidence / Notes |
|---|---|---|---|
| **Spatial Blocking** | Group pixels into spatial blocks to mitigate spatial autocorrelation | **PASSED** | 72 square blocks ($4,000 \text{ m} \times 4,000 \text{ m}$) across the basin. |
| **Buffer Gap** | Enforce spatial boundary separation between blocks | **PASSED** | 1-pixel buffer gap enforced along block boundaries. |
| **Leakage Assertion** | Programmatic test verifying zero train/test overlap | **PASSED** | `assert_no_leakage` passed; unit test `test_spatial_block_leakage_assertion` verified. |

---

## 9. QGIS Reference Annotation & Quality Audit

| Check Item | Requirement | Verification Status | Evidence / Notes |
|---|---|---|---|
| **Digitization Methodology** | Human photointerpretation using optical composites only | **PASSED** | False-colour (B12-B08-B04) and True-colour (B04-B03-B02) used. NDSI and snow maps strictly hidden. |
| **Geometry Validation** | Audit polygon validity and self-intersections | **PASSED** | 109 digitized polygons audited. FID 79 (self-intersecting) removed prior to evaluation. 108 valid polygons retained. |
| **Class Balance** | Balance by polygon class count | **PASSED** | Exactly 54 snow polygons and 54 non-snow polygons. |
| **Split Breakdown** | Trace polygons and pixels across splits | **PASSED** | Train: 55 poly (2,137 px; 6 blocks); Val: 20 poly (812 px; 2 blocks); Test: 33 poly (1,443 px; 5 blocks). |

---

## 10. Machine Learning Evaluation & Rigor Audit

| Check Item | Requirement | Verification Status | Evidence / Notes |
|---|---|---|---|
| **Evaluation Distinction** | Separate preliminary pseudo-label experiment from reference evaluation | **PASSED** | Preliminary experiment identified as algorithmic rule imitation; reference evaluation identified as primary ML result. |
| **Statistically Defensible Claims** | Provide no convincing evidence of RF superiority over NDSI | **PASSED** | Balanced accuracy: NDSI 0.998 [0.994, 1.000] vs RF 0.999 [0.996, 1.000]. Models differ by only 1 FP pixel across 1,443 test pixels. Overlapping 95% CIs reported; no convincing evidence of superiority claimed. |
| **Threshold Tuning Reporting** | Report tuning degradation honestly | **PASSED** | Documented that tuning on validation blocks selected $\tau=0.25$, which tripled test false positives (from 3 to 9) without increasing recall. |
| **Raw-Bands Ablation** | Test whether multi-spectral bands reconstruct decision boundaries | **PASSED** | Raw-bands RF achieved identical confusion matrix (TN=696, FP=2, FN=0, TP=745) to full model, suggesting raw spectral features were sufficient for the selected samples. |
| **Cluster Bootstrap CIs** | Estimate metric uncertainty clustered by spatial block with caution | **PASSED** | 1,000 cluster bootstrap resamples computed. Cautious interpretation explicitly documented: test pixels originate from only 5 spatial blocks; bootstrapping does not create additional geographical observations. |

---

## 11. Scientific Terminology & Language Audit

| Non-Defensible Term | Required Defensible Replacement | Status | Evidence / Notes |
|---|---|---|---|
| "Three cloud-free scenes" | "Three low-cloud-cover scenes (<1.2% cloud cover)" | **COMPLIANT** | Reflects actual cloud percentages (0.05%, 0.02%, 1.19%). |
| "Following winter storms" | "Between January and early March" | **COMPLIANT** | Restricts description to observational interval without unmeasured meteorological assertions. |
| "Independent reference dataset" | "Manually interpreted reference dataset" | **COMPLIANT** | Accurately describes photointerpreted annotations from same satellite imagery. |
| "Confirming no statistically significant superiority" | "Providing no convincing evidence of RF superiority" | **COMPLIANT** | Conservative, defensible scientific phrasing. |
| "Open-access research pipeline" | "Reproducible research pipeline" | **COMPLIANT** | Accurate description of current code availability. |
| "Proving raw bands reconstruct boundary" | "Suggesting raw spectral features were sufficient for selected samples" | **COMPLIANT** | Avoids over-claiming proof beyond the evaluated sample set. |
| "Snowmelt volume ($m³$)" | "Observed snow-cover change ($km²$)" | **COMPLIANT** | Optical sensors cannot measure snow depth or SWE without density models. |
| "Ground truth" | "Manually interpreted reference labels" | **COMPLIANT** | Acknowledges visual photointerpretation limitations (code filenames retained for backward compatibility). |
| "Independent pixels" | "Spatially held-out test pixels" | **COMPLIANT** | Acknowledges spatial autocorrelation within contiguous polygons. |
| "Wind-scoured ridges" | "Persistent snow-free terrain at 2,500–5,000 m" | **COMPLIANT** | Avoids asserting unmeasured meteorological variables. |
| "NDSI accounts for >99% of accuracy" | "Permutation of NDSI drops balanced accuracy by 0.4991" | **COMPLIANT** | Accurately describes the permutation feature importance drop to chance level (0.50). |
| "RF mathematically reconstructs NDSI" | "RF constructs non-linear decision boundaries approximating spectral ratios" | **COMPLIANT** | Acknowledges decision tree partitioning rather than exact algebraic division. |

---

## Audit Verdict: FULLY COMPLIANT & VERIFIED
All 11 audit domains pass rigorous scientific verification. Every numerical claim is traceable to underlying CSV/JSON artifacts, and all scientific boundaries are explicitly asserted.
