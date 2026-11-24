# HydroSnow AI: Final Research Results & Quantitative Synthesis

**Project**: HydroSnow AI (Independent Student Research Prototype)  
**Study Area**: Upper Beas Basin, Himachal Pradesh, India (MGRS Tile `43SFR`, EPSG:32643 UTM Zone 43N)  
**Sensors**: Sentinel-2B MSI Level-2A & Copernicus DEM GLO-30  
**Date of Synthesis**: November 2026  
**Disclaimer**: This study is an independent academic prototype inspired by open remote sensing themes. It has no affiliation with, endorsement by, or involvement from the Indian Space Research Organisation (ISRO).

---

## Publication-Standard Research Abstract (224 words)
Accurate satellite-based monitoring of snow-covered area (SCA) and fractional snow-covered area (FSCA) in the Western Himalaya is essential for seasonal runoff forecasting and water resource management. However, steep topographic shadowing, cloud-snow discrimination, and sensor processing baseline changes create operational uncertainty. This study presents **HydroSnow AI**, a reproducible research pipeline mapping snow cover at 20 m resolution from Sentinel-2 MSI Level-2A imagery across a 961.0 km² study area in the Upper Beas Basin (Himachal Pradesh, India). Leveraging Cloud-Optimized GeoTIFF streaming from Earth Search STAC on AWS, three low-cloud-cover scenes (<1.2% cloud cover) spanning the 2023–2024 season (19 January, 09 March, and 19 March 2024) were processed under Sentinel-2 Processing Baseline 05.10 with verified additive reflectance offsets (-1000 DN) and co-registered to an exact 20 m UTM grid. Multi-date comparison over the 960.95 km² mutual valid footprint revealed that FSCA increased from 36.5% (350.9 km²) on 19 Jan to 79.6% (764.9 km²) on 09 Mar between January and early March, contracting to 73.8% (709.3 km²) on 19 Mar. A manually interpreted reference dataset of 108 hand-digitized polygons (54 snow, 54 non-snow) was evaluated across 1,443 spatially held-out test pixels across 5 blocks using 1,000 cluster bootstrap resamples. The fixed NDSI baseline (0.40) and Random Forest achieved comparable balanced accuracy (0.998 [0.994, 1.000] vs 0.999 [0.996, 1.000]), differing by only 1 false positive pixel with overlapping confidence intervals, providing no convincing evidence of RF superiority. Because evaluated test pixels were concentrated in 5 spatial blocks, cluster bootstrapping across these 5 clusters does not create additional independent geographical observations; confidence intervals should therefore be interpreted cautiously.

---

## 1. Sensor Calibration & Scene Metadata

All scenes were acquired from Sentinel-2B overpass (~05:31 UTC) under ESA Processing Baseline 05.10 and processed using windowed COG streaming on AWS (`sentinel-2-c1-l2a`):

| Parameter | 2024-01-19 | 2024-03-09 | 2024-03-19 |
|---|---|---|---|
| **Granule ID** | `S2B_T43SFR_20240119T053143_L2A` | `S2B_T43SFR_20240309T053132_L2A` | `S2B_T43SFR_20240319T053111_L2A` |
| **Orbit** | Relative Orbit R019 equivalent | Relative Orbit R019 equivalent | Relative Orbit R019 equivalent |
| **Sun Elevation** | **33.8°** (Zenith: 56.2°) | **48.6°** (Zenith: 41.4°) | **52.4°** (Zenith: 37.6°) |
| **Sun Azimuth** | 154.5° | 144.1° | 139.7° |
| **AOI Cloud Fraction** | 0.05% | 0.02% | 1.19% |
| **Reflectance Offset** | -1000 DN (-0.1 reflectance) | -1000 DN (-0.1 reflectance) | -1000 DN (-0.1 reflectance) |
| **Valid Scene Area** | 984.86 km² (2,462,142 px) | 984.85 km² (2,462,118 px) | 960.96 km² (2,402,408 px) |
| **Common Footprint** | **960.95 km² (2,402,381 px)** | **960.95 km² (2,402,381 px)** | **960.95 km² (2,402,381 px)** |

---

## 2. Radiometric Offset Calibration & Grid Alignment

Surface reflectance ($\rho$) was calibrated using the verified formula:
$$\rho = \frac{DN - 1000}{10000}$$

1. **Failure Mode of Missing Offset**: Omitting the -1000 DN offset shifts surface reflectance upward by $+0.10$. For a typical mixed snow/rock pixel with true green reflectance $\rho_{\text{Green}} = 0.30$ and SWIR reflectance $\rho_{\text{SWIR}} = 0.10$, the true NDSI is $(0.30-0.10)/(0.30+0.10) = 0.50$ (classified as snow). Under uncalibrated processing, reflectances become $0.40$ and $0.20$, yielding an NDSI of $(0.40-0.20)/(0.40+0.20) = 0.33$, incorrectly rejecting the snow pixel.
2. **Grid Alignment**: 10 m bands (B02, B03, B04, B08) were block-averaged $2 \times 2$ to co-register with 20 m bands (B11, B12, SCL) and Copernicus DEM GLO-30 on a $2,336 \times 1,054$ grid with an exact $400.0 \text{ m}²$ pixel area in EPSG:32643 UTM Zone 43N.

---

## 3. Cloud Masking & Recovery Reconciliation

1. **Strict Mask Configuration**: Excluded SCL classes 0 (No Data), 1 (Defective), 3 (Cloud Shadow), 8 (Medium Cloud), 9 (High Cloud), and 10 (Cirrus).
2. **March 19 Recovery Arithmetic**:
   - Strict masking removed 59,736 pixels (2.4% of AOI).
   - Snow-aware recovery tested pixels flagged as SCL 8 or 9 with $\text{NDSI} \ge 0.40$ and $\rho_{\text{SWIR}} < 0.18$.
   - **15,602 total pixels** (6.24 km²) were unmasked and restored to the valid observation domain.
   - Of these 15,602 unmasked pixels, **15,425 pixels** (6.17 km²) satisfied all snow classification criteria ($\text{NDSI} \ge 0.40, \rho_{\text{NIR}} \ge 0.11, \rho_{\text{Green}} \ge 0.10$).
   - Net FSCA Impact:
     $$\text{FSCA}_{\text{strict}} = \frac{1,773,348 \text{ snow px}}{2,402,408 \text{ valid px}} = 73.815\%$$
     $$\text{FSCA}_{\text{recovered}} = \frac{1,773,348 + 15,425}{2,402,408 + 15,602} = \frac{1,788,773}{2,418,010} = 73.976\%$$
     $$\Delta \text{FSCA} = +0.161 \text{ percentage points}$$
   - This exact reconciliation explains why recovering 6.17 km² of snow produced a modest $+0.16$ percentage point shift in basin-wide FSCA: the recovered pixels entered both the numerator and the denominator.

---

## 4. Threshold Sensitivity & Exclusion Analysis

1. **Threshold Sweep ($0.20 \le \tau \le 0.60$)**:
   - Jan 19 FSCA spanned 30.9% to 39.4% (uncertainty envelope of $\pm 4.3$ percentage points).
   - Mar 09 FSCA spanned 76.5% to 81.6% (uncertainty envelope of $\pm 2.6$ percentage points).
   - Mar 19 FSCA spanned 69.8% to 76.2% (uncertainty envelope of $\pm 3.2$ percentage points).
2. **Exclusion Discrepancy Reconciliation**:
   - Applying baseline reflectance cutoffs $(\rho_{\text{NIR}} \ge 0.11, \rho_{\text{Green}} \ge 0.10)$ relative to $\text{NDSI} \ge 0.40$ with non-negative physical bounds $(\rho \ge 0.0)$ excludes **39,245 pixels (15.70 km²)** on Jan 19.
   - Comparing against completely unconstrained $\text{NDSI} \ge 0.40$ excludes **39,946 pixels (15.98 km²)**.
   - The 701-pixel discrepancy (0.28 km²) consists of unphysical pixels with negative surface reflectances that generate unstable index values and are properly eliminated by physical range filtering.
3. **SCL Breakdown of Excluded Pixels**:
   - **SCL 2 (Cast Shadow)**: 36,430 px (14.57 km², **91.2%**)
   - **SCL 11 (Snow/Ice in Shadow)**: 3,187 px (1.27 km², **8.0%**)
   - **SCL 6 (Water)**: 259 px (0.10 km², **0.6%**)
   - **SCL 5 (Bare Soil)**: 70 px (0.03 km², **0.2%**)
   - Finding: MODIS-heritage green and NIR reflectance thresholds primarily eliminate **deeply shadowed terrain**, not valley water or bare rock. 8.0% of excluded pixels represent true snowpacks in steep cast shadows where absolute brightness is severely depressed.

---

## 5. Observed Snow-Cover Dynamics Across Mutual Footprints

### 5.1 Three-Date Mutual Footprint (960.95 km² / 2,402,381 pixels)
- **19 Jan 2024**: FSCA = **36.5%** (350.9 km² SCA; 27.1% cast shadow)
- **09 Mar 2024**: FSCA = **79.6%** (764.9 km² SCA; 6.3% cast shadow)
- **19 Mar 2024**: FSCA = **73.8%** (709.3 km² SCA; 5.6% cast shadow)

### 5.2 Transition Matrices
- **Period 1 (19 Jan → 09 Mar; 984.85 km² 2-Date Footprint)**:
  - Snow Gain: **429.03 km²** (43.56%)
  - Persistent Snow: **352.97 km²** (35.84%)
  - Persistent Snow-Free: **202.75 km²** (20.59%)
  - Observed Snow Loss: **0.09 km²** (<0.01%)
- **Period 2 (09 Mar → 19 Mar; 960.95 km² 3-Date Footprint, Strict Mask)**:
  - Persistent Snow: **708.13 km²** (73.69%)
  - Observed Snow Loss: **56.81 km²** (5.91%)
  - Persistent Snow-Free: **194.75 km²** (20.27%)
  - Snow Gain: **1.26 km²** (0.13%)

---

## 6. Winter Shadow Robustness Test (709.62 km² Mutual Shadow-Free Area)

Because solar elevation on 19 Jan was only 33.8° (27.1% cast shadow) versus 48.6° on 09 Mar (6.3% cast shadow), a dedicated verification test was executed on terrain where $\text{SCL} \neq 2$ on **both** observation dates ($1,774,056 \text{ px} = 709.62 \text{ km}²$):

| Metric | Full 2-Date Footprint (984.85 km²) | Mutual Shadow-Free Footprint (709.62 km²) | Physical Interpretation |
|---|---|---|---|
| **19 Jan FSCA** | 35.85% (353.06 km²) | **33.67% (238.96 km²)** | Shadowed terrain had higher Jan FSCA: 41.5% vs 33.7% in sunlit areas |
| **09 Mar FSCA** | 79.40% (782.00 km²) | **80.23% (569.35 km²)** | Stable across sunlit terrain (+0.83%) |
| **Snow Gain** | 429.03 km² (43.56%) | **330.42 km² (46.56%)** | **Observed snow gain remains >46% on slopes illuminated on both dates** |
| **Persistent Snow** | 352.97 km² (35.84%) | **238.93 km² (33.67%)** | Proportional to initial baseline snow cover |
| **Persistent Free** | 202.75 km² (20.59%) | **140.25 km² (19.76%)** | Consistent across terrain |
| **Snow Loss** | 0.09 km² (0.01%) | **0.03 km² (<0.01%)** | Negligible observed snow loss |

**Conclusion of Robustness Check**: The observed snowpack expansion between January and March is confirmed to be a real physical accumulation event rather than an optical artifact of seasonal shadow clearing.

---

## 7. Hypsometric Stratification & Elevation-Dependent Loss

Stratification across 500 m elevation bands (Copernicus DEM GLO-30) shows distinct altitudinal dynamics:

| Elevation Band | Valid Area | Jan 19 FSCA | Mar 09 FSCA | Mar 19 FSCA | Period 1 Gain | Period 2 Loss | Period 2 Relative Loss |
|---|---|---|---|---|---|---|---|
| 1,500 – 2,000 m | 15.2 km² | 0.0% | 5.3% | 1.5% | +0.8 km² | 0.58 km² | **71.5%** (sensitive: 0.81 km² initial snow) |
| 2,000 – 2,500 m | 40.4 km² | 0.0% | 16.6% | 7.4% | +6.7 km² | 3.78 km² | **57.1%** (sensitive: 6.62 km² initial snow) |
| 2,500 – 3,000 m | 63.9 km² | 5.9% | 40.4% | 32.6% | +22.0 km² | 5.35 km² | **21.1%** |
| 3,000 – 3,500 m | 163.1 km² | 22.9% | 70.5% | 64.3% | +77.6 km² | 10.65 km² | **9.3%** |
| 3,500 – 4,000 m | 180.4 km² | 29.9% | 80.6% | 74.1% | +91.6 km² | 12.06 km² | **8.4%** |
| 4,000 – 4,500 m | 202.9 km² | 36.8% | 90.0% | 83.9% | +107.8 km² | 12.83 km² | **7.2%** |
| 4,500 – 5,000 m | 214.0 km² | 50.2% | 94.1% | 89.8% | +94.0 km² | 10.00 km² | **5.2%** |
| 5,000 – 5,500 m | 90.2 km² | 71.3% | 99.3% | 97.8% | +25.3 km² | 1.39 km² | **1.6%** |
| 5,500 – 6,000 m | 14.6 km² | 77.7% | 99.3% | 98.3% | +3.2 km² | 0.15 km² | **1.1%** |
| > 6,000 m | 0.3 km² | 99.8% | 100.0% | 100.0% | +0.0 km² | 0.00 km² | **0.0%** |

1. **Persistent Snow-Free Terrain**: In Period 1, 202.8 km² of terrain remained snow-free throughout winter. Only 14.4 km² lies below 2,000 m, with 86.3 km² located at 2,500–3,500 m and 67.7 km² at 3,500–5,000 m. Because no micrometeorological or wind velocity data were measured, exposure mechanisms remain unasserted.
2. **Absolute vs Relative Loss**: While absolute snow loss was highest in mid-elevation zones (3,000–4,500 m accounted for 35.6 km² or 62.7% of total loss), **relative snow loss** exhibited a strictly monotonic elevation gradient, decreasing from 71.5% below 2,000 m down to 1.1% at 5,500–6,000 m.

---

## 8. Reference Dataset & Spatial Partitioning

1. **Annotation Integrity**:
   - 109 polygons were digitized in QGIS using false-color (B12-B08-B04) and true-color (B04-B03-B02) composites with NDSI layers hidden.
   - 1 invalid self-intersecting polygon (FID 79) was excluded prior to training and evaluation.
   - **Final Total**: **108 valid polygons** (54 snow, 54 non-snow; 4,392 rasterized pixels).
2. **Spatial Split Statistics**:
   - **Training (6 blocks: `[13, 18, 21, 26, 31, 32]`)**: 55 polygons (26 snow, 29 non-snow; 2,137 px: 1,814 snow, 323 non-snow).
   - **Validation (2 blocks: `[30, 45]`)**: 20 polygons (10 snow, 10 non-snow; 812 px: 474 snow, 338 non-snow).
   - **Testing (5 blocks: `[43, 52, 55, 62, 69]`)**: 33 polygons (18 snow, 15 non-snow; 1,443 px: 745 snow, 698 non-snow).
3. **Leakage Verification**: Zero block or pixel overlap verified (`assert_no_leakage` passed).

---

## 9. Model Comparison on Spatially Held-Out Reference Test Blocks

Evaluated on 1,443 test pixels across 5 held-out blocks with 1,000 cluster bootstrap resamples:

| Metric | Fixed NDSI (0.40) | Tuned NDSI (0.25) | RF Full (Bands+Indices) | RF Ablation (Raw Bands) |
|---|---|---|---|---|
| **Confusion Matrix [TN, FP, FN, TP]** | [695, 3, 0, 745] | [689, 9, 0, 745] | [696, 2, 0, 745] | [696, 2, 0, 745] |
| **Balanced Accuracy** | **0.998** [0.994, 1.000] | **0.994** [0.983, 1.000] | **0.999** [0.996, 1.000] | **0.999** [0.996, 1.000] |
| **F1 Snow** | **0.998** [0.996, 1.000] | **0.994** [0.988, 1.000] | **0.999** [0.997, 1.000] | **0.999** [0.997, 1.000] |
| **IoU Snow** | **0.996** [0.992, 1.000] | **0.988** [0.975, 1.000] | **0.997** [0.994, 1.000] | **0.997** [0.994, 1.000] |
| **Precision Snow** | **0.996** | **0.988** | **0.997** | **0.997** |
| **Recall Snow** | **1.000** | **1.000** | **1.000** | **1.000** |

### 9.1 Rigorous Scientific Findings
1. **Comparable Performance (No Convincing Evidence of RF Superiority)**:
   - Fixed NDSI (0.40) and Random Forest differ by only **1 false positive pixel** across 1,443 test pixels (FP=3 vs FP=2).
   - Both models achieve 100% test recall (FN=0).
   - 95% cluster bootstrap confidence intervals overlap completely ([0.994, 1.000] vs [0.996, 1.000]).
   - The evaluation provides no convincing evidence of RF superiority over NDSI.
2. **Threshold Tuning Degradation**:
   - Tuning NDSI on validation blocks selected $\tau = 0.25$, which tripled false positives from 3 to 9 on held-out test blocks without improving recall (already 1.000). Tuning on small validation samples risks over-relaxing the decision boundary.
3. **Raw-Bands Ablation**:
   - Training Random Forest solely on raw bands (B02-B12) without precalculated indices yielded performance identical to the full model (TN=696, FP=2, FN=0, TP=745), suggesting raw spectral features were sufficient for the selected samples to construct effective decision boundaries directly without requiring manual index engineering.
4. **Permutation Feature Importance**:
   - NDVI: +0.00062 ± 0.00021
   - B02 (Blue): +0.00055 ± 0.00028
   - NDSI: +0.00055 ± 0.00028
   - B03 (Green): +0.00055 ± 0.00028
   - B12, B08, B11: 0.0
   - B04 (Red): -0.00035 ± 0.00035

---

## 10. Rigorous Scientific Boundaries

1. **Observed Snow-Cover Change vs Melt**: Optical satellites detect changes in surface reflectance, not runoff volume. Losses encompass sublimation, wind transport, and metamorphism in addition to melt.
2. **Same-Image Photointerpretation**: Reference annotations were created from Sentinel-2 false/true colour imagery, not in-situ snow pillows or airborne lidar.
3. **Class Representation**: Test blocks contain alpine rock, scree, ridge crests, and snowfields, but lack open water or dense forest classes.
4. **Training Imbalance**: 1,814 snow vs 323 non-snow pixels in the training partition.
5. **No ISRO Endorsement**: Independent student research prototype.
6. **Cautious Interpretation of Confidence Intervals**: Although 1,000 cluster bootstrap resamples were computed, only 5 of the 15 designated test blocks contained evaluated reference pixels (1,443 pixels across blocks 43, 52, 55, 62, 69). Bootstrapping 1,000 times resamples among these 5 spatial clusters and does not create additional independent geographical observations; confidence intervals should therefore be interpreted cautiously.
