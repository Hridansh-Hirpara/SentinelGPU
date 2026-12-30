from __future__ import annotations
import csv
import json
from pathlib import Path
from typing import Any


def export_session_json(samples: list[dict[str, Any]], anomalies: list[dict[str, Any]], out_path: str | Path) -> Path:
    path = Path(out_path)
    payload = {
        "schema": "sentinelgpu.session.v1",
        "sample_count": len(samples),
        "anomaly_count": len(anomalies),
        "samples": samples,
        "anomalies": anomalies,
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def export_samples_csv(samples: list[dict[str, Any]], out_path: str | Path) -> Path:
    path = Path(out_path)
    if not samples:
        path.write_text("", encoding="utf-8")
        return path
    fieldnames = list(samples[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(samples)
    return path
