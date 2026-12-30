from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any


@dataclass
class TelemetrySample:
    timestamp_ms: int
    device_id: str
    device_name: str
    backend: str
    gpu_util_pct: float
    vram_used_mb: float
    vram_total_mb: float
    temp_c: float
    power_w: float
    power_limit_w: float
    clock_mhz: float
    kernel_stall_ratio: float
    foreground_idle: bool = False

    @property
    def vram_pct(self) -> float:
        if self.vram_total_mb <= 0:
            return 0.0
        return round((self.vram_used_mb / self.vram_total_mb) * 100.0, 2)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["vram_pct"] = self.vram_pct
        return d


@dataclass
class AnomalyEvent:
    timestamp_ms: int
    device_id: str
    rule: str
    severity: str  # INFO | WARN | CRITICAL
    score: float
    message: str
    metrics: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
