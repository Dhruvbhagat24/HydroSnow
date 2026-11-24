# HydroSnow AI: High-Density Technical Factsheet & Revision Sheet

**Project Framing**: Independent student research prototype inspired by open remote sensing themes. No ISRO endorsement or involvement.  
**Target Basin**: Upper Beas Basin, Himachal Pradesh, Western Himalaya (MGRS Tile: `43SFR`, EPSG:32643 UTM Zone 43N).

---

## 1. Core Geography & Dimensions
- **Bounding Box**: `[77.0° E, 32.1° N]` to `[77.6° E, 32.6° N]` (46.7 km east-west × 21.1 km north-south).
- **Elevation Range**: 1,655 m (valley floor near Thalout/Pandoh) to 6,170 m a.s.l. (Pir Panjal ridgeline) via Copernicus DEM GLO-30.
- **Metric UTM Grid**: $2,336 \text{ rows} \times 1,054 \text{ cols} = 2,462,144 \text{ total pixels}$.
- **Metric Pixel Resolution**: Exactly $20.0 \text{ m} \times 20.0 \text{ m}$ ($400.0 \text{ m}²$ area per pixel).
- **Scene Footprints**:
  - Jan 19: 984.86 km² (2,462,142 valid pixels; 2 border nodata).
  - Mar 09: 984.85 km² (2,462,118 valid pixels; 26 border nodata).
  - Mar 19: 960.96 km² (2,402,408 valid pixels; 59,736 masked pixels, 2.4% cloud).
- **Common 3-Date Valid Footprint**: Exactly **960.95 km² (2,402,381 pixels)**.

---

## 2. Sensor, Baseline & Geometry Parameters
- **Sensor**: Sentinel-2B Multi-Spectral Instrument (MSI) Level-2A surface reflectance.
- **Catalog**: Earth Search STAC (`sentinel-2-c1-l2a`) on AWS us-west-2 (`AWS_NO_SIGN_REQUEST=YES`). Zero full-granule downloads.
- **ESA Processing Baseline**: `05.10` across all three dates.
- **Digital Offset Formula**: $\rho = \frac{DN - 1000}{10000}$ (applies additive offset of $-1000 \text{ DN} = -0.10$ reflectance).
- **10 m to 20 m Harmonization**: $2 \times 2$ block-average downsampling:
  $$\rho_{20m}(i, j) = \frac{1}{4} \sum_{u=0}^1 \sum_{v=0}^1 \rho_{10m}(2i+u, 2j+v)$$
- **Acquisition Ephemeris**:
  - **19 Jan 2024**: Granule `S2B_T43SFR_20240119T053143_L2A`; Sun Elevation **33.8°** (Zenith: 56.2°); Sun Azimuth 154.5°; AOI Cloud 0.05%; SCL Cast Shadow **27.1%**.
  - **09 Mar 2024**: Granule `S2B_T43SFR_20240309T053132_L2A`; Sun Elevation **48.6°** (Zenith: 41.4°); Sun Azimuth 144.1°; AOI Cloud 0.02%; SCL Cast Shadow **6.3%**.
  - **19 Mar 2024**: Granule `S2B_T43SFR_20240319T053111_L2A`; Sun Elevation **52.4°** (Zenith: 37.6°); Sun Azimuth 139.7°; AOI Cloud 1.19%; SCL Cast Shadow **5.6%**.

---

## 3. Mathematical Formulas
- **NDSI**:
  $$\text{NDSI} = \frac{\rho_{\text{Green}} - \rho_{\text{SWIR1.6}}}{\rho_{\text{Green}} + \rho_{\text{SWIR1.6}}} = \frac{\text{B03} - \text{B11}}{\text{B03} + \text{B11}}$$
- **NDVI**:
  $$\text{NDVI} = \frac{\rho_{\text{NIR}} - \rho_{\text{Red}}}{\rho_{\text{NIR}} + \rho_{\text{Red}}} = \frac{\text{B08} - \text{B04}}{\text{B08} + \text{B04}}$$
- **MODIS-Heritage Snow Decision Rule**:
  $$\text{Snow} = (\text{NDSI} \ge 0.40) \land (\rho_{\text{NIR}} \ge 0.11) \land (\rho_{\text{Green}} \ge 0.10) \land \text{Valid}$$
- **Balanced Accuracy**:
  $$\text{Balanced Accuracy} = \frac{\text{Recall}_{\text{Snow}} + \text{Recall}_{\text{Non-Snow}}}{2} = \frac{1}{2}\left(\frac{TP}{TP+FN} + \frac{TN}{TN+FP}\right)$$
- **Intersection over Union (IoU / Jaccard)**:
  $$\text{IoU} = \frac{TP}{TP + FP + FN}$$
- **F1 Score (Dice)**:
  $$\text{F1} = \frac{2 \cdot TP}{2 \cdot TP + FP + FN}$$
- **Cluster Bootstrap**: Resample spatial blocks with replacement 1,000 times; compute metric on aggregated pixels of resampled blocks; 95% CI from 2.5th and 97.5th percentiles. *Caution*: Because evaluated test pixels originate from 5 spatial blocks, resampling among 5 clusters does not create additional independent geographical observations; CIs should therefore be interpreted cautiously.

---

## 4. Key Quantitative Results

### A. Snow-Cover Dynamics (Common 960.95 km² Footprint)
- **19 Jan 2024**: FSCA = **36.5%** (350.9 km² SCA).
- **09 Mar 2024**: FSCA = **79.6%** (764.9 km² SCA).
- **19 Mar 2024**: FSCA = **73.8%** (709.3 km² SCA).

### B. Two-Date Transitions
- **Period 1 (19 Jan → 09 Mar; 984.85 km² Footprint)**:
  - Snow Gain: **429.03 km²** (43.56%).
  - Persistent Snow: **352.97 km²** (35.84%).
  - Persistent Snow-Free: **202.75 km²** (20.59%).
  - Observed Snow Loss: **0.09 km²** (<0.01%).
- **Period 2 (09 Mar → 19 Mar; 960.95 km² Footprint, Strict Mask)**:
  - Persistent Snow: **708.13 km²** (73.69%).
  - Observed Snow Loss: **56.81 km²** (5.91%).
  - Persistent Snow-Free: **194.75 km²** (20.27%).
  - Snow Gain: **1.26 km²** (0.13%).

### C. Shadow Robustness Test (709.62 km² Mutual SCL != 2)
- **19 Jan FSCA**: 33.67% (238.96 km²).
- **09 Mar FSCA**: 80.23% (569.35 km²).
- **Snow Gain on Shadow-Free Terrain**: **330.42 km² (46.56%)** vs 43.56% on full footprint.
- **Physical Interpretation**: The January-to-March snow gain is **not** an optical artifact of shadow clearing. It persists strongly (>46%) on slopes illuminated during both dates.

### D. Monotonic Relative Snow Loss (09 Mar → 19 Mar)
- 1,500–2,000 m: **71.5%** loss (0.58 of 0.81 km² initial snowpack).
- 2,000–2,500 m: **57.1%** loss (3.78 of 6.62 km² initial snowpack).
- 2,500–3,000 m: **21.1%** loss (5.35 of 25.40 km²).
- 3,000–3,500 m: **9.3%** loss (10.65 of 115.01 km²).
- 3,500–4,000 m: **8.4%** loss (12.06 of 145.33 km²).
- 4,000–4,500 m: **7.2%** loss (12.83 of 182.68 km²).
- 4,500–5,000 m: **5.2%** loss (10.00 of 201.44 km²).
- 5,000–5,500 m: **1.6%** loss (1.39 of 89.60 km²).
- 5,500–6,000 m: **1.1%** loss (0.15 of 14.50 km²).
- \>6,000 m: **0.0%** loss (0.00 of 0.30 km²).

---

## 5. Reconciliations & Discrepancies Explained

### Reconciliation 1: The 15,602 Pixels vs +0.16 Percentage Points Mismatch
- **Why did unmasking 15,602 pixels (6.24 km²) only shift FSCA by +0.16 percentage points?**
- Because unmasking expands **both** the numerator and the denominator:
  - Strict mask: $\frac{1,773,348 \text{ snow}}{2,402,408 \text{ valid}} = 73.815\%$
  - Snow-aware mask: $+15,425 \text{ snow}, +15,602 \text{ valid} \rightarrow \frac{1,788,773}{2,418,010} = 73.976\%$
  - Net shift: $+0.161 \text{ percentage points}$.

### Reconciliation 2: The 15.70 km² vs 15.98 km² Exclusion Discrepancy
- **Why does the sensitivity sweep report 15.70 km² excluded while the SCL analysis reports 15.98 km²?**
- $15.70 \text{ km}²$ (39,245 px) compares constrained NDSI against **NDSI plus non-negative reflectance** ($\rho \ge 0.0$).
- $15.98 \text{ km}²$ (39,946 px) compares against **completely unconstrained NDSI $\ge 0.40$** without physical sanity filters.
- The 701-pixel discrepancy (0.28 km²) consists of unphysical pixels with negative reflectance that generate unstable index values.
- Breakdown of the 39,946 excluded pixels:
  - SCL 2 (Cast Shadow): **36,430 px (91.2%)**
  - SCL 11 (Snow in Shadow): **3,187 px (8.0%)**
  - SCL 6 (Water): **259 px (0.6%)**
  - SCL 5 (Soil): **70 px (0.2%)**
- Proves thresholds primarily eliminate **deeply shadowed terrain**, not valley water.

---

## 6. Model Evaluation on Manual Reference Labels

### A. Reference Dataset Structure
- **Total Valid Polygons**: **108** (54 snow, 54 non-snow; 109 digitized, 1 self-intersecting polygon FID 79 removed).
- **Digitization Protocol**: False-colour (B12-B08-B04; snow = bright cyan/turquoise) and True-colour (B04-B03-B02). NDSI layers strictly hidden.
- **Split Distribution**:
  - Train: 55 polygons (2,137 px: 1,814 snow, 323 non-snow) across 6 blocks `[13, 18, 21, 26, 31, 32]`.
  - Val: 20 polygons (812 px: 474 snow, 338 non-snow) across 2 blocks `[30, 45]`.
  - Test: 33 polygons (1,443 px: 745 snow, 698 non-snow) across 5 blocks `[43, 52, 55, 62, 69]`.

### B. Confusion Matrices (Test Set: 1,443 Pixels)
```
Fixed NDSI (0.40):                      Random Forest (Full & Raw Bands):
                 Pred Non-Snow  Pred Snow                Pred Non-Snow  Pred Snow
Actual Non-Snow       695            3    Actual Non-Snow     696            2
Actual Snow             0          745    Actual Snow           0          745

Tuned NDSI (0.25):
                 Pred Non-Snow  Pred Snow
Actual Non-Snow       689            9
Actual Snow             0          745
```

### C. Performance Metrics & Cluster Bootstrap 95% CIs
- **Fixed NDSI (0.40)**:
  - Balanced Accuracy: **0.998 [0.994, 1.000]** | Precision: **0.996** | Recall: **1.000** | F1: **0.998 [0.996, 1.000]** | IoU: **0.996 [0.992, 1.000]**
- **Random Forest Full (Bands + Indices)**:
  - Balanced Accuracy: **0.999 [0.996, 1.000]** | Precision: **0.997** | Recall: **1.000** | F1: **0.999 [0.997, 1.000]** | IoU: **0.997 [0.994, 1.000]**
- **Random Forest Ablation (Raw Bands B02–B12 Only)**:
  - Identical to full model (TN=696, FP=2, FN=0, TP=745; Balanced Accuracy = **0.999**).
- **Tuned NDSI (0.25)**:
  - Balanced Accuracy: **0.994 [0.983, 1.000]** | Precision: **0.988** | Recall: **1.000** | F1: **0.994 [0.988, 1.000]** | IoU: **0.988 [0.975, 1.000]**

### D. Critical ML Takeaways
1. **Comparable Performance (No Convincing Evidence of RF Superiority)**:
   - NDSI and RF differ by **only 1 false positive pixel** across 1,443 test pixels (FP=3 vs FP=2).
   - 95% bootstrap confidence intervals overlap completely; the evaluation provides no convincing evidence of RF superiority over NDSI.
2. **Threshold Tuning Degradation**:
   - Tuning on validation blocks selected $\tau = 0.25$, which tripled false positives from 3 to 9 without increasing recall (already 1.000).
3. **Ablation Insight**:
   - Raw bands alone match the full model, suggesting raw spectral features were sufficient for the selected samples without manual index engineering.
4. **Pseudo-Label vs Reference Distinction**:
   - Pseudo-label experiment showed permutation drop of 0.4991 to chance level (0.50), proving algorithmic rule imitation. Reference evaluation represents true empirical testing against human photointerpretation.

---

## 7. Critical Scientific Limitations
1. **Same-image photointerpretation**: Hand annotations derived from Sentinel-2 optical imagery, not in-situ snow pillows or airborne lidar.
2. **108 polygons / 4,392 pixels**: Test partition (1,443 px across 5 blocks) lacks open water bodies or dense valley forests.
3. **Spatial autocorrelation**: Contiguous pixels within polygons inflate accuracy metrics (>0.99).
4. **Class imbalance in training**: 1,814 snow vs 323 non-snow pixels in the training partition.
5. **No hydrological discharge**: Maps surface reflectance area change ($km²$), not streamflow volume ($m³/s$).
6. **Cautious interpretation of bootstrap CIs**: Evaluated test pixels originate from 5 spatial blocks; cluster bootstrapping 1,000 times resamples among 5 geographical clusters and does not create new independent geographical observations. CIs must be interpreted cautiously.
