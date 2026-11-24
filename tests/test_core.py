"""HydroSnow AI — Unit tests.

All tests use synthetic data only, clearly labelled as such.
"""
from __future__ import annotations

import sys
import os

import numpy as np
import pytest

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from preprocessing.reflectance import to_reflectance, assert_reflectance_sanity
from preprocessing.masks import valid_mask, STRICT_INVALID
from preprocessing.align import block_mean_2x, verify_alignment
from indices.spectral import ndsi, ndvi
from baseline.ndsi_snow import classify, compute_sca_fsca
from temporal.change import common_footprint, classify_change
from evaluation.metrics import compute_metrics
from labels.leakage import assert_no_leakage
from rasterio.transform import Affine


# ======================================================================
# NDSI correctness on known values
# ======================================================================

class TestNDSI:
    """NDSI tests with synthetic data."""

    def test_pure_snow(self):
        """Snow: high green (~0.8), low SWIR (~0.05) → NDSI ≈ 0.88."""
        green = np.array([0.8], dtype=np.float32)
        swir = np.array([0.05], dtype=np.float32)
        result = ndsi(green, swir)
        expected = (0.8 - 0.05) / (0.8 + 0.05)
        np.testing.assert_allclose(result, expected, atol=1e-6)
        assert result[0] > 0.4  # above snow threshold

    def test_bare_soil(self):
        """Bare soil: green ≈ SWIR → NDSI ≈ 0."""
        green = np.array([0.2], dtype=np.float32)
        swir = np.array([0.2], dtype=np.float32)
        result = ndsi(green, swir)
        np.testing.assert_allclose(result, 0.0, atol=1e-6)

    def test_vegetation(self):
        """Vegetation: low green, moderate SWIR → NDSI < 0."""
        green = np.array([0.1], dtype=np.float32)
        swir = np.array([0.25], dtype=np.float32)
        result = ndsi(green, swir)
        assert result[0] < 0  # negative NDSI

    def test_zero_denominator(self):
        """Both bands zero → NaN."""
        green = np.array([0.0], dtype=np.float32)
        swir = np.array([0.0], dtype=np.float32)
        result = ndsi(green, swir)
        assert np.isnan(result[0])

    def test_nan_input(self):
        """NaN input → NaN output."""
        green = np.array([np.nan], dtype=np.float32)
        swir = np.array([0.1], dtype=np.float32)
        result = ndsi(green, swir)
        assert np.isnan(result[0])

    def test_array_mixed(self):
        """Mixed array with valid, zero-denom, and NaN."""
        green = np.array([0.8, 0.0, np.nan, 0.2], dtype=np.float32)
        swir = np.array([0.05, 0.0, 0.1, 0.2], dtype=np.float32)
        result = ndsi(green, swir)
        assert not np.isnan(result[0])  # valid
        assert np.isnan(result[1])      # zero denom
        assert np.isnan(result[2])      # NaN input
        np.testing.assert_allclose(result[3], 0.0, atol=1e-6)  # equal values


class TestNDVI:
    """NDVI tests with synthetic data."""

    def test_vegetation(self):
        """Dense vegetation: high NIR, low red → NDVI > 0.5."""
        nir = np.array([0.5], dtype=np.float32)
        red = np.array([0.05], dtype=np.float32)
        result = ndvi(nir, red)
        assert result[0] > 0.5

    def test_zero_denominator(self):
        nir = np.array([0.0], dtype=np.float32)
        red = np.array([0.0], dtype=np.float32)
        result = ndvi(nir, red)
        assert np.isnan(result[0])


# ======================================================================
# Reflectance offset logic
# ======================================================================

class TestReflectance:
    """Reflectance conversion tests with synthetic data."""

    def test_no_offset(self):
        """Baseline < 4.0: offset = 0, DN=1000 → refl = 0.1."""
        dn = np.array([1000], dtype=np.uint16)
        result = to_reflectance(dn, offset=0)
        np.testing.assert_allclose(result, 0.1, atol=1e-6)

    def test_offset_minus_1000(self):
        """Baseline >= 4.0: offset = -1000, DN=1000 → refl = 0.0."""
        dn = np.array([1000], dtype=np.uint16)
        result = to_reflectance(dn, offset=-1000)
        np.testing.assert_allclose(result, 0.0, atol=1e-6)

    def test_snow_with_offset(self):
        """Snow green: DN ≈ 8000 with offset -1000 → (8000-1000)/10000 = 0.7."""
        dn = np.array([8000], dtype=np.uint16)
        result = to_reflectance(dn, offset=-1000)
        np.testing.assert_allclose(result, 0.7, atol=1e-6)

    def test_nodata_becomes_nan(self):
        """Nodata value → NaN."""
        dn = np.array([0, 1000], dtype=np.uint16)
        result = to_reflectance(dn, offset=0, nodata=0)
        assert np.isnan(result[0])
        np.testing.assert_allclose(result[1], 0.1, atol=1e-6)

    def test_sanity_pass(self):
        """Normal reflectance passes sanity check."""
        refl = np.array([0.1, 0.5, 0.8, 0.3], dtype=np.float32)
        stats = assert_reflectance_sanity(refl, "test_band")
        assert stats["in_range_fraction"] == 1.0

    def test_sanity_fail(self):
        """All-negative reflectance fails sanity check."""
        refl = np.array([-5.0, -3.0, -2.0], dtype=np.float32)
        with pytest.raises(AssertionError, match="sanity FAILED"):
            assert_reflectance_sanity(refl, "bad_band")


# ======================================================================
# Raster alignment
# ======================================================================

class TestAlignment:
    """Band alignment tests with synthetic data."""

    def test_block_mean_2x(self):
        """2x2 block mean: [[1,3],[5,7]] → mean = 4."""
        arr = np.array([[1, 3], [5, 7]], dtype=np.float32)
        result = block_mean_2x(arr)
        assert result.shape == (1, 1)
        np.testing.assert_allclose(result[0, 0], 4.0)

    def test_block_mean_4x4(self):
        """4x4 → 2x2 by block mean."""
        arr = np.ones((4, 4), dtype=np.float32) * 10
        result = block_mean_2x(arr)
        assert result.shape == (2, 2)
        np.testing.assert_allclose(result, 10.0)

    def test_pixel_area_400(self):
        """20 m pixel: area = 400 m²."""
        transform = Affine(20.0, 0, 500000, 0, -20.0, 3600000)
        bands = {"test": np.ones((10, 10), dtype=np.float32)}
        result = verify_alignment(bands, transform, "EPSG:32644")
        assert abs(result["pixel_area_m2"] - 400.0) < 0.1

    def test_pixel_area_wrong_resolution(self):
        """10 m pixel fails 20 m check."""
        transform = Affine(10.0, 0, 500000, 0, -10.0, 3600000)
        bands = {"test": np.ones((10, 10), dtype=np.float32)}
        with pytest.raises(AssertionError, match="Pixel size"):
            verify_alignment(bands, transform, "EPSG:32644")


# ======================================================================
# SCL masks
# ======================================================================

class TestMasks:
    """SCL mask tests with synthetic data."""

    def test_strict_invalid(self):
        """Strict mode: SCL 0,1,3,8,9,10 are invalid."""
        scl = np.array([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11], dtype=np.uint8)
        valid, report = valid_mask(scl, "strict")

        for cls in STRICT_INVALID:
            assert not valid[cls], f"SCL {cls} should be invalid in strict mode"

        # Valid classes: 2, 4, 5, 6, 7, 11
        assert valid[2]   # CAST_SHADOW (flagged but valid)
        assert valid[4]   # VEGETATION
        assert valid[5]   # BARE_SOIL
        assert valid[6]   # WATER
        assert valid[7]   # UNCLASSIFIED (flagged but valid)
        assert valid[11]  # SNOW_ICE

    def test_mask_never_includes_strict_invalid(self):
        """Random SCL: valid mask never includes strict invalid classes."""
        rng = np.random.RandomState(42)
        scl = rng.randint(0, 12, size=(100, 100), dtype=np.uint8)
        valid, _ = valid_mask(scl, "strict")

        for cls in STRICT_INVALID:
            class_pixels = scl == cls
            # None of these should be valid
            assert not (valid & class_pixels).any(), (
                f"Strict mode should mask SCL {cls}"
            )


# ======================================================================
# Leakage test
# ======================================================================

class TestLeakage:
    """Block-based leakage prevention tests."""

    def test_no_leakage(self):
        """Non-overlapping blocks → no error."""
        train_idx = np.array([0, 1, 2, 3])
        test_idx = np.array([4, 5, 6, 7])
        block_ids = np.array([0, 0, 0, 0, 1, 1, 1, 1])
        assert_no_leakage(
            train_idx, test_idx, block_ids,
            train_blocks={0}, test_blocks={1}
        )

    def test_block_leakage(self):
        """Overlapping blocks → AssertionError."""
        train_idx = np.array([0, 1])
        test_idx = np.array([2, 3])
        block_ids = np.array([0, 0, 0, 0])
        with pytest.raises(AssertionError, match="Block leakage"):
            assert_no_leakage(
                train_idx, test_idx, block_ids,
                train_blocks={0}, test_blocks={0}
            )

    def test_pixel_leakage(self):
        """Same pixel in train and test → AssertionError."""
        train_idx = np.array([0, 1, 2])
        test_idx = np.array([2, 3, 4])  # pixel 2 overlaps
        block_ids = np.array([0, 0, 0, 1, 1])
        with pytest.raises(AssertionError, match="Pixel leakage"):
            assert_no_leakage(
                train_idx, test_idx, block_ids,
                train_blocks={0}, test_blocks={1}
            )


# ======================================================================
# Change class sum
# ======================================================================

class TestChange:
    """Temporal change analysis tests with synthetic data."""

    def test_change_sum_equals_footprint(self):
        """Class counts must sum to common footprint pixel count."""
        a = np.array([[1, 0, 1], [0, 1, 0]], dtype=np.uint8)
        b = np.array([[1, 1, 0], [0, 0, 1]], dtype=np.uint8)
        common = np.ones_like(a, dtype=bool)

        change = classify_change(a, b, common)
        common_count = common.sum()
        class_count = (change != 255).sum()
        assert class_count == common_count

    def test_change_classes(self):
        """Verify correct change classification."""
        a = np.array([[1, 0], [1, 0]], dtype=np.uint8)
        b = np.array([[1, 1], [0, 0]], dtype=np.uint8)
        common = np.ones_like(a, dtype=bool)

        change = classify_change(a, b, common)
        assert change[0, 0] == 3  # persistent snow
        assert change[0, 1] == 2  # gain
        assert change[1, 0] == 1  # loss
        assert change[1, 1] == 0  # persistent free

    def test_common_footprint(self):
        """Common footprint is intersection of valid masks."""
        v1 = np.array([[True, True], [False, True]])
        v2 = np.array([[True, False], [False, True]])
        common = common_footprint([v1, v2])
        expected = np.array([[True, False], [False, True]])
        np.testing.assert_array_equal(common, expected)


# ======================================================================
# Metrics against hand-computed confusion matrix
# ======================================================================

class TestMetrics:
    """Metric computation tests with synthetic data."""

    def test_perfect_classification(self):
        """Perfect predictions → all metrics = 1.0."""
        y_true = np.array([0, 0, 1, 1])
        y_pred = np.array([0, 0, 1, 1])
        m = compute_metrics(y_true, y_pred)
        assert m["balanced_accuracy"] == 1.0
        np.testing.assert_allclose(m["f1"], [1.0, 1.0])

    def test_known_confusion_matrix(self):
        """Hand-computed: TP=3, FP=1, FN=2, TN=4.
        Precision_snow = 3/4 = 0.75
        Recall_snow = 3/5 = 0.6
        """
        y_true = np.array([0, 0, 0, 0, 1, 1, 1, 1, 1, 0])
        #                   TN  TN  TN  TN  TP  TP  TP  FN  FN  FP
        y_pred = np.array([0, 0, 0, 0, 1, 1, 1, 0, 0, 1])
        m = compute_metrics(y_true, y_pred)
        cm = np.array(m["confusion_matrix"])
        # TN=4, FP=1, FN=2, TP=3
        assert cm[0, 0] == 4  # TN
        assert cm[0, 1] == 1  # FP
        assert cm[1, 0] == 2  # FN
        assert cm[1, 1] == 3  # TP
        np.testing.assert_allclose(m["precision"][1], 0.75, atol=1e-6)
        np.testing.assert_allclose(m["recall"][1], 0.6, atol=1e-6)


# ======================================================================
# NDSI snow classification
# ======================================================================

class TestNDSIClassify:
    """NDSI baseline classification tests with synthetic data."""

    def test_basic_classify(self):
        """Snow pixel with NDSI>0.4, NIR>0.11, Green>0.10 → class 1."""
        ndsi_arr = np.array([[0.6]], dtype=np.float32)
        nir = np.array([[0.3]], dtype=np.float32)
        green = np.array([[0.5]], dtype=np.float32)
        valid = np.array([[True]])
        result = classify(ndsi_arr, nir, green, valid)
        assert result[0, 0] == 1

    def test_low_ndsi(self):
        """NDSI < 0.4 → class 0 (non-snow)."""
        ndsi_arr = np.array([[0.2]], dtype=np.float32)
        nir = np.array([[0.3]], dtype=np.float32)
        green = np.array([[0.5]], dtype=np.float32)
        valid = np.array([[True]])
        result = classify(ndsi_arr, nir, green, valid)
        assert result[0, 0] == 0

    def test_invalid_pixel(self):
        """Invalid pixel → 255."""
        ndsi_arr = np.array([[0.6]], dtype=np.float32)
        nir = np.array([[0.3]], dtype=np.float32)
        green = np.array([[0.5]], dtype=np.float32)
        valid = np.array([[False]])
        result = classify(ndsi_arr, nir, green, valid)
        assert result[0, 0] == 255

    def test_nir_constraint(self):
        """NDSI>0.4 but NIR<0.11 → non-snow (water-like)."""
        ndsi_arr = np.array([[0.6]], dtype=np.float32)
        nir = np.array([[0.05]], dtype=np.float32)
        green = np.array([[0.5]], dtype=np.float32)
        valid = np.array([[True]])
        result = classify(ndsi_arr, nir, green, valid)
        assert result[0, 0] == 0


# ======================================================================
# Labels validation & uncertain class handling
# ======================================================================

class TestLabels:
    """Label schema and validation tests."""

    def test_uncertain_class_excluded_from_counts(self, tmp_path):
        """Test that 'uncertain' polygons are excluded from snow and non-snow scoring."""
        import geopandas as gpd
        from shapely.geometry import box
        from labels.io import validate_labels

        # Synthetic blocks
        blocks = gpd.GeoDataFrame({
            "block_id": [0, 1],
            "split": ["train", "test"],
            "geometry": [box(0, 0, 10, 10), box(10, 0, 20, 10)],
        }, crs="EPSG:32643")
        blocks_file = tmp_path / "blocks.gpkg"
        blocks.to_file(blocks_file, driver="GPKG")

        # Synthetic labels with snow, bare, and uncertain
        labels = gpd.GeoDataFrame({
            "class": ["snow", "bare", "uncertain", "uncertain", "snow"],
            "notes": ["", "", "shadowed ambiguity", "shadowed rock", ""],
            "geometry": [
                box(1, 1, 2, 2),    # train snow
                box(2, 2, 3, 3),    # train bare
                box(3, 3, 4, 4),    # train uncertain
                box(11, 1, 12, 2),  # test uncertain
                box(12, 2, 13, 3),  # test snow
            ],
        }, crs="EPSG:32643")
        labels_file = tmp_path / "labels.gpkg"
        labels.to_file(labels_file, driver="GPKG")

        res = validate_labels(str(labels_file), str(blocks_file), min_train_snow=1, min_train_nonsnow=1, min_test_snow=1, min_test_nonsnow=1)
        assert res["excluded_uncertain_count"] == 2
        assert res["counts"]["train"]["snow"] == 1
        assert res["counts"]["train"]["nonsnow"] == 1
        assert res["counts"]["train"]["uncertain"] == 1
        assert res["counts"]["test"]["snow"] == 1
        assert res["counts"]["test"]["nonsnow"] == 0
        assert res["counts"]["test"]["uncertain"] == 1
        # Because test nonsnow is 0 < min_test_nonsnow (1), exploratory should be True
        assert res["exploratory"] is True

    def test_empty_labels_polygon_schema(self, tmp_path):
        """Test that export_for_annotation creates labels.gpkg with explicit Polygon geometry type."""
        import geopandas as gpd
        import pyogrio
        from rasterio.transform import from_bounds
        from shapely.geometry import box
        from labels.helper_export import export_for_annotation

        h, w = 10, 10
        bands = {b: np.ones((h, w), dtype=np.float32) * 0.2 for b in ["B02", "B03", "B04", "B08", "B11", "B12"]}
        transform = from_bounds(0, 0, 200, 200, w, h)
        crs = "EPSG:32643"
        blocks = gpd.GeoDataFrame({
            "block_id": [0],
            "split": ["train"],
            "geometry": [box(0, 0, 200, 200)],
        }, crs=crs)

        out = export_for_annotation(bands, transform, crs, blocks, tmp_path)
        labels_p = out["labels"]
        assert labels_p.exists()

        info = pyogrio.read_info(labels_p)
        assert info["geometry_type"] == "Polygon"
        assert str(info["crs"]) == "EPSG:32643"
        assert list(info["fields"]) == ["class", "notes"]
        assert info["features"] == 0


