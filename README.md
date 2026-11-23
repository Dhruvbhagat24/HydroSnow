# HydroSnow AI

Satellite snow-cover mapping pipeline from Sentinel-2 L2A imagery over Himalayan study areas.

> **Independent student prototype** inspired by HydroRS themes. No ISRO involvement or endorsement.

## Features

- **NDSI-based snow classification** with MODIS-heritage parameters
- **Random Forest** classifier with block-wise spatial cross-validation
- **Temporal change analysis** between multiple dates
- **Elevation-band SCA/FSCA** analysis
- **Sensitivity analysis** across NDSI thresholds
- Scientifically honest evaluation with cluster bootstrap confidence intervals

## Setup (Windows + VS Code)

### 1. Create virtual environment

```powershell
cd hydrosnow-ai
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

### 3. VS Code — Select Python interpreter

1. Open the project folder in VS Code
2. Press `Ctrl+Shift+P` → "Python: Select Interpreter"
3. Choose `.venv\Scripts\python.exe`
4. Install recommended extensions: Python, Pylance

### 4. Run tests

```powershell
.venv\Scripts\python.exe -m pytest tests/ -v
```

### 5. Run the pipeline

```powershell
# Phase 1: STAC search and scene selection
.venv\Scripts\python.exe scripts/run_pipeline.py --phase 1

# Phase 2-4: Fetch, preprocess, NDSI baseline (after choosing scenes)
.venv\Scripts\python.exe scripts/run_pipeline.py --phase 2 --aoi <aoi_key> --tile <tile> --dates <date1> <date2>

# Phase 5: Export annotation helper (then label in QGIS)
.venv\Scripts\python.exe scripts/run_pipeline.py --phase 5

# Phase 6+: RF and temporal analysis (after labelling)
.venv\Scripts\python.exe scripts/run_pipeline.py --phase 6
```

## Project Structure

```
config/study.yaml          — Study area and processing configuration
src/hydrosnow/             — Core library (config, CLI)
acquisition/               — STAC search, fetch, scene selection
preprocessing/             — Reflectance, masks, alignment
indices/                   — Spectral indices (NDSI, NDVI)
baseline/                  — NDSI snow classification
labels/                    — Spatial blocks, annotation helpers
features/                  — Feature engineering for ML
ml/                        — Random Forest train/predict
evaluation/                — Metrics, bootstrap CIs, comparison
temporal/                  — Snow-cover change analysis
terrain/                   — Elevation-band analysis
viz/                       — Map and chart visualisations
export/                    — Raster/table/provenance export
tests/                     — Unit tests (synthetic data only)
scripts/run_pipeline.py    — Main pipeline runner
outputs/                   — Figures, rasters, tables, report
```

## Data

- **Primary source**: Earth Search STAC → Sentinel-2 L2A COGs on AWS
- **No sign-in required**: `AWS_NO_SIGN_REQUEST=YES`
- Windowed reads clipped to AOI — no full tile downloads
- Cached under `data/cache/` with provenance JSON

## References

- Hall, D.K., Riggs, G.A., Salomonson, V.V. (2002). MODIS Snow Products. Earth Science Satellite Remote Sensing.
- Riggs, G.A., Hall, D.K., Román, M.O. (2016). MODIS Snow Products User Guide, C6.
