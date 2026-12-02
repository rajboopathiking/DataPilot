import pydataui as pdu
import pandas as pd

# 1. Page Configuration & Theme
pdu.set_page_config(title="Cluster Telemetry", theme="zinc", layout="wide", dark_mode=True)

# 2. Left Telemetry & Node Navigation Sidebar
with pdu.sidebar():
    pdu.header("Cluster Telemetry")
    pdu.caption("Kubernetes H100 Mesh")
    pdu.divider()

    cluster = pdu.selectbox("ACTIVE CLUSTER", ["us-east-h100-prod", "eu-central-a100-prod"])
    pdu.radio("Navigation", [
        "📊 Overview & Health",
        "🖥️ GPU Nodes (16)",
        "📦 Active Pods (128)",
        "⚡ Token Throughput",
        "🚨 Alert Channels (0)",
        "🛠️ OpenAPI REST /docs"
    ])

    with pdu.card(title="Cluster Resources"):
        pdu.caption("CPU Allocation (48%)")
        pdu.progress(48)
        pdu.caption("VRAM Usage (88%)")
        pdu.progress(88)
        pdu.caption("PCIe Bandwidth (94%)")
        pdu.progress(94)
        pdu.caption("🟢 All 16 nodes operating at 100%")

# 3. Main Dashboard Header & Quick Action Buttons
with pdu.flex(justify="between", align="center", class_name="mb-4 pb-3 border-b border-border/40"):
    with pdu.column(gap=0):
        pdu.subheader("Real-Time Cluster Telemetry")
        pdu.caption("Streaming in-process telemetry • 0ms API overhead")
    with pdu.row(gap=2):
        pdu.button("📥 Export Parquet")
        pdu.button("⚡ Drain & Rebalance", type="destructive")

# 4. 4 High-Density KPI Metrics
col1, col2, col3, col4 = pdu.columns(4)
with col1: pdu.metric("P99 Inference Latency", "12.8 ms", delta="-2.4ms")
with col2: pdu.metric("VRAM Allocated", "1,180 GB", delta="92.1%")
with col3: pdu.metric("Active Model Pods", "32 / 32", delta="100% OK")
with col4: pdu.metric("Token Throughput", "14.2k t/s", delta="+18%")

# 5. Dual-Series Telemetry Line Chart
with pdu.card(title="Token Throughput (t/s) vs Inference Latency (ms)"):
    pdu.line_chart([140, 110, 125, 75, 60, 45])

# 6. Worker Nodes Real-Time Status Table
pdu.subheader("Active Worker Nodes")
df_nodes = pd.DataFrame({
    "WORKER NODE": ["us-east-h100-01", "us-east-h100-02", "us-east-h100-03"],
    "HARDWARE": ["8x H100 SXM5 80GB", "8x H100 SXM5 80GB", "8x H100 SXM5 80GB"],
    "TEMP": ["64°C", "66°C", "71°C"],
    "GPU LOAD": ["94% VRAM", "92% VRAM", "98% VRAM"],
    "STATUS": ["ONLINE", "ONLINE", "ONLINE"]
})
pdu.table(df_nodes)

if __name__ == "__main__":
    pdu.run(port=8000)