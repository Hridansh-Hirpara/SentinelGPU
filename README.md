# SentinelGPU

Real-time GPU kernel profiler, SQLite time-series recorder, and thermal/power anomaly detector built for **ROCm/HIP**, **NVIDIA**, and **deterministic trace replay**.

## Highlights
- **Multi-Backend Telemetry:** Auto-detects `rocm-smi` when available and falls back cleanly to a deterministic replay stream.
- **Streaming Anomaly Engine:** Detects idle VRAM spikes (rogue compute/leaks), thermal throttling, memory-bound kernel stalls, and rolling Z-score power excursions.
- **Live WebSocket Dashboard:** FastAPI backend + SQLite persistence + Next.js real-time telemetry UI.
- **Exportable Benchmarks:** Generates `session_report.json` and CSV exports for before/after optimization audits.

## Quickstart

### 1. Backend & Tests
```bash
pip install -r requirements.txt
pytest -v
uvicorn server.app:app --reload --port 8080
```

### 2. Frontend Dashboard
```bash
cd web
npm install
npm run dev
```

## Repository Layout
- `agent/` — Telemetry collectors, anomaly rules, and JSON/CSV exporters
- `server/` — FastAPI WebSocket broadcaster and SQLite time-series store
- `web/` — Next.js live telemetry dashboard
- `sample_sessions/` — Replayable ROCm anomaly trace
- `tests/` — Pytest suite
- `.github/workflows/ci.yml` — Automated CI checks
