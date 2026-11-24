# HydroSnow AI: Satellite Snow-Cover Mapping and Spatiotemporal Dynamics in the Upper Beas Basin, Western Himalaya

**Author**: Independent Student Research Prototype  
**Date**: November 2026  
**Repository**: `hydrosnow-ai`  
**Disclaimer**: This study is an independent academic prototype inspired by open remote sensing themes (such as HydroRS). It has no affiliation with, endorsement by, or involvement from the Indian Space Research Organisation (ISRO).

---

## Abstract
Accurate satellite-based monitoring of snow-covered area (SCA) and fractional snow-covered area (FSCA) in the Himalayan cryosphere is essential for seasonal runoff forecasting and water resource management. However, steep topographic shadowing, cloud obscuration, and sensor processing baseline changes present significant operational hurdles. This study develops and verifies a reproducible research pipeline, **HydroSnow AI**, designed to map snow cover at 20 m resolution from European Space Agency (ESA) Sentinel-2 MSI Level-2A imagery over a 961.0 km² study area in the Upper Beas Basin (Himachal Pradesh, India). Using windowed Cloud-Optimized GeoTIFF (COG) access from Earth Search STAC on AWS with zero full-granule downloads, three low-cloud-cover scenes (<1.2% cloud cover) spanning the 2023–2024 season (19 January 2024, 09 March 2024, and 19 March 2024) were processed under Sentinel-2 Processing Baseline 05.10 with verified additive reflectance offsets (-1000 DN) and co-registered onto a 20 m metric UTM grid (EPSG:32643). An operational Normalized Difference Snow Index (NDSI) baseline with MODIS-heritage green and near-infrared constraints was implemented alongside spatial sensitivity sweeps (0.20–0.60), elevation-band stratification with Copernicus GLO-30 DEM, and spatial-block cross-validated Random Forest (RF) classification. Reference evaluation was conducted using a manually interpreted reference dataset of 108 digitized polygons (54 snow, 54 non-snow; 109 digitized, 1 self-intersecting polygon excluded prior to evaluation) mapped across spatial blocks (4,000 m grid) without access to NDSI or automated snow layers. Evaluated on 1,443 spatially held-out test pixels across 5 test blocks with 1,000 cluster bootstrap resamples, the fixed NDSI baseline (0.40) achieved balanced accuracy of 0.998 [95% CI: 0.994, 1.000] (TN=695, FP=3, FN=0, TP=745), while the Random Forest classifier achieved 0.999 [95% CI: 0.996, 1.000] (TN=696, FP=2, FN=0, TP=745). The raw-bands ablation model scored identically to full RF, suggesting raw spectral features were sufficient for the selected samples. Because performance differed by only a single false positive pixel and 95% bootstrap confidence intervals overlap completely, the evaluation provides no convincing evidence of RF superiority over NDSI. Furthermore, because evaluated test pixels were concentrated in 5 spatial blocks, cluster bootstrapping across these 5 clusters does not create additional independent geographical observations; confidence intervals should therefore be interpreted cautiously. Threshold tuning on validation blocks selected $\tau=0.25$, which increased test set false positives from 3 to 9 without increasing recall (1.000). Over the 960.95 km² mutual observational footprint, common FSCA expanded from 36.5% (350.9 km²) on 19 Jan to 79.6% (764.9 km²) on 09 Mar between January and early March, before contracting to 73.8% (709.3 km²) on 19 Mar. Analysis of threshold constraints revealed that NIR/Green cutoffs primarily filter shadowed terrain (91.2% of excluded pixels belong to SCL cast shadow). A mutual shadow-free robustness check confirmed that observed snow-cover gain (+46.6%) persisted independently of SCL-flagged cast shadow.

**Keywords**: Sentinel-2 L2A; NDSI; Snow-Covered Area (SCA); Himalayan Hydrology; Cloud-Optimized GeoTIFF; Spatial-Block Cross-Validation; Machine Learning Evaluation.

---

## 1. Introduction & Motivation
Mountain snowpacks act as seasonal water towers, storing winter precipitation and releasing runoff during spring and early summer before the South Asian Summer Monsoon. In the Western Himalaya, snow and glacier runoff contribute significantly to the discharge of the Beas, Chenab, and Satluj river systems. High-resolution spatiotemporal mapping of snowpack is critical for irrigation planning and hydroelectric power generation.

Operational satellite snow mapping in rugged high-altitude terrain faces distinct challenges:
1. **Sensor Processing Baselines**: ESA's transition to Sentinel-2 Processing Baseline 04.00+ introduced a -1000 DN digital offset (-0.1 physical reflectance) to accommodate negative surface reflectances. If uncorrected, this offset creates systematic errors across multi-temporal index calculations.
2. **Solar Geometry and Topographic Shadowing**: Winter solar elevation angles drop below 35° in high Himalayan relief, casting extensive shadows across steep northwest-facing slopes where low irradiance depresses visible and near-infrared signals.
3. **Cloud-Snow Ambiguity**: Both water-ice clouds and fresh snow exhibit high visible reflectance, requiring shortwave infrared (SWIR) discrimination.
4. **Evaluation Rigor in Remote Sensing ML**: Machine learning algorithms frequently report near-perfect accuracies when trained on pseudo-labels derived from the very spectral indices they are compared against, demonstrating rule imitation rather than independent performance. Independent hand-digitized reference annotations and spatially blocked evaluation partitions are required to rigorously test model behavior.

The **HydroSnow AI** project was created as an independent, reproducible student prototype to implement an end-to-end processing chain addressing these challenges with full transparency.

---

## 2. Objectives
1. Implement a windowed streaming pipeline to query, clip, and cache Sentinel-2 L2A bands directly from public AWS STAC endpoints without downloading full granules.
2. Verify radiometric calibration accounting for baseline offsets (-1000 DN) and harmonize 10 m and 20 m bands onto a consistent 20 m metric UTM grid (400 m² pixel area).
3. Implement an NDSI baseline with MODIS-heritage green and NIR constraints, evaluating threshold sensitivity across $\tau \in [0.20, 0.60]$.
4. Classify observed snow-cover change strictly constrained to the mutual valid observational footprint between observation dates.
5. Couple satellite observations with Copernicus GLO-30 DEM to evaluate snow distribution across 500 m elevation bands.
6. Digitize independent reference polygons in QGIS and evaluate baseline and machine learning approaches using spatial-block cross-validation and cluster bootstrap confidence intervals.

---

## 3. Study Area & Dataset

### 3.1 Study Area
The study covers the **Upper Beas Basin** in Himachal Pradesh, India (MGRS Tile `43SFR`, EPSG:32643 UTM Zone 43N). The study boundary encompasses a 46.7 km × 21.1 km area spanning from 1,655 m in the valley floor to 6,170 m a.s.l. in the Pir Panjal Range, encompassing the upper reaches of the Beas River and surrounding high-altitude divides.

```
+-----------------------------------------------------------------------------------+
| Upper Beas Basin Study Area (MGRS Tile: 43SFR, EPSG:32643 UTM 43N)                |
| Bounding Box: [77.0° E, 32.1° N] to [77.6° E, 32.6° N]                            |
| Elevation Range: 1,655 m to 6,170 m a.s.l. (Copernicus DEM GLO-30)                 |
+-----------------------------------------------------------------------------------+
```

![Study Area Map](file:///c:/Users/dhruv/MYPROJECTS/HydroSnow/outputs/figures/study_area_map.png)  
*Figure 1: Hypsometry of the Upper Beas Basin derived from Copernicus DEM GLO-30 overlaid with the 72 spatial cross-validation blocks (green: train, gold: validation, red: test) at 4,000 m grid spacing.*

### 3.2 Satellite Data Acquisition
Imagery was streamed from Earth Search STAC (`sentinel-2-c1-l2a`) on AWS us-west-2 using rasterio windowed reads with `AWS_NO_SIGN_REQUEST=YES`. Three dates from Sentinel-2B over the 2023–2024 season were acquired from the same relative orbit track (overpass ~05:31 UTC):

| Date | Granule ID | Processing Baseline | Sun Elevation | AOI Cloud Cover | Target Bands |
|---|---|---|---|---|---|
| **2024-01-19** | `S2B_T43SFR_20240119T053143_L2A` | 05.10 (Offset: -1000) | **33.8°** (Zenith: 56.2°) | 0.05% | B02, B03, B04, B08, B11, B12, SCL |
| **2024-03-09** | `S2B_T43SFR_20240309T053132_L2A` | 05.10 (Offset: -1000) | **48.6°** (Zenith: 41.4°) | 0.02% | B02, B03, B04, B08, B11, B12, SCL |
| **2024-03-19** | `S2B_T43SFR_20240319T053111_L2A` | 05.10 (Offset: -1000) | **52.4°** (Zenith: 37.6°) | 1.19% | B02, B03, B04, B08, B11, B12, SCL |

---

## 4. Methodology

### 4.1 Radiometric Calibration & Grid Alignment
Raw digital numbers ($DN$) were converted to surface reflectance ($\rho$) by applying the verified additive offset:
$$\rho = \frac{DN - 1000}{10000}$$

Physical sanity assertions confirmed that >96.3% of valid pixels fell within the $[-0.05, 1.20]$ reflectance range across all spectral bands.
To harmonize 10 m bands (B02, B03, B04, B08) with 20 m bands (B11, B12, SCL), 2x block-averaging was applied:
$$\rho_{20m}(i, j) = \frac{1}{4} \sum_{u=0}^1 \sum_{v=0}^1 \rho_{10m}(2i+u, 2j+v)$$
All bands were co-registered to an identical grid of shape $2,336 \times 1,054$ pixels with an exact 400.0 m² pixel area in EPSG:32643.

### 4.2 SCL Cloud Masking
- **Strict Mask**: Masks classes 0 (No Data), 1 (Defective), 3 (Cloud Shadow), 8 (Medium Cloud), 9 (High Cloud), and 10 (Cirrus). Cast shadow (2) and unclassified (7) were audited.
- **Snow-Aware Mask**: Restores pixels classified as SCL 8 or 9 where $\text{NDSI} \ge 0.40$ and $\rho_{\text{SWIR}} < 0.18$.
On 19 Jan and 09 Mar, masked cloud fractions were 0.0%. On 19 Mar, strict masking removed 2.4% of the scene (59,736 pixels). Snow-aware recovery unmasked 15,602 cloud-flagged pixels (6.24 km², representing 0.63% of the total scene area), of which 15,425 pixels (6.17 km²) met the snow criteria. Because these recovered pixels expanded both the snow numerator (+15,425 snow pixels) and the valid denominator (+15,602 valid pixels), the net shift in basin-wide FSCA was +0.16 percentage points (from 73.815% to 73.976%).

### 4.3 NDSI Snow Classification & Sensitivity
NDSI was calculated using safe division:
$$\text{NDSI} = \frac{\rho_{\text{Green}} - \rho_{\text{SWIR1.6}}}{\rho_{\text{Green}} + \rho_{\text{SWIR1.6}}} = \frac{\text{B03} - \text{B11}}{\text{B03} + \text{B11}}$$

MODIS-heritage criteria were applied:
$$\text{Snow} = (\text{NDSI} \ge 0.40) \land (\rho_{\text{NIR}} \ge 0.11) \land (\rho_{\text{Green}} \ge 0.10) \land \text{Valid}$$
Sensitivity was evaluated across $\tau \in [0.20, 0.60]$ in steps of 0.05.

### 4.4 Spatial Block Partitioning & Leakage Prevention
The study area was partitioned into 72 square blocks ($4,000 \text{ m} \times 4,000 \text{ m}$) assigned to Train (47 blocks), Validation (10 blocks), and Test (15 blocks). A 1-pixel buffer gap was enforced between blocks, and automated assertions (`assert_no_leakage`) verified zero block or pixel overlap between train, validation, and test partitions.

### 4.5 QGIS Reference Label Annotation Methodology
To avoid circularity and evaluate model behavior on truly independent data, manual reference polygons were digitized in QGIS:
1. **Annotation Layers**: Annotations were drawn using only the true-color RGB (B04-B03-B02) and false-color SWIR-NIR-Red (B12-B08-B04) composites. In this false-color composite, snow appears as bright cyan/turquoise due to strong absorption in SWIR (B12) and high reflectance in NIR (B08) and Red (B04), whereas rock and bare soil appear brownish-gray and vegetation appears reddish. Automated NDSI heatmaps and binary snow maps were strictly hidden to prevent cognitive bias.
2. **Quality Control & Geometry Validation**: A total of 109 polygons were digitized. Automated geometry validation identified one self-intersecting polygon (FID 79), which was excluded prior to training and evaluation, leaving **108 valid reference polygons** (54 snow, 54 non-snow).
3. **Partition Representation**:
   - **Training (6 blocks: `[13, 18, 21, 26, 31, 32]`)**: 55 polygons (26 snow, 29 non-snow; 2,137 rasterized pixels: 1,814 snow, 323 non-snow).
   - **Validation (2 blocks: `[30, 45]`)**: 20 polygons (10 snow, 10 non-snow; 812 rasterized pixels: 474 snow, 338 non-snow).
   - **Testing (5 blocks: `[43, 52, 55, 62, 69]`)**: 33 polygons (18 snow, 15 non-snow; 1,443 rasterized pixels: 745 snow, 698 non-snow).
4. **Spatial Leakage Verification**: All 5 test blocks are spatially separated from training and validation blocks. Zero block overlap was verified.

---

## 5. Experimental Results

### 5.1 Snow-Cover Dynamics Across Common Valid Footprint
To eliminate spatial boundary bias, multi-date comparisons were computed over the mutual observational intersection ($2,402,381 \text{ pixels} = 960.95 \text{ km}²$):

| Date | Valid Scene Pixels | Scene FSCA (%) | Common Footprint Pixels | Common FSCA (%) | Common SCA (km²) | SCL Cast Shadow (%) |
|---|---|---|---|---|---|---|
| **2024-01-19** | 2,462,142 | 35.8% | 2,402,381 | **36.5%** | **350.9 km²** | **27.1%** |
| **2024-03-09** | 2,462,118 | 79.4% | 2,402,381 | **79.6%** | **764.9 km²** | **6.3%** |
| **2024-03-19** | 2,402,408 | 73.8% | 2,402,381 | **73.8%** | **709.3 km²** | **5.6%** |

![SCA Temporal Change](file:///c:/Users/dhruv/MYPROJECTS/HydroSnow/outputs/figures/sca_by_date.png)  
*Figure 2: Evolution of Fractional Snow-Covered Area (FSCA) across the three observation dates comparing full-scene vs common footprint calculations.*

### 5.2 Observed Snow-Cover Change
Pairwise cross-tabulation over the observational footprints yielded exact transition statistics:

**Period 1 (19 Jan 2024 → 09 Mar 2024; Common 2-Date Footprint: 984.8 km² / 2,462,116 px)**
- **Snow Gain**: **429.0 km²** (43.6% of 2-date footprint)
- **Persistent Snow**: **353.0 km²** (35.8%)
- **Persistent Snow-Free**: **202.8 km²** (20.6%)
- **Snow Loss**: **0.1 km²** (<0.01%)

**Period 2 (09 Mar 2024 → 19 Mar 2024; Common 2-Date Footprint: 960.95 km² / 2,402,381 px)**
- **Persistent Snow**: **708.1 km²** (73.7% of 2-date footprint)
- **Snow Loss**: **56.8 km²** (5.9%)
- **Persistent Snow-Free**: **194.8 km²** (20.3%)
- **Snow Gain**: **1.3 km²** (0.1%)

#### 5.2.1 Shadow-Free Footprint Analysis (Winter Shadow Verification)
Because winter solar elevation on 19 Jan was 33.8° (27.1% cast shadow) versus 48.6° on 09 Mar (6.3% cast shadow), a dedicated verification test was executed on the **mutual shadow-free footprint** (pixels where $\text{SCL} \neq 2$ on **both** dates, covering $1,774,056 \text{ px} = 709.62 \text{ km}²$):

| Metric | Full 2-Date Footprint (984.85 km²) | Shadow-Free Footprint (709.62 km²) | Physical Impact of Shadow Removal |
|---|---|---|---|
| **19 Jan FSCA** | 35.85% (353.06 km²) | **33.67% (238.96 km²)** | Shadowed pixels had higher Jan FSCA: (353.06 − 238.96)/(984.85 − 709.62) = 41.5% vs 33.7% in shadow-free area |
| **09 Mar FSCA** | 79.40% (782.00 km²) | **80.23% (569.35 km²)** | Stable across sunlit terrain (+0.83%) |
| **Snow Gain** | 429.03 km² (43.56%) | **330.42 km² (46.56%)** | **Gain remains >46% on slopes illuminated on both dates** |
| **Persistent Snow** | 352.97 km² (35.84%) | **238.93 km² (33.67%)** | Proportional to initial baseline snow cover |
| **Persistent Free** | 202.75 km² (20.59%) | **140.25 km² (19.76%)** | Consistent across terrain |
| **Snow Loss** | 0.09 km² (0.01%) | **0.03 km² (<0.01%)** | Negligible observed snow loss |

*Robustness Check Finding*: On the 709.62 km² footprint that remains shadow-free on both dates, observed snow gain is **46.56%** (330.42 km²), compared to 43.56% on the full footprint. This serves as a robustness check showing an observed snow-cover increase that is not explained by SCL-flagged shadow. However, because SCL class 2 is itself an imperfect classification and the shadow-free subset is biased toward sun-facing slopes in January, this confirms persistence outside flagged shadows rather than constituting absolute proof.

![Change Maps](file:///c:/Users/dhruv/MYPROJECTS/HydroSnow/outputs/figures/change_2024-01-19_to_2024-03-09.png)  
*Figure 3: Observed snow-cover change between 19 January 2024 and 09 March 2024.*

### 5.3 Hypsometric Distribution & Change by 500 m Elevation Bands
Stratifying the observations by Copernicus DEM GLO-30 reveals elevation-dependent transitions:

| Elevation Band | Valid Area (km²) | Jan 19 FSCA | Mar 09 FSCA | Mar 19 FSCA | Period 1 Gain (km²) | Period 2 Loss (km²) | Period 2 Rel. Loss (% of Mar 09) |
|---|---|---|---|---|---|---|---|
| 1,500 – 2,000 m | 15.2 km² | 0.0% | 5.3% | 1.5% | +0.8 km² | 0.58 km² | **71.5%** |
| 2,000 – 2,500 m | 40.4 km² | 0.0% | 16.6% | 7.4% | +6.7 km² | 3.78 km² | **57.1%** |
| 2,500 – 3,000 m | 63.9 km² | 5.9% | 40.4% | 32.6% | +22.0 km² | 5.35 km² | **21.1%** |
| 3,000 – 3,500 m | 163.1 km² | 22.9% | 70.5% | 64.3% | +77.6 km² | 10.65 km² | **9.3%** |
| 3,500 – 4,000 m | 180.4 km² | 29.9% | 80.6% | 74.1% | +91.6 km² | 12.06 km² | **8.4%** |
| 4,000 – 4,500 m | 202.9 km² | 36.8% | 90.0% | 83.9% | +107.8 km² | 12.83 km² | **7.2%** |
| 4,500 – 5,000 m | 214.0 km² | 50.2% | 94.1% | 89.8% | +94.0 km² | 10.00 km² | **5.2%** |
| 5,000 – 5,500 m | 90.2 km² | 71.3% | 99.3% | 97.8% | +25.3 km² | 1.39 km² | **1.6%** |
| 5,500 – 6,000 m | 14.6 km² | 77.7% | 99.3% | 98.3% | +3.2 km² | 0.15 km² | **1.1%** |
| > 6,000 m | 0.3 km² | 99.8% | 100.0% | 100.0% | +0.0 km² | 0.00 km² | **0.0%** |

![Elevation Relative Loss](file:///c:/Users/dhruv/MYPROJECTS/HydroSnow/outputs/figures/elevation_relative_loss.png)  
*Figure 4: Absolute snow loss area (left) and relative snow loss fraction (right) stratified across 500 m elevation bands for Period 2 (09 Mar → 19 Mar).*

*Observations from hypsometry*:
1. **Persistent Snow-Free Distribution**: The 202.8 km² of persistent snow-free ground in Period 1 is not confined to the valley floor: only 14.4 km² lies below 2,000 m, with 86.3 km² located at 2,500–3,500 m and 67.7 km² at 3,500–5,000 m. In the absence of localized micrometeorological observations, physical exposure mechanisms for this persistent snow-free terrain at 2,500–5,000 m are left unasserted.
2. **Absolute vs Relative Elevation Dynamics**: In Period 2, absolute snow reduction was concentrated in the mid-elevation bands between 3,000 m and 4,500 m (35.6 km², representing 62.7% of all observed reduction) due to large hypsometric surface area. In contrast, **relative snow loss** exhibits a clear monotonic elevation gradient: an observed snow-cover decrease of 71.5% of low-altitude snow below 2,000 m in 10 days, tapering to 21.1% at 2,500–3,000 m, and dropping below 2% above 5,000 m. Note that the two lowest elevation bands (1,500–2,000 m and 2,000–2,500 m) rest on very small initial snowpacks on 09 Mar (0.81 km² and 6.62 km² respectively), making their high relative losses sensitive, small-sample estimates, whereas the pattern across higher, well-sampled bands remains robust. All 19 Mar comparisons use the strict SCL mask (masking classes 0, 1, 3, 8, 9, 10).

### 5.4 Analysis of Pixels Excluded by Reflectance Constraints
In the threshold sensitivity analysis, "NDSI plus non-negative reflectance" is defined as $(\text{NDSI} \ge \tau) \land (\rho_{\text{NIR}} \ge 0.0) \land (\rho_{\text{Green}} \ge 0.0) \land \text{Valid}$, while "constrained NDSI" applies the baseline cutoffs $(\text{NDSI} \ge \tau) \land (\rho_{\text{NIR}} \ge 0.11) \land (\rho_{\text{Green}} \ge 0.10) \land \text{Valid}$, resulting in an excluded area of **39,245 pixels (15.70 km²)** on 19 Jan. In contrast, evaluating completely unconstrained $\text{NDSI} \ge 0.40$ without non-negative reflectance conditions removes **39,946 pixels (15.98 km²)**; the 701-pixel (0.28 km²) discrepancy consists of pixels where negative surface reflectance produces invalid or unstable NDSI ratios that are excluded for physical sanity. Tabulation of the 39,946 excluded pixels by SCL class reveals:
- **SCL 2 (Cast Shadow)**: **36,430 pixels (14.57 km², 91.2% of excluded area)**
- **SCL 11 (Snow/Ice in shadow)**: **3,187 pixels (1.27 km², 8.0%)**
- **SCL 6 (Water)**: **259 pixels (0.10 km², 0.6%)**
- **SCL 5 (Bare Soil)**: **70 pixels (0.03 km², 0.2%)**

Rather than predominantly eliminating water or bare soil, the reflectance thresholds overwhelmingly exclude **shadowed terrain**, where low illumination depresses absolute reflectance below 0.10 despite high spectral contrast. A portion (8.0%) represents real snow in deep shadow rejected by the absolute brightness constraint.

---

### 5.5 Model Comparison on Spatially Held-Out Reference Test Blocks
Models were evaluated on **1,443 spatially held-out test pixels** across 5 test blocks (`[43, 52, 55, 62, 69]`) digitized from manual reference polygons (745 snow pixels, 698 non-snow pixels). GroupKFold training was performed across 6 training blocks, threshold tuning was performed on 2 validation blocks, and uncertainty was estimated using 1,000 cluster bootstrap resamples grouped by spatial block:

| Model Architecture | Balanced Accuracy (95% CI) | F1 Snow (95% CI) | IoU Snow (95% CI) | Precision Snow | Recall Snow | Support (Snow / Non-Snow) |
|---|---|---|---|---|---|---|
| **Fixed NDSI (0.40)** | 0.998 [0.994, 1.000] | 0.998 [0.996, 1.000] | 0.996 [0.992, 1.000] | 0.996 | 1.000 | 745 / 698 |
| **Tuned NDSI (0.25)** | 0.994 [0.983, 1.000] | 0.994 [0.988, 1.000] | 0.988 [0.975, 1.000] | 0.988 | 1.000 | 745 / 698 |
| **RF Full (Bands + Indices)** | 0.999 [0.996, 1.000] | 0.999 [0.997, 1.000] | 0.997 [0.994, 1.000] | 0.997 | 1.000 | 745 / 698 |
| **RF Ablation (Raw Bands)** | 0.999 [0.996, 1.000] | 0.999 [0.997, 1.000] | 0.997 [0.994, 1.000] | 0.997 | 1.000 | 745 / 698 |

#### 5.5.1 Full Confusion Matrices (Test Set: 1,443 Pixels)
```
Fixed NDSI (0.40):
                    Pred Non-Snow    Pred Snow
Actual Non-Snow         695              3       (TN = 695, FP = 3)
Actual Snow               0            745       (FN = 0,   TP = 745)

Tuned NDSI (0.25):
                    Pred Non-Snow    Pred Snow
Actual Non-Snow         689              9       (TN = 689, FP = 9)
Actual Snow               0            745       (FN = 0,   TP = 745)

Random Forest (Full Features & Raw Bands Ablation):
                    Pred Non-Snow    Pred Snow
Actual Non-Snow         696              2       (TN = 696, FP = 2)
Actual Snow               0            745       (FN = 0,   TP = 745)
```

![Confusion Matrices](file:///c:/Users/dhruv/MYPROJECTS/HydroSnow/outputs/figures/confusion_matrices_ground_truth.png)  
*Figure 5: Confusion matrices evaluated against 1,443 spatially held-out reference test pixels across 5 test blocks.*

#### 5.5.2 Analysis of Model Behavior
1. **Comparable Performance (No Convincing Evidence of RF Superiority)**: Fixed NDSI (0.40) and Random Forest perform almost identically. Out of 1,443 test pixels, the two models differ by only a single false positive pixel (FP=3 for NDSI vs FP=2 for RF). Both achieve perfect recall on the test set (Recall = 1.000, FN = 0). The 95% cluster bootstrap confidence intervals for balanced accuracy ([0.994, 1.000] for NDSI vs [0.996, 1.000] for RF) overlap almost completely. Under standard statistical standards, the evaluation provides no convincing evidence of RF superiority over the physics-based NDSI baseline.
2. **Threshold Tuning Degradation**: The threshold tuning sweep on validation blocks selected $\tau = 0.25$ as optimal for the validation set. However, applying $\tau = 0.25$ to the held-out test blocks tripled false positives from 3 to 9 (Precision decreased from 0.996 to 0.988) without increasing recall (which was already 1.000). This illustrates that tuning empirical thresholds on small validation partitions can lead to threshold over-relaxation, pulling in ambiguous bare rock pixels.
3. **Raw-Bands Ablation**: The ablation model trained solely on raw surface reflectance bands (B02, B03, B04, B08, B11, B12) without precalculated indices (NDSI, NDVI) achieved confusion matrix counts identical to the full model (TN=696, FP=2, FN=0, TP=745; Balanced Accuracy = 0.999). This suggests raw spectral features were sufficient for the selected samples to construct non-linear decision surfaces separating snow from rock using visible and SWIR channels directly without requiring manual index engineering.
4. **Permutation Feature Importance**: In the full RF model, mean drops in balanced accuracy upon feature shuffling were very small due to strong co-linearity and high baseline accuracy: NDVI (+0.00062 ± 0.00021), B02 (+0.00055 ± 0.00028), NDSI (+0.00055 ± 0.00028), B03 (+0.00055 ± 0.00028), B12/B08/B11 (0.00000), and B04 (-0.00035 ± 0.00035).

![Feature Importance](file:///c:/Users/dhruv/MYPROJECTS/HydroSnow/outputs/figures/feature_importance_ground_truth.png)  
*Figure 6: Permutation feature importance on the reference-annotated test set.*

5. **Error Stratification**:
   - **By Elevation**: Classification errors on the test set were confined exclusively to the 4,500–5,000 m elevation band (RF error rate = 0.0063; NDSI error rate = 0.0095). All test pixels in bands below 4,500 m and above 5,000 m were classified with 0% error.
   - **By NDSI**: For RF, the two false positive pixels fell within the intermediate NDSI range of $(0.2, 0.4]$ (error rate = 0.286), where bare rock exhibited elevated visible brightness. For NDSI 0.40, the three false positives fell within $(0.4, 0.6]$ (error rate = 0.500) where slightly bright rock surpassed the fixed 0.40 threshold.

![RF Snow Map](file:///c:/Users/dhruv/MYPROJECTS/HydroSnow/outputs/figures/rf_snow_map_ground_truth_2024-01-19.png)  
*Figure 7: Basin-wide snow-cover prediction map generated by the reference-trained Random Forest model for 19 January 2024.*

#### 5.5.3 Contrast with Preliminary Pseudo-Label Agreement Experiment
Prior to manual reference annotation, an exploratory evaluation was performed on 6,000 pseudo-labeled test pixels generated directly by the NDSI rule. That preliminary experiment yielded 1.000 across all metrics and a permutation importance drop of 0.4991 when NDSI was permuted. That experiment demonstrated **algorithmic rule imitation** (the model learning to reproduce its own training formula) rather than physical classification accuracy. In contrast, the current evaluation on 1,443 hand-digitized reference pixels represents true empirical validation against human-interpreted spectral signatures.

---

## 6. Discussion

### 6.1 "Observed Snow-Cover Change" vs "Snowmelt Volume"
In cryospheric literature, remote sensing studies occasionally conflate reductions in optical snow-covered area with "melt volume." We explicitly avoid this interpretation. Optical satellite sensors observe surface reflectance; a loss of snow area represents **observed snow-cover change**, which incorporates sublimation, wind redistribution, snowpack metamorphism, and canopy interception recovery in addition to true ablation. Furthermore, differences in cloud masking between dates (such as the 2.4% cloud-masked area on March 19) introduce observational boundaries that must be isolated via common footprint analysis.

### 6.2 Influence of Processing Baseline Offsets
Starting with Sentinel-2 Processing Baseline 04.00, ESA introduced an additive offset of -1000 DN (-0.1 in surface reflectance). If uncorrected, surface reflectance is shifted by +0.10. For thin or mixed snow where true green reflectance is 0.30 and SWIR is 0.10, the true NDSI is:
$$\text{NDSI}_{\text{true}} = \frac{0.30 - 0.10}{0.30 + 0.10} = \frac{0.20}{0.40} = 0.50 \quad (\text{Classified as Snow})$$
If uncorrected, reflectances become 0.40 and 0.20:
$$\text{NDSI}_{\text{uncorrected}} = \frac{0.40 - 0.20}{0.40 + 0.20} = \frac{0.20}{0.60} = 0.33 \quad (\text{Misclassified as Non-Snow})$$
Thin snow falls below the 0.40 threshold and disappears from the classified area. Accounting for baseline metadata is a non-negotiable prerequisite for automated STAC processing.

---

## 7. Scientific Limitations

1. **Same-Image Visual Interpretation**: Reference annotations were digitized by visual photointerpretation of the same Sentinel-2 imagery (using false-color and true-color composites) rather than in-situ field measurements, snow pillows, or independent sub-meter aerial photography. While NDSI layers were hidden during labeling, visual contrast in high-altitude terrain remains subject to human interpreter subjectivity.
2. **Limited Reference Sample Size & Class Diversity**: The evaluation dataset comprises 108 polygons (4,392 total pixels across 13 blocks; 1,443 test pixels across 5 blocks). Although balanced by polygon count (54 snow, 54 non-snow), the test partition does not contain samples of open water bodies or dense valley conifer forest, focusing predominantly on alpine rock, scree, ridge crests, and snowfields.
3. **Spatial Autocorrelation**: Pixels rasterized from contiguous polygons exhibit spatial autocorrelation. While GroupKFold block splitting prevents cross-block contamination, within-block variance is constrained, which explains why both NDSI and RF achieve high scores (>0.99).
4. **Training Pixel Class Imbalance**: In the training partition, the 55 digitized polygons rasterized to 1,814 snow pixels and 323 non-snow pixels (an approximate 5.6:1 ratio), due to snow polygons encompassing larger contiguous extents than fragmented rock outcrops.
5. **Validation Tuning Sensitivity**: The validation partition (2 blocks, 812 pixels) was relatively small, resulting in a tuned threshold of 0.25 that over-relaxed the decision boundary on the test set.
6. **Topographic Shadowing**: In the January 19 scene, solar elevation was 33.8° (solar zenith 56.2°), causing 27.1% of the basin to fall into cast shadow (SCL class 2). Low illumination depresses absolute reflectance below standard thresholds, creating classification uncertainty.
7. **Threshold Uncertainty**: Sweeping NDSI thresholds from 0.20 to 0.60 yields an FSCA range of 30.9% to 39.4% on Jan 19, indicating an intrinsic threshold uncertainty envelope of approximately ±4 to 5 percentage points.
8. **Geographic and Seasonal Boundaries**: Results are strictly verified for the Upper Beas Basin during the 2023–2024 winter and early spring seasons. Model weights and empirical thresholds should not be assumed to generalize across the Greater Himalaya, monsoon-affected snowpacks, or heavily debris-covered glacier tongues without local re-calibration.
9. **Cautious Interpretation of Confidence Intervals**: Although 1,000 cluster bootstrap resamples were computed, only 5 of the 15 designated test blocks contained evaluated reference pixels (1,443 pixels across blocks 43, 52, 55, 62, 69). Bootstrapping 1,000 times resamples among these 5 spatial clusters and does not generate additional independent geographical observations. The confidence intervals should therefore be interpreted cautiously rather than as evidence of broad spatial invariance.

---

## 8. Implemented Pipeline vs. Conceptual Future Work

| Component | Implemented in HydroSnow AI (Verified) | Conceptual Future Extension (Hydrological Coupling) |
|---|---|---|
| **Snow Mapping** | 20 m NDSI + RF with block CV on Sentinel-2 L2A | Fractional snow cover sub-pixel spectral unmixing (MESMA) |
| **Cloud Mitigation** | SCL strict + snow-aware multi-temporal footprint | Spatiotemporal gap-filling using spatial interpolation / PMW |
| **Terrain Coupling** | Copernicus DEM 30 m hypsometric stratification (500 m) | Slope, aspect, solar radiation index & terrain shading modeling |
| **Validation** | 72-block GroupKFold + 1000 cluster bootstrap CIs | In-situ snow pillow / AWS snow depth station assimilation |
| **Hydrology Coupling** | Observed snow-cover area change ($km²$) | Temperature-index Snowmelt Runoff Model (SRM) / Degree-Day |
| **Data Assimilation** | Static multi-temporal state tracking | Ensemble Kalman Filter (EnKF) assimilating SWE and runoff |
| **Runoff Prediction** | Out of scope (honest boundary) | Daily streamflow discharge simulation ($m³/s$) for Beas at Thalout |

---

## 9. Conclusion
The **HydroSnow AI** prototype demonstrates an end-to-end, reproducible pipeline for satellite snow-cover mapping in the Western Himalaya. By leveraging Earth Search STAC COG streaming, strict radiometric baseline compensation, 20 m grid harmonization, and spatial-block cross-validation on 108 hand-annotated reference polygons, the system provides rigorous empirical verification. The findings demonstrate that while Random Forest accurately learns spectral decision boundaries directly from raw bands, its performance is practically indistinguishable from the fixed physical NDSI baseline (differing by only 1 false positive pixel across 1,443 test pixels with overlapping confidence intervals). Furthermore, empirical threshold tuning on small validation sets can degrade precision. These insights emphasize the value of transparent, reproducible evaluation frameworks over uncritical machine learning adoption in alpine remote sensing.

---

## 10. References
1. Dozier, J. (1989). Spectral signature of alpine snow cover from the Landsat Thematic Mapper. *Remote Sensing of Environment*, 28, 9-22.
2. Hall, D. K., Riggs, G. A., & Salomonson, V. V. (2002). MODIS snow-cover products. *Remote Sensing of Environment*, 83(1-2), 181-194.
3. Riggs, G. A., Hall, D. K., & Román, M. O. (2016). *MODIS Snow Products Collection 6 User Guide*. National Snow and Ice Data Center (NSIDC).
4. Gascoin, S., et al. (2019). The snow detector (Theia snow collection): Sentinel-2 high-resolution snow cover maps. *Earth System Science Data*, 11(2), 493-514.
5. Martinec, J. (1975). Snowmelt-runoff model for stream flow forecasts. *Nordic Hydrology*, 6(3), 145-154.
6. European Space Agency (ESA). (2021). *Sentinel-2 Processing Baseline 04.00 Transition Note*. ESA Technical Document.
7. Element 84. (2024). *Earth Search STAC API: Open Sentinel-2 and Landsat Catalog on AWS*. Element 84 Documentation.
