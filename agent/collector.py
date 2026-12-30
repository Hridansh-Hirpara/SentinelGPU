from __future__ import annotations
import json
import math
import shutil
import subprocess
import time
from pathlib import Path
from typing import Iterator

from agent.models import TelemetrySample


def detect_available_backend(preferred: str = "auto") -> str:
    preferred = preferred.lower()
    if preferred in {"rocm", "nvidia", "replay"}:
        if preferred == "rocm" and shutil.which("rocm-smi"):
            return "rocm"
        if preferred == "nvidia" and shutil.which("nvidia-smi"):
            return "nvidia"
        if preferred != "auto":
            return "replay"

    if shutil.which("rocm-smi"):
        return "rocm"
    if shutil.which("nvidia-smi"):
        return "nvidia"
    return "replay"


def poll_rocm_smi() -> TelemetrySample | None:
    try:
        proc = subprocess.run(
            ["rocm-smi", "--showuse", "--showtemp", "--showpower", "--showmeminfo", "vram", "--json"],
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return None
        data = json.loads(proc.stdout)
        card_key = next(iter(data.keys()))
        card = data[card_key]
        util = float(str(card.get("GPU use (%)", "0")).replace("%", "") or 0)
        temp = float(str(card.get("Temperature (Sensor edge) (C)", "0")).split()[0] or 0)
        power = float(str(card.get("Average Graphics Package Power (W)", "0")).split()[0] or 0)
        vram_used = float(card.get("VRAM Total Used Memory (B)", 0)) / (1024 * 1024)
        vram_total = float(card.get("VRAM Total Memory (B)", 1)) / (1024 * 1024)
        stall = round(max(0.05, min(0.95, (100.0 - util) / 140.0)), 3)
        return TelemetrySample(
            timestamp_ms=int(time.time() * 1000),
            device_id=card_key,
            device_name=f"AMD ROCm ({card_key})",
            backend="rocm",
            gpu_util_pct=util,
            vram_used_mb=round(vram_used, 1),
            vram_total_mb=round(max(vram_total, 1.0), 1),
            temp_c=temp,
            power_w=power,
            power_limit_w=max(power * 1.15, 250.0),
            clock_mhz=1800.0,
            kernel_stall_ratio=stall,
        )
    except Exception:
        return None


def stream_replay_samples(trace_path: str | Path, loop: bool = True, speed: float = 1.0) -> Iterator[TelemetrySample]:
    path = Path(trace_path)
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not records:
        return
    tick = 0
    while True:
        for rec in records:
            tick += 1
            jitter = math.sin(tick * 0.35) * 1.2
            sample = TelemetrySample(
                timestamp_ms=int(time.time() * 1000),
                device_id=rec.get("device_id", "gpu0"),
                device_name=rec.get("device_name", "AMD Instinct / ROCm Replay"),
                backend="replay",
                gpu_util_pct=max(0.0, min(100.0, float(rec["gpu_util_pct"]) + jitter)),
                vram_used_mb=float(rec["vram_used_mb"]),
                vram_total_mb=float(rec["vram_total_mb"]),
                temp_c=round(float(rec["temp_c"]) + jitter * 0.4, 2),
                power_w=round(max(10.0, float(rec["power_w"]) + jitter * 2.0), 2),
                power_limit_w=float(rec.get("power_limit_w", 300.0)),
                clock_mhz=float(rec.get("clock_mhz", 2100.0)),
                kernel_stall_ratio=float(rec.get("kernel_stall_ratio", 0.18)),
                foreground_idle=bool(rec.get("foreground_idle", False)),
            )
            yield sample
            time.sleep(max(0.05, 0.35 / max(speed, 0.1)))
        if not loop:
            break
