# STATUS.md — HydroSnow AI

Last updated: 2026-11-23T23:39 IST

## Phase Status

| Phase | Description | Status |
|-------|------------|--------|
| 0 | Environment setup | COMPLETED+TESTED |
| 1 | STAC search & scene selection | IN PROGRESS |
| 2 | Fetch and cache | NOT STARTED |
| 3 | Preprocessing & reflectance | NOT STARTED |
| 4 | NDSI baseline & sensitivity | NOT STARTED |
| 5 | Annotation helper export | NOT STARTED |
| 6 | RF training & evaluation | NOT STARTED |
| 7 | Temporal change & elevation | NOT STARTED |
| 8 | Figures & report | NOT STARTED |

## Module Status

| Module | Status | Notes |
|--------|--------|-------|
| config/study.yaml | COMPLETED+TESTED | All AOIs, parameters defined |
| src/hydrosnow/config.py | COMPLETED+TESTED | Config loader |
| acquisition/stac_search.py | COMPLETED | Needs runtime verification |
| acquisition/fetch.py | COMPLETED | Needs runtime verification |
| acquisition/scene_select.py | COMPLETED | Needs runtime verification |
| preprocessing/metadata.py | COMPLETED+TESTED | Offset logic tested |
| preprocessing/reflectance.py | COMPLETED+TESTED | 6 unit tests pass |
| preprocessing/masks.py | COMPLETED+TESTED | SCL strict/snow_aware |
| preprocessing/align.py | COMPLETED+TESTED | Block-mean, pixel area |
| indices/spectral.py | COMPLETED+TESTED | NDSI, NDVI, safe division |
| baseline/ndsi_snow.py | COMPLETED+TESTED | classify, sensitivity, SCA |
| labels/blocks.py | COMPLETED | Spatial block generation |
| labels/io.py | COMPLETED | Label validation |
| labels/leakage.py | COMPLETED+TESTED | Block/pixel leakage checks |
| labels/helper_export.py | COMPLETED | No NDSI layers in export |
| features/build.py | COMPLETED | Feature matrix builder |
| ml/train_rf.py | COMPLETED | GroupKFold RF |
| ml/predict.py | COMPLETED | Spatial prediction |
| evaluation/metrics.py | COMPLETED+TESTED | CM, P/R/F1/IoU/BalAcc |
| evaluation/bootstrap.py | COMPLETED | Cluster bootstrap CIs |
| evaluation/compare.py | COMPLETED | Multi-method comparison |
| temporal/change.py | COMPLETED+TESTED | Change classes, SCA table |
| terrain/elev_bands.py | COMPLETED | Elevation-band SCA |
| viz/maps.py | COMPLETED | RGB, NDSI, snow, change maps |
| viz/charts.py | COMPLETED | Sensitivity, SCA, elevation |
| export/rasters.py | COMPLETED | GeoTIFF export |
| export/tables.py | COMPLETED | CSV/JSON export |
| export/provenance.py | COMPLETED | Provenance metadata |
| tests/test_core.py | COMPLETED+TESTED | 32/32 tests pass |

## Test Results

```
============================= 32 passed in 23.14s =============================
Platform: win32 — Python 3.11.9, pytest-9.2.0
```

## Installed Packages (key)

- numpy 2.4.6, pandas 3.1.1, rasterio 1.4.4
- geopandas 1.2.0, shapely 2.2.0, pyproj 3.7.2
- scikit-learn 1.9.1, scipy 1.17.1
- pystac-client 0.9.1, matplotlib 3.11.2
- planetary-computer 1.0.0, pyyaml 6.0.4, pytest 9.2.0
