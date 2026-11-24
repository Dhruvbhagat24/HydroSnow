# HydroSnow AI: Satellite Snow-Cover Mapping Prototype

**Author**: Independent Student Research Prototype  
**Date**: November 2026  
**Repository**: `hydrosnow-ai`  
**Disclaimer**: This study is an independent academic prototype inspired by open remote sensing themes. It has no affiliation with, endorsement by, or involvement from the Indian Space Research Organisation (ISRO).

---

## Abstract
Accurate satellite-based monitoring of snow-covered area (SCA) and fractional snow-covered area (FSCA) in the Western Himalaya is essential for seasonal runoff forecasting and water resource management. However, steep topographic shadowing, cloud-snow discrimination, and sensor processing baseline changes create operational uncertainty. This study presents **HydroSnow AI**, a reproducible research pipeline mapping snow cover at 20 m resolution from Sentinel-2 MSI Level-2A imagery across a 961.0 km² study area in the Upper Beas Basin (Himachal Pradesh, India). Leveraging Cloud-Optimized GeoTIFF streaming from Earth Search STAC on AWS, three low-cloud-cover scenes (<1.2% cloud cover) spanning the 2023–2024 season (19 January, 09 March, and 19 March 2024) were processed under Sentinel-2 Processing Baseline 05.10 with verified additive reflectance offsets (-1000 DN) and co-registered to an exact 20 m UTM grid. Multi-date comparison over the 960.95 km² mutual valid footprint revealed that FSCA increased from 36.5% (350.9 km²) on 19 Jan to 79.6% (764.9 km²) on 09 Mar between January and early March, contracting to 73.8% (709.3 km²) on 19 Mar. A manually interpreted reference dataset of 108 hand-digitized polygons (54 snow, 54 non-snow) was evaluated across 1,443 spatially held-out test pixels across 5 blocks using 1,000 cluster bootstrap resamples. The fixed NDSI baseline (0.40) and Random Forest achieved comparable balanced accuracy (0.998 [0.994, 1.000] vs 0.999 [0.996, 1.000]), differing by only 1 false positive pixel with overlapping confidence intervals, providing no convincing evidence of RF superiority. Because evaluated test pixels were concentrated in 5 spatial blocks, cluster bootstrapping across these 5 clusters does not create additional independent geographical observations; confidence intervals should therefore be interpreted cautiously.

---

## Key Pipeline Features

1. **Windowed Cloud Streaming**: Streams Sentinel-2 Level-2A Cloud-Optimized GeoTIFFs (COGs) directly from Earth Search STAC on AWS us-west-2 (`AWS_NO_SIGN_REQUEST=YES`) using windowed HTTP range reads. Zero full-granule downloads.
2. **Processing Baseline Calibration**: Automatically accounts for ESA Sentinel-2 Processing Baseline 04.00+ additive digital offsets ($-1000 \text{ DN} = -0.10$ reflectance).
3. **Harmonized Metric Grid**: Downsamples 10 m visible/NIR bands via $2 \times 2$ block-averaging to align with 20 m SWIR and DEM on an exact $20.0 \text{ m} \times 20.0 \text{ m}$ ($400.0 \text{ m}²$) grid in EPSG:32643 UTM Zone 43N.
4. **NDSI Baseline & Sensitivity**: Operational MODIS-heritage NDSI with green ($\ge 0.10$) and NIR ($\ge 0.11$) cutoffs, backed by full threshold sensitivity sweeps ($\tau \in [0.20, 0.60]$).
5. **Spatial-Block Cross-Validation**: 72 regular blocks ($4,000 \text{ m} \times 4,000 \text{ m}$) with 1-pixel buffer gaps preventing spatial autocorrelation leakage between training and testing partitions.
6. **Reference-Based ML Evaluation**: Evaluated against 108 hand-annotated polygons (54 snow, 54 non-snow) digitized from false/true colour composites with automated layers hidden.
7. **Cluster Bootstrap Resampling**: 1,000 cluster bootstrap resamples grouped by spatial block to derive realistic 95% confidence intervals (noting that resampling among 5 test clusters requires cautious interpretation).
8. **Winter Shadow Robustness Test**: Proves that observed snow gain (+46.56% on mutual shadow-free terrain) is a real physical accumulation event rather than an optical artifact of seasonal shadow clearing.
9. **Hypsometric Stratification**: Couples observations with Copernicus GLO-30 DEM across 500 m elevation bands, revealing a strictly monotonic relative snow-cover decrease.
10. **Interactive Streamlit Dashboard**: Complete offline dashboard (`app.py`) for multi-spectral visualization, elevation hypsometry, and model evaluation.

---

## Quantitative Results Summary

### 1. Sentinel-2 Acquisition & Footprints
- **AOI Dimensions**: $46.7 \text{ km} \times 21.1 \text{ km}$ ($2,336 \times 1,054 \text{ pixels}$).
- **Common 3-Date Footprint**: **960.95 km² (2,402,381 pixels)**.
- **19 Jan 2024**: Sun elevation 33.8°; SCL Cast Shadow 27.1%; Common FSCA **36.5%** (350.9 km²).
- **09 Mar 2024**: Sun elevation 48.6°; SCL Cast Shadow 6.3%; Common FSCA **79.6%** (764.9 km²).
- **19 Mar 2024**: Sun elevation 52.4°; SCL Cast Shadow 5.6%; Common FSCA **73.8%** (709.3 km²).

### 2. Model Comparison on Spatially Held-Out Test Blocks (1,443 Pixels)
| Method | Balanced Accuracy (95% CI) | F1 Snow (95% CI) | IoU Snow (95% CI) | Precision Snow | Recall Snow | Confusion Matrix [TN, FP, FN, TP] |
|---|---|---|---|---|---|---|
| **Fixed NDSI (0.40)** | 0.998 [0.994, 1.000] | 0.998 [0.996, 1.000] | 0.996 [0.992, 1.000] | 0.996 | 1.000 | [695, 3, 0, 745] |
| **Tuned NDSI (0.25)** | 0.994 [0.983, 1.000] | 0.994 [0.988, 1.000] | 0.988 [0.975, 1.000] | 0.988 | 1.000 | [689, 9, 0, 745] |
| **RF Full (Bands+Indices)** | 0.999 [0.996, 1.000] | 0.999 [0.997, 1.000] | 0.997 [0.994, 1.000] | 0.997 | 1.000 | [696, 2, 0, 745] |
| **RF Ablation (Raw Bands)** | 0.999 [0.996, 1.000] | 0.999 [0.997, 1.000] | 0.997 [0.994, 1.000] | 0.997 | 1.000 | [696, 2, 0, 745] |

*Key ML Takeaway: Fixed NDSI (0.40) and Random Forest differ by only a single false positive pixel across 1,443 test pixels (FP=3 vs FP=2). Overlapping 95% bootstrap confidence intervals demonstrate that the evaluation provides no convincing evidence of RF superiority over NDSI. The identical performance of the raw-bands ablation model suggests raw spectral features were sufficient for the selected samples without manual index engineering. Because evaluated test pixels originate from 5 spatial blocks, bootstrapping across these clusters does not create additional geographical observations; CIs should be interpreted cautiously.*

---

## Setup & Verification

### 1. Environment Setup (Windows 11 / PowerShell)

```powershell
# Clone repository
git clone https://github.com/dhruv/hydrosnow-ai.git
cd hydrosnow-ai

# Create and activate Python 3.11 virtual environment
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

### 2. Run Test Suite
The codebase includes an exhaustive 34-test unit test suite verifying numerical correctness, offset application, zero leakage, metric area, and confusion matrices:

```powershell
.venv\Scripts\python.exe -m pytest tests/test_core.py -v
```
*Expected: `34 passed in ~3s` (100% pass rate).*

### 3. Launch Streamlit Dashboard

```powershell
streamlit run app.py
```

---

## Project Structure

```
hydrosnow-ai/
├── config/
│   └── study.yaml                      # AOI bounding box, parameters, thresholds
├── src/hydrosnow/                      # Core Python library
│   ├── acquisition/                    # STAC search and windowed COG streaming
│   ├── preprocessing/                  # Baseline offsets, 2x block downsampling, SCL masking
│   ├── indices/                        # Safe NDSI & NDVI calculations
│   ├── baseline/                       # MODIS-heritage NDSI classification & sweeps
│   ├── labels/                         # Spatial blocking (72 blocks) & QGIS helper export
│   ├── features/                       # Feature matrix engineering
│   ├── ml/                             # Spatial-block GroupKFold Random Forest
│   ├── evaluation/                     # Confusion matrices & cluster bootstrap CIs
│   ├── temporal/                       # Multi-date snow change cross-tabulation
│   └── terrain/                        # Copernicus DEM hypsometry (500 m bands)
├── scripts/
│   ├── run_pipeline.py                 # Pipeline execution runner (Phases 1–8)
│   └── run_rf_and_evaluation.py        # Reference-based RF evaluation runner
├── tests/
│   └── test_core.py                    # 34 automated unit tests
├── app.py                              # Interactive Streamlit dashboard
├── outputs/
│   ├── figures/                        # High-resolution PNG visualisations
│   ├── tables/                         # CSV and JSON metrics & results
│   ├── rasters/                        # GeoTIFF snow maps and DEM
│   └── report/
│       └── report.md                   # Full academic research report
├── FINAL_RESULTS.md                    # Consolidated quantitative findings
├── SCIENTIFIC_AUDIT.md                 # Scientific audit & compliance review
├── INTERVIEW_FACTS.md                  # High-density revision factsheet
├── INTERVIEW_QUESTIONS.md              # 42 technical questions & defensible answers
├── STATUS.md                           # Live project execution status
└── README.md                           # Project documentation
```

---

## References
1. Dozier, J. (1989). Spectral signature of alpine snow cover from the Landsat Thematic Mapper. *Remote Sensing of Environment*, 28, 9-22.
2. Hall, D. K., Riggs, G. A., & Salomonson, V. V. (2002). MODIS snow-cover products. *Remote Sensing of Environment*, 83(1-2), 181-194.
3. Riggs, G. A., Hall, D. K., & Román, M. O. (2016). *MODIS Snow Products Collection 6 User Guide*. National Snow and Ice Data Center (NSIDC).
4. Gascoin, S., et al. (2019). The snow detector (Theia snow collection): Sentinel-2 high-resolution snow cover maps. *Earth System Science Data*, 11(2), 493-514.
5. European Space Agency (ESA). (2021). *Sentinel-2 Processing Baseline 04.00 Transition Note*. ESA Technical Document.
6. Element 84. (2024). *Earth Search STAC API: Open Sentinel-2 and Landsat Catalog on AWS*. Element 84 Documentation.
