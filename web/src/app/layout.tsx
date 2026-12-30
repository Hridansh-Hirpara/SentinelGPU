import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "SentinelGPU — Real-Time GPU Profiler & Anomaly Detector",
  description: "Streaming ROCm/NVIDIA telemetry, kernel stall diagnostics, and anomaly alerts.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, background: "#090d16", color: "#e6edf3", fontFamily: "ui-sans-serif, system-ui, sans-serif" }}>
        {children}
      </body>
    </html>
  );
}
