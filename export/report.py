"""HydroSnow AI — Report generation stub."""
from __future__ import annotations

from pathlib import Path


def generate_report(output_dir: Path) -> Path:
    """Generate the final report.md from output data.

    This is a placeholder — the full report is generated
    at the end of the pipeline.
    """
    report_path = output_dir / "report" / "report.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    # Will be populated by the pipeline
    return report_path
