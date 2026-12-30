from agent.anomaly_engine import AnomalyEngine
from agent.models import TelemetrySample


def test_detects_idle_vram_spike_and_thermal_throttle():
    engine = AnomalyEngine()
    idle_spike = TelemetrySample(
        timestamp_ms=1700000000000,
        device_id="card0",
        device_name="AMD ROCm",
        backend="replay",
        gpu_util_pct=8.0,
        vram_used_mb=22500.0,
        vram_total_mb=24576.0,
        temp_c=65.0,
        power_w=190.0,
        power_limit_w=300.0,
        clock_mhz=1800.0,
        kernel_stall_ratio=0.1,
        foreground_idle=True,
    )
    events = engine.evaluate(idle_spike)
    assert any(e.rule == "IDLE_VRAM_SPIKE" and e.severity == "CRITICAL" for e in events)

    throttle = TelemetrySample(
        timestamp_ms=1700000001000,
        device_id="card0",
        device_name="AMD ROCm",
        backend="replay",
        gpu_util_pct=99.0,
        vram_used_mb=12000.0,
        vram_total_mb=24576.0,
        temp_c=92.0,
        power_w=320.0,
        power_limit_w=300.0,
        clock_mhz=1500.0,
        kernel_stall_ratio=0.5,
        foreground_idle=False,
    )
    events2 = engine.evaluate(throttle)
    assert any(e.rule == "THERMAL_THROTTLE" for e in events2)
    assert any(e.rule == "KERNEL_STALL_BOTTLENECK" for e in events2)
