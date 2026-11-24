# STATUS.md — HydroSnow AI Research Prototype

**Last updated**: 2026-11-24T15:20:00+05:30  
**Environment**: Windows 11, Python 3.11.9 (`.venv`), VS Code, Git 2.48.1  
**Study Area**: Upper Beas Basin, Himachal Pradesh (MGRS Tile `43SFR`, EPSG:32643 UTM 43N)  
**Primary Sensor**: Sentinel-2B MSI Level-2A (Earth Search STAC / AWS S3 COGs)  
**DEM**: Copernicus DEM GLO-30 (30 m reprojected to 20 m metric grid)  
**Framing**: Independent student prototype inspired by open remote sensing themes. No ISRO endorsement or involvement.

---

## 1. Phase Status Summary

| Phase | Description | Status | Verification & Artifacts |
|---|---|---|---|
| **0** | Environment & Setup | **COMPLETED+TESTED** | Python 3.11 venv, requirements frozen, VS Code setup |
| **1** | STAC Search & Scene Selection | **COMPLETED+TESTED** | Earth Search STAC queried; 491 candidates filtered; 3 dates ranked and selected |
| **2** | Windowed Fetch & Caching | **COMPLETED+TESTED** | Windowed COG reads on AWS S3 (`AWS_NO_SIGN_REQUEST=YES`); 7 bands cached with JSON provenance |
| **3** | Preprocessing & Reflectance | **COMPLETED+TESTED** | Baseline 05.10 offset (-1000) applied; physical range sanity asserted; 20 m grid aligned; SCL masked |
| **4** | NDSI Baseline & Sensitivity | **COMPLETED+TESTED** | MODIS-heritage thresholds applied; sensitivity curves (0.20–0.60) generated; GeoTIFF rasters exported |
| **5** | Annotation Helper Export | **COMPLETED+TESTED** | QGIS annotation layers exported (RGB, false-colour, blocks.gpkg, labels.gpkg with explicit Polygon geometry); zero NDSI layers in helper |
| **6** | Random Forest & Model Comparison | **COMPLETED+TESTED** | Evaluated against 108 hand-annotated reference polygons (1,443 test pixels across 5 test blocks); GroupKFold & 1000 cluster bootstrap CIs executed |
| **7** | Temporal Snow-Cover Change | **COMPLETED+TESTED** | Pairwise change classified over common valid footprint (961.0 km²); class sum = footprint asserted |
| **8** | Terrain Elevation-Band Analysis | **COMPLETED+TESTED** | Copernicus DEM aligned to 20 m; FSCA by 500 m elevation bands computed across all 3 dates |
| **9** | Comprehensive Research Report | **COMPLETED+TESTED** | `outputs/report/report.md` generated with programmatic data integration |
| **10** | Streamlit Dashboard | **COMPLETED+TESTED** | `app.py` finalized with reference-based evaluation as primary ML result |

---

## 2. Test Suite Status (`tests/test_core.py`)

- **Execution Command**: `.venv\Scripts\python.exe -m pytest tests/test_core.py -v`
- **Result**: `34 passed in ~3s` (100% pass rate)
- **Coverage**:
  - NDSI correctness on known values (snow: 0.88, bare: 0.0, veg: negative)
  - Zero-denominator and NaN propagation handling
  - Processing baseline offset logic (offset 0 vs -1000)
  - Physical reflectance sanity checks
  - Raster alignment via 2x block-mean downsampling
  - Metric pixel area verification (400.0 m² at 20 m UTM)
  - SCL strict invalid mask exclusion (classes 0, 1, 3, 8, 9, 10 never present in valid mask)
  - Spatial block train/test leakage assertion (zero block or pixel overlap)
  - Temporal change classification sum constraint (equals common footprint count)
  - Hand-computed confusion matrix verification against scikit-learn metrics
  - Hand-annotated label validation and 'uncertain' class exclusion from scoring
  - Explicit Polygon geometry schema verification for annotation layers

---

## 3. Real Pipeline Execution Metrics

### A. Sentinel-2 L2A Acquisition (MGRS `43SFR`, Orbit R019 equivalent, Baseline `05.10`)
| Date | Scene ID | Cloud Cover (%) | Scene FSCA (%) | Common Footprint FSCA (%) | Common SCA (km²) |
|---|---|---|---|---|---|
| **2024-01-19** | `S2B_T43SFR_20240119T053143_L2A` | 0.05% | 35.8% | 36.5% | 350.9 km² |
| **2024-03-09** | `S2B_T43SFR_20240309T053132_L2A` | 0.02% | 79.4% | 79.6% | 764.9 km² |
| **2024-03-19** | `S2B_T43SFR_20240319T053111_L2A` | 1.19% | 73.8% | 73.8% | 709.3 km² |

### B. Observed Snow-Cover Change & Shadow Test
- **Period 1 (2024-01-19 to 2024-03-09, Post-storm accumulation; 2-Date Common Footprint: 984.8 km² / 2,462,116 pixels)**:
  - Snow gain: 429.0 km² (43.6%)
  - Persistent snow: 353.0 km² (35.8%)
  - Persistent snow-free: 202.8 km² (20.6%) [Terrain: 86.3 km² at 2500–3500m, 67.7 km² at 3500–5000m; exposure mechanisms unasserted]
  - Snow loss: 0.1 km² (0.0%)
- **Shadow-Free Footprint Test (19 Jan vs 09 Mar on mutual SCL != 2: 709.6 km² / 1,774,056 pixels)**:
  - Jan 19 FSCA: 33.67% (238.9 km²) [Shadowed pixels Jan FSCA: 41.5%] | Mar 09 FSCA: 80.23% (569.4 km²)
  - Snow gain: 330.4 km² (46.56% of shadow-free terrain vs 43.56% full footprint)
  - Persistent snow: 238.9 km² (33.67%) | Persistent free: 140.2 km² (19.76%) | Observed snow loss: 0.03 km² (<0.01%)
  - *Finding: Robustness check confirms observed snow-cover increase is not explained by SCL-flagged shadow.*
- **Period 2 (2024-03-09 to 2024-03-19, Early spring transition; 3-Date Common Footprint: 960.95 km² / 2,402,381 pixels; strict SCL mask)**:
  - Persistent snow: 708.1 km² (73.7%)
  - Persistent snow-free: 194.8 km² (20.3%)
  - Observed snow-cover decrease: 56.8 km² (5.9%) [Relative loss: 71.5% below 2000m*, 57.1% at 2000–2500m*, 21.1% at 2500–3000m, <2% above 5000m (*small initial snowpack)]
  - Snow gain: 1.3 km² (0.1%)

### C. Elevation-Band Snow Distribution (500 m Bands, Copernicus DEM GLO-30)
| Elevation Band (m) | 2024-01-19 FSCA | 2024-03-09 FSCA | 2024-03-19 FSCA |
|---|---|---|---|
| 1500 – 2000 m | 0.0% | 5.3% | 1.5% |
| 2000 – 2500 m | 0.0% | 16.6% | 7.4% |
| 2500 – 3000 m | 5.9% | 40.4% | 32.6% |
| 3000 – 3500 m | 22.9% | 70.5% | 64.3% |
| 3500 – 4000 m | 29.9% | 80.6% | 74.1% |
| 4000 – 4500 m | 36.8% | 90.0% | 83.9% |
| 4500 – 5000 m | 50.2% | 94.1% | 89.8% |
| 5000 – 5500 m | 71.3% | 99.3% | 97.8% |
| 5500 – 6000 m | 77.7% | 99.3% | 98.3% |
| > 6000 m | 99.8% | 100.0% | 100.0% |

### D. Model Comparison & Bootstrap Evaluation on Test Blocks (Manual Reference Labels)
- **Reference Polygons**: 108 valid polygons (54 snow, 54 non-snow; 109 digitized, FID 79 excluded due to self-intersection).
- **Split Distribution**:
  - Train: 55 polygons (2,137 px; 1,814 snow, 323 non-snow) across 6 blocks `[13, 18, 21, 26, 31, 32]`.
  - Validation: 20 polygons (812 px; 474 snow, 338 non-snow) across 2 blocks `[30, 45]`.
  - Test: 33 polygons (1,443 px; 745 snow, 698 non-snow) across 5 blocks `[43, 52, 55, 62, 69]`.

| Method | Balanced Accuracy (95% CI) | F1 Snow (95% CI) | IoU Snow (95% CI) | Precision Snow | Recall Snow | Support (Snow / Non-Snow) | Confusion Matrix (TN, FP, FN, TP) |
|---|---|---|---|---|---|---|---|
| **Fixed NDSI (0.40)** | 0.998 [0.994, 1.000] | 0.998 [0.996, 1.000] | 0.996 [0.992, 1.000] | 0.996 | 1.000 | 745 / 698 | [695, 3, 0, 745] |
| **Tuned NDSI (0.25)** | 0.994 [0.983, 1.000] | 0.994 [0.988, 1.000] | 0.988 [0.975, 1.000] | 0.988 | 1.000 | 745 / 698 | [689, 9, 0, 745] |
| **RF full (bands+indices)** | 0.999 [0.996, 1.000] | 0.999 [0.997, 1.000] | 0.997 [0.994, 1.000] | 0.997 | 1.000 | 745 / 698 | [696, 2, 0, 745] |
| **RF ablation (raw bands)** | 0.999 [0.996, 1.000] | 0.999 [0.997, 1.000] | 0.997 [0.994, 1.000] | 0.997 | 1.000 | 745 / 698 | [696, 2, 0, 745] |

*Key ML Finding: Across 1,443 spatially held-out test pixels, fixed NDSI (0.40) and Random Forest perform comparably (balanced accuracy 0.998 vs 0.999, differing by only a single false positive pixel: FP=3 vs FP=2). 95% bootstrap confidence intervals overlap completely, providing no convincing evidence of RF superiority over NDSI. The identical performance of the raw-bands ablation model suggests raw spectral features were sufficient for the selected samples. Because evaluated test pixels originate from 5 spatial blocks, cluster bootstrapping across these 5 clusters does not create additional independent geographical observations; confidence intervals should therefore be interpreted cautiously. Lowering the threshold to 0.25 on validation blocks degraded test precision by introducing 6 additional false positives on bare ground without increasing recall.*
