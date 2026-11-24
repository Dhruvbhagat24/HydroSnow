# HydroSnow AI: Comprehensive Technical Interview Questions & Defensible Answers

**Project**: HydroSnow AI (Independent Academic Prototype)  
**Study Area**: Upper Beas Basin, Western Himalaya (MGRS `43SFR`, EPSG:32643 UTM Zone 43N)  
**Framing**: Independent student research prototype inspired by open remote sensing themes. No ISRO endorsement or involvement.

---

## Category 1: Remote Sensing Physics & Sensor Calibration (Q1 – Q8)

### Q1: What is the physical basis of the Normalized Difference Snow Index (NDSI), and why are Green and SWIR bands chosen?
**Answer**: NDSI is based on the distinct spectral signature of snow in the solar reflective spectrum. Pure snow exhibits very high reflectance in the visible wavelengths (specifically Green, ~560 nm; Sentinel-2 Band 3) due to low absorption by ice grains and strong multiple scattering, whereas it exhibits strong absorption in the shortwave infrared wavelengths (specifically SWIR-1, ~1610 nm; Sentinel-2 Band 11) where ice is moderately to strongly absorbing. In contrast, cloud water droplets and ice clouds maintain relatively high SWIR reflectance, and bare soil/rock exhibits low to moderate visible reflectance with rising SWIR reflectance. The normalized ratio $\text{NDSI} = (\rho_{\text{Green}} - \rho_{\text{SWIR}}) / (\rho_{\text{Green}} + \rho_{\text{SWIR}})$ maximizes the contrast between snow and non-snow surfaces while mitigating first-order illumination and topographic shading effects.

### Q2: Why does the baseline NDSI threshold require auxiliary Near-Infrared (NIR) and Green reflectance thresholds?
**Answer**: While NDSI isolates snow effectively, dark surfaces—such as deep water bodies, cast shadows, and wet soil—can produce high or noisy NDSI values because their reflectances in both Green and SWIR are very low (e.g., $<0.05$). Small absolute differences or sensor noise in the denominator can cause the ratio to exceed 0.40. To prevent water and deep cast shadow from being classified as snow, MODIS-heritage algorithms (Hall et al., 2002; Riggs et al., 2016) enforce absolute brightness cutoffs: $\rho_{\text{NIR}} \ge 0.11$ (Band 8) and $\rho_{\text{Green}} \ge 0.10$ (Band 3). Because water absorbs strongly in NIR, $\rho_{\text{NIR}} \ge 0.11$ eliminates clear open water.

### Q3: What is the Sentinel-2 Processing Baseline 04.00+ digital offset, and what happens if you fail to apply it?
**Answer**: Starting with Processing Baseline 04.00 in January 2022 (and continuing through 05.10), ESA introduced a digital offset of $-1000 \text{ DN}$ to the L2A BOA surface reflectance products to accommodate negative surface reflectances caused by atmospheric correction over dark targets. The physical reflectance conversion formula is $\rho = (DN - 1000) / 10000$. If this offset is omitted, calculated reflectances are artificially shifted upward by $+0.10$. For a typical mixed snow/rock pixel where true reflectances are $\rho_{\text{Green}} = 0.30$ and $\rho_{\text{SWIR}} = 0.10$, the true NDSI is $(0.30 - 0.10)/(0.30 + 0.10) = 0.50$ (snow). Without the offset, reflectances become $0.40$ and $0.20$, resulting in an uncorrected NDSI of $(0.40 - 0.20)/(0.40 + 0.20) = 0.33$, misclassifying thin snow as bare ground.

### Q4: Why can reflectance values in Level-2A products be negative or exceed 1.0?
**Answer**: Sentinel-2 Level-2A surface reflectance is produced by Sen2Cor via atmospheric correction. Over dark surfaces or deep shadows with strong Rayleigh scattering and path radiance over-subtraction, corrected BOA surface reflectance can mathematically drop below zero (hence ESA's $-1000 \text{ DN}$ offset buffer). Conversely, values can exceed 1.0 due to non-Lambertian forward scattering (specular reflection or glint off ice/crusted snow) and uncorrected steep topographic illumination facing the sun at low local solar zenith angles. In HydroSnow AI, we assert that $>96.3\%$ of valid pixels lie within $[-0.05, 1.20]$ and filter unphysical negatives before ratio calculations.

### Q5: How did you harmonize 10 m and 20 m Sentinel-2 bands onto a common grid?
**Answer**: Sentinel-2 MSI provides Bands 2, 3, 4, and 8 at 10 m spatial resolution, while Bands 11, 12, and the SCL scene classification layer are provided at 20 m resolution. To avoid hallucinating spatial details in the 20 m bands, we downsampled the 10 m bands to 20 m using $2 \times 2$ block-averaging (area-weighted mean):
$$\rho_{20m}(i, j) = \frac{1}{4} \sum_{u=0}^1 \sum_{v=0}^1 \rho_{10m}(2i+u, 2j+v)$$
This preserves the exact physical radiometric energy flux and establishes an aligned $20.0 \text{ m} \times 20.0 \text{ m}$ grid ($400.0 \text{ m}²$ pixel area) with dimensions $2,336 \times 1,054$ in EPSG:32643 UTM Zone 43N.

### Q6: How does solar elevation geometry affect Himalayan snow mapping in January versus March?
**Answer**: In the Upper Beas Basin, winter solar elevation on 19 January was only **33.8°** (solar zenith: 56.2°), causing deep cast shadows across northwest-facing slopes that covered **27.1%** of the basin (SCL class 2). By 09 March and 19 March, solar elevation increased to **48.6°** and **52.4°** (zenith: 41.4° and 37.6°), reducing cast shadow to **6.3%** and **5.6%**. In low-elevation winter imagery, low irradiance in shadow depresses absolute reflectance below the 0.10 threshold, causing snow in shadow to be missed unless specifically audited.

### Q7: In the false-colour composite (B12-B08-B04), what colour does snow appear, and why?
**Answer**: In the SWIR-NIR-Red false-colour composite (Band 12 in Red channel, Band 8 in Green channel, Band 4 in Blue channel), snow appears **bright cyan/turquoise**. This occurs because ice absorbs strongly in SWIR Band 12 (depressing the Red channel) while scattering intensely in NIR Band 8 (strong Green channel) and Red Band 4 (strong Blue channel). Combining Green and Blue creates bright cyan. In contrast, bare rock and soil appear brownish-gray, vegetation appears reddish, and clear water appears black or dark navy.

### Q8: What is the spatial resolution and vertical reference of the Copernicus DEM GLO-30?
**Answer**: Copernicus DEM GLO-30 provides a 1 arc-second (~30 m) digital elevation model derived from WorldDEM radar interferometry. Its vertical datum is the EGM2008 geoid. In HydroSnow AI, GLO-30 was reprojected and resampled using bilinear interpolation onto the 20 m EPSG:32643 metric grid, spanning 1,655 m in the Beas gorge to 6,170 m a.s.l. along the Pir Panjal divide.

---

## Category 2: Cloud Masking & Quality Assessment (Q9 – Q14)

### Q9: Which Sentinel-2 Scene Classification Layer (SCL) classes are masked under your strict masking protocol?
**Answer**: The strict mask excludes classes 0 (No Data), 1 (Defective Pixel), 3 (Cloud Shadow), 8 (Cloud Medium Probability), 9 (Cloud High Probability), and 10 (Thin Cirrus). SCL classes 2 (Cast Shadow) and 7 (Unclassified) are retained in the valid mask but audited separately to prevent topographic shadows from biasing the valid observation footprint.

### Q10: How does cirrus cloud spectral behavior differ from snow, and how is it handled?
**Answer**: Cirrus clouds are composed of thin ice crystals high in the upper troposphere. While optically thin in visible bands, they reflect solar radiation in the 1.375 µm cirrus absorption band (Sentinel-2 Band 9), where water vapor in the lower atmosphere completely absorbs surface reflection. Sen2Cor flags these as SCL class 10. In HydroSnow AI, class 10 is strictly excluded from the snow calculation to prevent high cirrus contamination.

### Q11: Explain the arithmetic behind why unmasking 15,602 pixels on March 19 only shifted FSCA by +0.16 percentage points.
**Answer**: On March 19, strict cloud masking removed 59,736 pixels (2.4% of the scene). Snow-aware recovery tested pixels flagged as SCL 8 or 9 with $\text{NDSI} \ge 0.40$ and $\rho_{\text{SWIR}} < 0.18$, unmasking 15,602 pixels (6.24 km²), of which 15,425 pixels (6.17 km²) satisfied snow criteria. 
Under the strict mask:
$$\text{FSCA}_{\text{strict}} = \frac{1,773,348 \text{ snow px}}{2,402,408 \text{ valid px}} = 73.815\%$$
Under snow-aware recovery, the recovered pixels expand both the numerator and the denominator:
$$\text{FSCA}_{\text{recovered}} = \frac{1,773,348 + 15,425}{2,402,408 + 15,602} = \frac{1,788,773}{2,418,010} = 73.976\%$$
The net shift is $73.976\% - 73.815\% = +0.161 \text{ percentage points}$. Recovering 6.17 km² of snow on a scene that was already ~74% snow-covered naturally shifts the ratio only slightly.

### Q12: Why did the threshold sensitivity analysis exclude 39,245 pixels (15.70 km²) on January 19, and what were those pixels?
**Answer**: The 39,245 pixels met the condition $\text{NDSI} \ge 0.40$ with non-negative reflectance ($\rho \ge 0.0$) but failed the MODIS brightness thresholds ($\rho_{\text{NIR}} \ge 0.11$ or $\rho_{\text{Green}} \ge 0.10$). Auditing these excluded pixels against SCL reveals that **91.2% (36,430 px)** were classified as SCL 2 (Cast Shadow) and **8.0% (3,187 px)** as SCL 11 (Snow/Ice in Shadow). Only 0.6% were water and 0.2% were bare soil. This proves that the brightness thresholds predominantly filter out deeply shadowed terrain rather than open water bodies.

### Q13: What explains the 701-pixel (0.28 km²) discrepancy between the 15.70 km² and 15.98 km² exclusion numbers?
**Answer**: The 15.70 km² figure (39,245 pixels) was calculated by comparing constrained NDSI against an NDSI baseline that enforced non-negative reflectance bounds ($\rho \ge 0.0$). The 15.98 km² figure (39,946 pixels) was calculated against a completely unconstrained NDSI $\ge 0.40$ query without non-negative filters. The 701-pixel discrepancy consists of unphysical pixels with negative BOA reflectance where ratio calculations produce noisy or inverted NDSI values.

### Q14: Why do you enforce a "common mutual valid footprint" across multi-temporal comparisons?
**Answer**: If scenes on different dates have different cloud cover or edge no-data margins, comparing raw scene FSCA introduces a moving spatial denominator. For example, if low-elevation cloud cover masks 50 km² of snow-free valley on Date 2, the scene FSCA would artificially spike even if no new snow fell. Computing multi-temporal changes strictly on the intersection of valid pixels ($2,402,381 \text{ pixels} = 960.95 \text{ km}²$) guarantees that every pixel transition is tracked across an identical, static physical footprint.

---

## Category 3: Spatial Statistics & Cross-Validation Rigor (Q15 – Q20)

### Q15: Why is random pixel-based train/test splitting invalid in remote sensing machine learning?
**Answer**: Remote sensing imagery exhibits strong spatial autocorrelation (Tobler's First Law of Geography): neighboring pixels share near-identical topography, illumination, atmospheric path radiance, and land cover. A random train/test pixel split places pixels from the same slope or snow patch into both training and test sets. The model simply memorizes the local spatial context, yielding artificially inflated accuracy metrics (>0.999) that collapse when deployed on new geographic regions.

### Q16: How did you implement spatial-block cross-validation, and how was leakage prevented?
**Answer**: The study area was tessellated into a regular grid of 72 square spatial blocks ($4,000 \text{ m} \times 4,000 \text{ m}$). Blocks were assigned to Training (47 blocks), Validation (10 blocks), and Testing (15 blocks). A 1-pixel buffer gap was enforced between blocks. During training, scikit-learn's `GroupKFold` was configured using spatial block IDs as groups, guaranteeing that no test pixel ever shared a block with training data. Automated assertions (`assert_no_leakage`) verified zero block or pixel overlap.

### Q17: What is cluster bootstrap resampling, and why is it preferred over standard bootstrap?
**Answer**: In standard bootstrap resampling, individual pixels are sampled with replacement, assuming independent and identically distributed (i.i.d.) observations. Because pixels within a spatial block are spatially autocorrelated, standard bootstrap severely underestimates confidence interval width. In **cluster bootstrap**, entire spatial blocks (clusters) are resampled with replacement 1,000 times. All pixels belonging to the resampled blocks are aggregated to recompute balanced accuracy, F1, and IoU. This preserves spatial dependence within blocks and yields realistic 95% confidence intervals. *Crucial methodological caution*: In this evaluation, reference test pixels were concentrated across 5 spatial blocks. Bootstrapping 1,000 times resamples among these 5 clusters and does not create additional independent geographical observations; confidence intervals should therefore be interpreted cautiously.

### Q18: What are the exact polygon and pixel counts across your training, validation, and test splits?
**Answer**: Across 108 valid hand-digitized polygons (54 snow, 54 non-snow; 1 self-intersecting polygon excluded):
- **Training (6 blocks: `[13, 18, 21, 26, 31, 32]`)**: 55 polygons, rasterizing to **2,137 pixels** (1,814 snow, 323 non-snow).
- **Validation (2 blocks: `[30, 45]`)**: 20 polygons, rasterizing to **812 pixels** (474 snow, 338 non-snow).
- **Testing (5 blocks: `[43, 52, 55, 62, 69]`)**: 33 polygons, rasterizing to **1,443 pixels** (745 snow, 698 non-snow).

### Q19: Why is there an apparent class imbalance in training pixels (1,814 snow vs 323 non-snow) despite balanced polygon counts (26 vs 29)?
**Answer**: Hand-digitized snow polygons in alpine terrain encompass large, contiguous snowfields, whereas non-snow polygons in high-altitude terrain frequently represent narrow rocky ridges, scree slopes, or craggy outcrops. Although an equal number of polygons were drawn (26 snow vs 29 non-snow), rasterizing them at 20 m resolution naturally produced more pixels in the expansive snowfields (1,814 px) than in the fragmented rock exposures (323 px). In contrast, the test set was highly balanced at the pixel level: 745 snow vs 698 non-snow.

### Q20: Why did only 13 of the 72 spatial blocks contain reference polygons?
**Answer**: Hand-labeling high-resolution satellite imagery across rugged Himalayan terrain is time-intensive and requires high-contrast features. Polygons were intentionally distributed across 13 representative blocks (6 train, 2 val, 5 test) spanning the entire elevation gradient and diverse terrain types (sunlit snow, deep shadow, ridgelines, and valley floors) to provide robust training and testing without visual guessing in completely uniform terrain.

---

## Category 4: Machine Learning Evaluation & Ablation (Q21 – Q28)

### Q21: What are the confusion matrix results of the Random Forest model versus Fixed NDSI (0.40) on the held-out test set?
**Answer**: Evaluated across 1,443 spatially held-out test pixels (745 actual snow, 698 actual non-snow):
- **Fixed NDSI (0.40)**: $\text{TN}=695, \text{FP}=3, \text{FN}=0, \text{TP}=745$.
  - Balanced Accuracy: **0.998 [0.994, 1.000]** | Precision: **0.996** | Recall: **1.000** | F1: **0.998** | IoU: **0.996**.
- **Random Forest Full Model**: $\text{TN}=696, \text{FP}=2, \text{FN}=0, \text{TP}=745$.
  - Balanced Accuracy: **0.999 [0.996, 1.000]** | Precision: **0.997** | Recall: **1.000** | F1: **0.999** | IoU: **0.997**.

### Q22: Does Random Forest demonstrate statistically significant superiority over Fixed NDSI?
**Answer**: **No.** Out of 1,443 held-out test pixels, the two models differ by exactly **one false positive pixel** (FP=3 for NDSI vs FP=2 for RF). Both models achieve perfect recall (1.000, FN=0). Furthermore, their 95% cluster bootstrap confidence intervals overlap completely ([0.994, 1.000] for NDSI vs [0.996, 1.000] for RF). The evaluation provides no convincing evidence of RF superiority over Fixed NDSI; their performance is practically identical.

### Q23: What happened when the NDSI threshold was tuned on the validation blocks?
**Answer**: Tuning NDSI on the validation partition (2 blocks, 812 pixels) selected an optimal threshold of $\tau = 0.25$. However, when this lower threshold was evaluated on the held-out test blocks, false positives tripled from 3 to 9 ($\text{TN}=689, \text{FP}=9, \text{FN}=0, \text{TP}=745$), dropping precision from 0.996 to 0.988 without improving recall (which was already 1.000). This demonstrates that empirical threshold tuning on small validation sets risks over-relaxing the decision boundary and pulling in bright bare rock.

### Q24: What were the findings of the raw-bands ablation experiment?
**Answer**: The ablation model trained Random Forest solely on raw surface reflectances (B02, B03, B04, B08, B11, B12) without precalculated spectral indices (NDSI, NDVI). It achieved a confusion matrix identical to the full model ($\text{TN}=696, \text{FP}=2, \text{FN}=0, \text{TP}=745$; Balanced Accuracy = 0.999). This suggests raw spectral features were sufficient for the selected samples to construct non-linear decision surfaces directly from visible and SWIR reflectances without requiring manual index engineering.

### Q25: Why did the preliminary pseudo-label experiment yield 1.000 accuracy and a permutation drop of 0.4991?
**Answer**: In the preliminary exploratory phase, the Random Forest model was trained on pseudo-labels generated by the NDSI rule itself. Because the target was mathematically derived from NDSI, the Random Forest model simply learned to imitate the rule. Permuting NDSI dropped balanced accuracy by 0.4991 (reducing model performance from 1.000 to chance level 0.50). This was an exercise in **algorithmic rule imitation**, which confirmed pipeline plumbing but provided zero independent validation until the manual reference labels were evaluated.

### Q26: What was the permutation feature importance on the reference-annotated test set?
**Answer**: On the reference test set, permutation drops in balanced accuracy were small due to high feature co-linearity and near-perfect classification:
- NDVI: $+0.00062 \pm 0.00021$
- B02 (Blue): $+0.00055 \pm 0.00028$
- NDSI: $+0.00055 \pm 0.00028$
- B03 (Green): $+0.00055 \pm 0.00028$
- B12, B08, B11: $0.00000$
- B04 (Red): $-0.00035 \pm 0.00035$

### Q27: In what elevation band did classification errors occur on the test set?
**Answer**: Errors on the test set occurred exclusively in the **4,500–5,000 m elevation band** (RF error rate = 0.0063; NDSI error rate = 0.0095). All test pixels in bands below 4,500 m and above 5,000 m were classified with 0% error. This high-altitude band represents the transition zone between barren rock scree, craggy summits, and snowpack edges where mixed pixels occur.

### Q28: Why do both NDSI and RF achieve such high balanced accuracy (>0.998)?
**Answer**: The high accuracy reflects three factors: (1) high spectral contrast between snow and bare rock in cloud-free Sentinel-2 imagery; (2) spatial autocorrelation within contiguous digitized polygons; and (3) interpreter visual selection bias toward clear, identifiable features during QGIS annotation (avoiding ambiguous mixed pixels).

---

## Category 5: Cryospheric Hydrology & Mountain Dynamics (Q29 – Q35)

### Q29: Why is it scientifically incorrect to describe optical snow-cover decrease as "snowmelt volume"?
**Answer**: Optical satellite sensors measure surface spectral reflectance in two dimensions; they cannot measure snow depth, density, or Snow Water Equivalent (SWE). A decrease in optical snow-covered area represents **observed snow-cover change**, which incorporates sublimation, wind redistribution, metamorphism (grain growth reducing visible reflectance), and canopy interception recovery in addition to true thermal ablation. Converting area directly to runoff volume requires degree-day hydrological modeling, in-situ snow pillows, or radar SWE assimilation.

### Q30: What were the basin-wide snow-cover transitions between 19 January and 09 March 2024?
**Answer**: Over the 984.85 km² 2-date mutual footprint:
- **Snow Gain**: **429.03 km²** (43.56% of basin), reflecting widespread winter storm accumulation.
- **Persistent Snow**: **352.97 km²** (35.84%).
- **Persistent Snow-Free**: **202.75 km²** (20.59%).
- **Observed Snow Loss**: **0.09 km²** (<0.01%).

### Q31: What was the purpose and outcome of the winter shadow robustness check?
**Answer**: Solar elevation on 19 Jan was only 33.8° (27.1% cast shadow) versus 48.6° on 09 Mar (6.3% cast shadow). To verify whether the 429 km² snow gain was an artifact of shadows clearing as the sun rose, we evaluated changes strictly on the **mutual shadow-free footprint** (pixels where $\text{SCL} \neq 2$ on both dates, covering 709.62 km²). On this illuminated footprint, snow gain was **330.42 km² (46.56%)**, which exceeds the 43.56% gain observed on the full footprint. This confirms that snow accumulation was a real physical event, not a shadow clearing artifact.

### Q32: Where was the 202.8 km² of persistent snow-free ground located during Period 1?
**Answer**: The 202.8 km² of persistent snow-free ground was not confined to the valley floor: only 14.4 km² was located below 2,000 m, while **86.3 km²** was located between 2,500 and 3,500 m, and **67.7 km²** between 3,500 and 5,000 m. Because no local micrometeorological or wind measurements were available, we leave the physical exposure mechanisms (e.g., steep rock faces shedding snow or wind scour) unasserted.

### Q33: How does relative snow loss vary with elevation between 09 March and 19 March 2024?
**Answer**: Relative snow loss exhibits a strictly monotonic elevation gradient:
- 1,500–2,000 m: **71.5%** loss (0.58 of 0.81 km² initial snowpack).
- 2,000–2,500 m: **57.1%** loss (3.78 of 6.62 km² initial snowpack).
- 2,500–3,000 m: **21.1%** loss (5.35 of 25.40 km²).
- 3,000–3,500 m: **9.3%** loss (10.65 of 115.01 km²).
- 3,500–4,000 m: **8.4%** loss (12.06 of 145.33 km²).
- 4,000–4,500 m: **7.2%** loss (12.83 of 182.68 km²).
- 4,500–5,000 m: **5.2%** loss (10.00 of 201.44 km²).
- 5,000–5,500 m: **1.6%** loss (1.39 of 89.60 km²).
- 5,500–6,000 m: **1.1%** loss (0.15 of 14.50 km²).
- \>6,000 m: **0.0%** loss.
High temperatures rapidly depleted low-elevation snow, while high-altitude snowpacks remained stable.

### Q34: In which elevation bands was absolute snow loss concentrated during Period 2?
**Answer**: While relative loss was highest at low elevations, **absolute snow loss** was concentrated in the mid-elevation bands between **3,000 m and 4,500 m**, which accounted for **35.6 km² (62.7%)** of all observed snow loss. This occurs because the Upper Beas Basin has a hypsometric maximum in this elevation range, meaning there was far more snowpack surface area exposed to melting.

### Q35: What would be required to couple this snow-cover pipeline into operational streamflow forecasting?
**Answer**: Coupling HydroSnow AI to streamflow forecasting requires: (1) a temperature-index Degree-Day or Energy-Balance Snowmelt Runoff Model (SRM); (2) daily gridded temperature and precipitation lapse rates; (3) snowpack depth and density data to compute SWE; and (4) calibrated hydrological routing for the Beas River discharge at Thalout/Pandoh.

---

## Category 6: System Architecture & Computational Engineering (Q36 – Q42)

### Q36: How does the pipeline stream Sentinel-2 data without downloading full granules?
**Answer**: The pipeline uses Cloud-Optimized GeoTIFF (COG) access via `rasterio` and GDAL's `/vsicurl/` streaming mechanism from Element 84's Earth Search STAC on AWS S3 (`AWS_NO_SIGN_REQUEST=YES`). By querying the STAC metadata for band URLs, `rasterio.open()` performs HTTP range requests to stream only the spatial window corresponding to the Upper Beas AOI bounding box. This eliminated ~15 GB of raw granule downloads, streaming only ~250 MB of cached AOI rasters.

### Q37: What caching and provenance strategy was implemented?
**Answer**: Fetched windowed bands are cached locally under `data/cache/<granule_id>/` as deflate-compressed GeoTIFFs. Each acquisition writes a `provenance.json` recording the STAC query parameters, granule ID, processing baseline, sun angles, cloud fraction, bounding box, CRS, affine transform, timestamp, and SHA-256 hashes of cached assets.

### Q38: How does the codebase ensure reproducibility and catch silent numerical bugs?
**Answer**: The pipeline includes a 34-test unit test suite (`tests/test_core.py`) verifying:
- Zero-denominator NDSI protection (`np.errstate`).
- Offset logic (Baseline 04.00+ offset applied vs legacy offset 0).
- Reflectance physical bounds sanity assertions.
- Metric pixel area verification ($400.0 \text{ m}²$ in EPSG:32643).
- Strict cloud mask exclusions (SCL classes 0, 1, 3, 8, 9, 10 never valid).
- Spatial block leakage verification (zero train/test block or pixel overlap).
- Sum constraints in temporal change matrices (class sums equal mutual valid footprint).
- Explicit Polygon geometry schemas for QGIS annotation layers.

### Q39: What is the purpose of the Streamlit dashboard (`app.py`), and how does it ensure offline reliability?
**Answer**: `app.py` provides an interactive web dashboard for non-technical stakeholders to explore true/false colour imagery, NDSI maps, elevation hypsometry, and machine learning comparisons. To ensure complete offline reliability and zero external API dependencies, the app loads all precomputed rasters, figures, and JSON/CSV tables directly from local cached directories (`outputs/figures/`, `outputs/tables/`).

### Q40: What was the bug with the empty annotation GeoPackage, and how was it resolved?
**Answer**: When exporting the empty `labels.gpkg` for QGIS annotation, Fiona/Pyogrio defaulted to `geometry_type='Unknown'` because the GeoDataFrame contained zero rows. Consequently, QGIS loaded `labels.gpkg` as a tabular attribute sheet rather than a drawable polygon layer. This was resolved by explicitly specifying `geometry_type='Polygon'` during export in `labels/helper_export.py`.

### Q41: What was the bug with polygon FID 79 in QGIS, and how was it handled?
**Answer**: During manual digitizing in QGIS, polygon FID 79 contained a self-intersecting boundary ("bowtie" geometry). When passed to `rasterio.features.rasterize()`, it raised a topological geometry error. Rather than algorithmically modifying user annotations, the polygon was audited and removed, leaving 108 valid polygons (54 snow, 54 non-snow) with clean topological boundaries.

### Q42: What are the three most important takeaways from the HydroSnow AI project?
**Answer**:
1. **Machine Learning Rigor**: The evaluation provided no convincing evidence of RF superiority over the physics-based NDSI baseline on manually interpreted reference labels (differing by only 1 false positive pixel across 1,443 test pixels with overlapping 95% bootstrap CIs). Furthermore, because evaluated test pixels originate from only 5 spatial blocks, bootstrapping across these clusters does not create additional geographical observations; CIs should be interpreted cautiously. Machine learning models in remote sensing frequently function as algorithmic imitators unless evaluated against independent reference labels.
2. **Topographic Shadowing**: Topographic cast shadows (27.1% of the basin in January) represent the primary source of classification uncertainty in winter Himalayan imagery. Proving that snow gain is physical required an explicit shadow-free robustness test.
3. **Radiometric Baselines**: Accounting for sensor processing baselines (e.g., ESA's $-1000 \text{ DN}$ offset) is non-negotiable; omitting offsets shifts surface reflectance upward by $+0.10$, causing thin snow to be systematically misclassified.
