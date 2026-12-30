from __future__ import annotations
import json
import math
from collections import deque
from pathlib import Path
from typing import Any

from agent.models import AnomalyEvent, TelemetrySample


class AnomalyEngine:
    """Streaming statistical + rule-based GPU anomaly detector."""

    def __init__(self, rules_path: str | Path | None = None) -> None:
        defaults: dict[str, Any] = {
            "vram_idle_spike_pct": 85.0,
            "temp_throttle_c": 83.0,
            "power_spike_ratio": 1.45,
            "stall_ratio_warn": 0.35,
            "zscore_threshold": 3.0,
            "window_size": 25,
        }
        if rules_path and Path(rules_path).exists():
            loaded = json.loads(Path(rules_path).read_text(encoding="utf-8"))
            defaults.update(loaded)

        self.rules = defaults
        window = int(self.rules["window_size"])
        self._power_hist: deque[float] = deque(maxlen=window)
        self._temp_hist: deque[float] = deque(maxlen=window)

    def evaluate(self, sample: TelemetrySample) -> list[AnomalyEvent]:
        events: list[AnomalyEvent] = []
        vram_pct = sample.vram_pct

        # 1. Idle VRAM Spike (possible rogue compute / cryptojacking / leak)
        if sample.foreground_idle and vram_pct >= float(self.rules["vram_idle_spike_pct"]):
            events.append(
                AnomalyEvent(
                    timestamp_ms=sample.timestamp_ms,
                    device_id=sample.device_id,
                    rule="IDLE_VRAM_SPIKE",
                    severity="CRITICAL",
                    score=round(vram_pct / float(self.rules["vram_idle_spike_pct"]), 2),
                    message=f"VRAM at {vram_pct:.1f}% while foreground is idle",
                    metrics={"vram_pct": vram_pct, "vram_used_mb": sample.vram_used_mb},
                )
            )

        # 2. Thermal Throttling Risk
        temp_limit = float(self.rules["temp_throttle_c"])
        if sample.temp_c >= temp_limit:
            sev = "CRITICAL" if sample.temp_c >= temp_limit + 7 else "WARN"
            events.append(
                AnomalyEvent(
                    timestamp_ms=sample.timestamp_ms,
                    device_id=sample.device_id,
                    rule="THERMAL_THROTTLE",
                    severity=sev,
                    score=round(sample.temp_c / temp_limit, 2),
                    message=f"GPU temperature {sample.temp_c:.1f}C crossed {temp_limit:.1f}C threshold",
                    metrics={"temp_c": sample.temp_c, "clock_mhz": sample.clock_mhz},
                )
            )

        # 3. Kernel Memory-Bound Stall Ratio
        stall_warn = float(self.rules["stall_ratio_warn"])
        if sample.kernel_stall_ratio >= stall_warn:
            events.append(
                AnomalyEvent(
                    timestamp_ms=sample.timestamp_ms,
                    device_id=sample.device_id,
                    rule="KERNEL_STALL_BOTTLENECK",
                    severity="WARN",
                    score=round(sample.kernel_stall_ratio / stall_warn, 2),
                    message=f"Kernel memory-stall ratio {sample.kernel_stall_ratio:.2f} indicates bandwidth bottleneck",
                    metrics={"kernel_stall_ratio": sample.kernel_stall_ratio, "gpu_util_pct": sample.gpu_util_pct},
                )
            )

        # 4. Rolling Z-Score Power Excursion
        if len(self._power_hist) >= 8:
            mean_p = sum(self._power_hist) / len(self._power_hist)
            var_p = sum((x - mean_p) ** 2 for x in self._power_hist) / len(self._power_hist)
            std_p = math.sqrt(var_p) if var_p > 0 else 1e-6
            z_p = (sample.power_w - mean_p) / std_p
            if z_p >= float(self.rules["zscore_threshold"]) and sample.power_w > sample.power_limit_w * 0.85:
                events.append(
                    AnomalyEvent(
                        timestamp_ms=sample.timestamp_ms,
                        device_id=sample.device_id,
                        rule="POWER_EXCURSION_ZSCORE",
                        severity="WARN",
                        score=round(z_p, 2),
                        message=f"Power draw {sample.power_w:.1f}W is {z_p:.1f} sigma above rolling baseline",
                        metrics={"power_w": sample.power_w, "baseline_w": round(mean_p, 1)},
                    )
                )

        self._power_hist.append(sample.power_w)
        self._temp_hist.append(sample.temp_c)
        return events
