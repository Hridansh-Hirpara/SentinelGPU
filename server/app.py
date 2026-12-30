from __future__ import annotations
import asyncio
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from agent.anomaly_engine import AnomalyEngine
from agent.collector import detect_available_backend, poll_rocm_smi, stream_replay_samples
from agent.exporter import export_session_json
from server.storage import TelemetryStore

BASE_DIR = Path(__file__).resolve().parent.parent
TRACE_PATH = BASE_DIR / "sample_sessions" / "rocm_anomaly_trace.jsonl"
RULES_PATH = BASE_DIR / "agent" / "anomaly_rules.json"

store = TelemetryStore(os.getenv("SENTINEL_DB_PATH", str(BASE_DIR / "sentinel_gpu.db")))
engine = AnomalyEngine(RULES_PATH)
subscribers: set[WebSocket] = set()
_bg_task: asyncio.Task[None] | None = None


async def _broadcast(payload: dict[str, Any]) -> None:
    dead: list[WebSocket] = []
    for ws in subscribers:
        try:
            await ws.send_json(payload)
        except Exception:
            dead.append(ws)
    for ws in dead:
        subscribers.discard(ws)


async def _telemetry_loop() -> None:
    backend = detect_available_backend(os.getenv("SENTINEL_BACKEND_MODE", "auto"))
    replay_iter = stream_replay_samples(TRACE_PATH, loop=True, speed=1.0)
    while True:
        sample_obj = poll_rocm_smi() if backend == "rocm" else next(replay_iter)
        sample_dict = sample_obj.to_dict()
        store.insert_sample(sample_dict)

        events = engine.evaluate(sample_obj)
        anomaly_dicts = [e.to_dict() for e in events]
        for ad in anomaly_dicts:
            store.insert_anomaly(ad)

        await _broadcast({"sample": sample_dict, "anomalies": anomaly_dicts, "backend": backend})
        await asyncio.sleep(0.4)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _bg_task
    _bg_task = asyncio.create_task(_telemetry_loop())
    try:
        yield
    finally:
        if _bg_task:
            _bg_task.cancel()


app = FastAPI(title="SentinelGPU API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "SentinelGPU"}


@app.get("/api/telemetry/recent")
def get_recent(limit: int = 120) -> dict[str, Any]:
    return {
        "samples": store.recent_samples(limit=limit),
        "anomalies": store.recent_anomalies(limit=50),
    }


@app.post("/api/export/session")
def export_session() -> JSONResponse:
    samples = store.recent_samples(limit=500)
    anomalies = store.recent_anomalies(limit=200)
    out = export_session_json(samples, anomalies, BASE_DIR / "session_report.json")
    return JSONResponse({"exported_to": str(out), "samples": len(samples), "anomalies": len(anomalies)})


@app.websocket("/ws/telemetry")
async def ws_telemetry(ws: WebSocket) -> None:
    await ws.accept()
    subscribers.add(ws)
    try:
        recent = store.recent_samples(limit=40)
        await ws.send_json({"history": recent, "anomalies": store.recent_anomalies(limit=20)})
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        subscribers.discard(ws)
