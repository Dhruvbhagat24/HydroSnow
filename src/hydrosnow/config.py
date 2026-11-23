"""HydroSnow AI — Configuration loader.

Reads config/study.yaml and provides typed access to settings.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml


_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_CONFIG = _PROJECT_ROOT / "config" / "study.yaml"


def load_config(path: Path | str | None = None) -> dict[str, Any]:
    """Load and return the YAML configuration dictionary."""
    path = Path(path) if path else _DEFAULT_CONFIG
    if not path.exists():
        raise FileNotFoundError(f"Config not found: {path}")
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    return cfg


def get_project_root() -> Path:
    return _PROJECT_ROOT


def get_output_dir(sub: str = "") -> Path:
    d = _PROJECT_ROOT / "outputs" / sub
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_cache_dir() -> Path:
    d = _PROJECT_ROOT / "data" / "cache"
    d.mkdir(parents=True, exist_ok=True)
    return d
