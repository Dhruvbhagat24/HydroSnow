# STATUS.md — HydroSnow AI Research Prototype

**Last updated**: 2026-11-24T12:40:00+05:30  
**Environment**: Windows 11, Python 3.11.9 (`.venv`), VS Code, Git 2.48.1  
**Study Area**: Upper Beas Basin, Himachal Pradesh (MGRS Tile `43SFR`, EPSG:32643 UTM 43N)  
**Primary Sensor**: Sentinel-2B MSI Level-2A (Earth Search STAC / AWS S3 COGs)  
**DEM**: Copernicus DEM GLO-30 (30 m reprojected to 20 m metric grid)  
**Framing**: Independent student prototype inspired by HydroRS themes. No ISRO endorsement or involvement.

---

## 1. Phase Status Summary

| Phase | Description | Status | Verification & Artifacts |
|---|---|---|---|
| **0** | Environment & Setup | **COMPLETED+TESTED** | Python 3.11 venv, requirements frozen, VS Code setup |
| **1** | STAC Search & Scene Selection | **COMPLETED+TESTED** | Earth Search STAC queried; 491 candidates filtered; 3 dates ranked and selected |
| **2** | Windowed Fetch & Caching | **COMPLETED+TESTED** | Windowed COG reads on AWS S3 (`AWS_NO_SIGN_REQUEST=YES`); 7 bands cached with JSON provenance |
| **3** | Preprocessing & Reflectance | **COMPLETED+TESTED** | Baseline 05.10 offset (-1000) applied; physical range sanity asserted; 20 m grid aligned; SCL masked |
| **4** | NDSI Baseline & Sensitivity | **COMPLETED+TESTED** | MODIS-heritage thresholds applied; sensitivity curves (0.20–0.60) generated; GeoTIFF rasters exported |
| **5** | Annotation Helper Export | **COMPLETED+TESTED** | QGIS annotation layers exported (RGB, false-colour, blocks.gpkg, labels.gpkg); zero NDSI layers in helper |
| **6** | Random Forest & Model Comparison | **EXPLORATORY** | Polygons < minimum count; evaluated with pseudo-labels (NDSI-derived) and marked EXPLORATORY; GroupKFold & 1000 cluster bootstrap CIs executed |
| **7** | Temporal Snow-Cover Change | **COMPLETED+TESTED** | Pairwise change classified over common valid footprint (961.0 km²); class sum = footprint asserted |
| **8** | Terrain Elevation-Band Analysis | **COMPLETED+TESTED** | Copernicus DEM aligned to 20 m; FSCA by 500 m elevation bands computed across all 3 dates |
| **9** | Comprehensive Research Report | **COMPLETED+TESTED** | `outputs/report/report.md` generated with programmatic data integration |
| **10** | Optional Streamlit Dashboard | **COMPLETED+TESTED** | `app.py` created for interactive geospatial exploration |

---

## 2. Test Suite Status (`tests/test_core.py`)

- **Execution Command**: `.venv\Scripts\python.exe -m pytest tests/test_core.py -v`
- **Result**: `32 passed in 1.85s` (100% pass rate)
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

---

## 3. Real Pipeline Execution Metrics

### A. Sentinel-2 L2A Acquisition (MGRS `43SFR`, Orbit R019 equivalent, Baseline `05.10`)
| Date | Scene ID | Cloud Cover (%) | Scene FSCA (%) | Common Footprint FSCA (%) | Common SCA (km²) |
|---|---|---|---|---|---|
| **2024-01-19** | `S2B_T43SFR_20240119T053143_L2A` | 0.05% | 35.8% | 36.5% | 350.9 km² |
| **2024-03-09** | `S2B_T43SFR_20240309T053132_L2A` | 0.02% | 79.4% | 79.6% | 764.9 km² |
| **2024-03-19** | `S2B_T43SFR_20240319T053111_L2A` | 1.19% | 73.8% | 73.8% | 709.3 km² |

### B. Observed Snow-Cover Change (over Common Footprint: 961.0 km² / 2,402,381 pixels)
- **Period 1 (2024-01-19 to 2024-03-09, Post-storm accumulation)**:
  - Snow gain: 429.0 km² (43.6%)
  - Persistent snow: 353.0 km² (35.8%)
  - Persistent snow-free: 202.8 km² (20.6%)
  - Snow loss: 0.1 km² (0.0%)
- **Period 2 (2024-03-09 to 2024-03-19, Early spring transition)**:
  - Persistent snow: 708.1 km² (73.7%)
  - Persistent snow-free: 194.8 km² (20.3%)
  - Snow loss: 56.8 km² (5.9%)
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

### D. Model Comparison & Bootstrap Evaluation on Test Blocks [EXPLORATORY]
| Method | Balanced Accuracy (95% CI) | F1 Snow (95% CI) | IoU Snow (95% CI) | Status |
|---|---|---|---|---|
| **NDSI fixed (0.40)** | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | Baseline |
| **NDSI tuned (0.25)** | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | Tuned on Train/Val |
| **RF full features** | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | EXPLORATORY (Imitation) |
| **RF ablation (raw)** | 1.000 [0.999, 1.000] | 1.000 [0.999, 1.000] | 1.000 [0.999, 1.000] | EXPLORATORY (Imitation) |

*Notice: RF permutation importance demonstrates that NDSI contributes >99% of model accuracy on pseudo-labels, verifying that machine learning models trained on heuristic labels merely mimic the rule rather than discovering independent spectral truth.*
