"use client";
import { useEffect, useState } from "react";

interface Sample {
  timestamp_ms: number;
  device_name: string;
  backend: string;
  gpu_util_pct: number;
  vram_pct: number;
  temp_c: number;
  power_w: number;
  kernel_stall_ratio: number;
}

interface Anomaly {
  timestamp_ms: number;
  rule: string;
  severity: string;
  score: number;
  message: string;
}

export default function SentinelDashboard() {
  const [samples, setSamples] = useState<Sample[]>([]);
  const [anomalies, setAnomalies] = useState<Anomaly[]>([]);
  const [connected, setConnected] = useState(false);

  useEffect(() => {
    const ws = new WebSocket("ws://localhost:8080/ws/telemetry");
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (Array.isArray(msg.history)) {
        setSamples(msg.history);
      }
      if (Array.isArray(msg.anomalies) && msg.anomalies.length > 0) {
        setAnomalies((prev) => [...msg.anomalies, ...prev].slice(0, 25));
      }
      if (msg.sample) {
        setSamples((prev) => [...prev.slice(-79), msg.sample]);
      }
    };
    return () => ws.close();
  }, []);

  const latest = samples[samples.length - 1];

  return (
    <main style={{ maxWidth: 1120, margin: "0 auto", padding: 28 }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
        <div>
          <h1 style={{ margin: 0, fontSize: 28 }}>SentinelGPU</h1>
          <p style={{ margin: "4px 0 0", color: "#8b949e" }}>
            Real-Time GPU Kernel Profiler & Thermal/Power Anomaly Detector
          </p>
        </div>
        <span style={{ padding: "6px 12px", borderRadius: 999, background: connected ? "#133826" : "#3b1d24", color: connected ? "#57d996" : "#ff7b72", fontSize: 13 }}>
          {connected ? "LIVE STREAM" : "REPLAY / OFFLINE"}
        </span>
      </header>

      <section style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 14, marginBottom: 24 }}>
        <MetricCard label="GPU Util" value={latest ? `${latest.gpu_util_pct.toFixed(1)}%` : "--"} />
        <MetricCard label="VRAM Usage" value={latest ? `${latest.vram_pct.toFixed(1)}%` : "--"} />
        <MetricCard label="Temperature" value={latest ? `${latest.temp_c.toFixed(1)}°C` : "--"} />
        <MetricCard label="Power Draw" value={latest ? `${latest.power_w.toFixed(1)}W` : "--"} />
      </section>

      <section style={{ background: "#111827", border: "1px solid #1f2937", borderRadius: 12, padding: 18 }}>
        <h2 style={{ margin: "0 0 12px", fontSize: 16 }}>Anomaly Detection Feed</h2>
        {anomalies.length === 0 ? (
          <p style={{ color: "#8b949e", margin: 0 }}>Waiting for streaming telemetry or anomalies...</p>
        ) : (
          <ul style={{ listStyle: "none", padding: 0, margin: 0, display: "grid", gap: 8 }}>
            {anomalies.map((a, idx) => (
              <li key={`${a.timestamp_ms}-${idx}`} style={{ padding: 10, borderRadius: 8, background: "#0b101b", borderLeft: `4px solid ${a.severity === "CRITICAL" ? "#f85149" : "#d29922"}` }}>
                <strong>[{a.severity}] {a.rule}</strong> — {a.message}
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return (
    <div style={{ background: "#111827", border: "1px solid #1f2937", borderRadius: 12, padding: 16 }}>
      <div style={{ fontSize: 12, color: "#8b949e", textTransform: "uppercase" }}>{label}</div>
      <div style={{ fontSize: 26, fontWeight: 700, marginTop: 6 }}>{value}</div>
    </div>
  );
}
