"""HydroSnow AI — Provenance metadata."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


def get_git_commit() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True, cwd=Path(__file__).parent
        )
        return result.stdout.strip() if result.returncode == 0 else None
    except Exception:
        return None


def get_package_versions() -> dict[str, str]:
    import importlib
    pkgs = ["numpy", "pandas", "rasterio", "geopandas", "scikit-learn",
            "pystac_client", "scipy", "matplotlib"]
    versions = {}
    for pkg in pkgs:
        try:
            m = importlib.import_module(pkg.replace("-", "_"))
            versions[pkg] = getattr(m, "__version__", "unknown")
        except ImportError:
            versions[pkg] = "not installed"
    return versions


def config_hash(config_path: Path) -> str:
    with open(config_path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def build_provenance(
    config_path: Path,
    item_ids: list[str],
    offsets: dict[str, int],
    seeds: dict[str, int],
    extra: dict[str, Any] | None = None,
) -> dict:
    prov = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "python_version": sys.version,
        "git_commit": get_git_commit(),
        "config_hash": config_hash(config_path),
        "package_versions": get_package_versions(),
        "item_ids": item_ids,
        "processing_offsets": offsets,
        "random_seeds": seeds,
    }
    if extra:
        prov.update(extra)
    return prov


def save_provenance(prov: dict, out_dir: Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "provenance.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(prov, f, indent=2, default=str)
    return path
