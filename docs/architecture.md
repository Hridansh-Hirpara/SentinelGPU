# SentinelGPU Architecture

```text
[ROCm / NVIDIA / Replay Trace]
               │
               ▼
      agent/collector.py
               │
       ┌───────┴───────┐
       ▼               ▼
agent/anomaly_engine.py  server/storage.py (SQLite)
       │               │
       └───────┬───────┘
               ▼
      server/app.py (FastAPI + WebSocket)
               │
               ▼
      web/ (Next.js Live Telemetry UI)
```

## Key Design Decisions
- **Zero-Hardware Replay Mode:** Ships `sample_sessions/rocm_anomaly_trace.jsonl` so reviewers can reproduce thermal throttling and idle VRAM spikes immediately.
- **Hybrid Anomaly Detection:** Combines explicit engineering thresholds (idle VRAM %, thermal ceiling, stall ratio) with a rolling Z-score power excursion detector.
- **Portable Session Exports:** Outputs deterministic JSON/CSV benchmark reports for before/after kernel tuning comparisons.
