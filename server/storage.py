from __future__ import annotations
import json
import sqlite3
from pathlib import Path
from typing import Any


class TelemetryStore:
    def __init__(self, db_path: str | Path = "sentinel_gpu.db") -> None:
        self.db_path = str(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS samples (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_ms INTEGER NOT NULL,
                    device_id TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS anomalies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp_ms INTEGER NOT NULL,
                    device_id TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    rule TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )

    def insert_sample(self, sample: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO samples (timestamp_ms, device_id, payload_json) VALUES (?, ?, ?)",
                (sample["timestamp_ms"], sample["device_id"], json.dumps(sample)),
            )

    def insert_anomaly(self, anomaly: dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO anomalies (timestamp_ms, device_id, severity, rule, payload_json) VALUES (?, ?, ?, ?, ?)",
                (
                    anomaly["timestamp_ms"],
                    anomaly["device_id"],
                    anomaly["severity"],
                    anomaly["rule"],
                    json.dumps(anomaly),
                ),
            )

    def recent_samples(self, limit: int = 120) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT payload_json FROM samples ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [json.loads(r["payload_json"]) for r in reversed(rows)]

    def recent_anomalies(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT payload_json FROM anomalies ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [json.loads(r["payload_json"]) for r in reversed(rows)]
