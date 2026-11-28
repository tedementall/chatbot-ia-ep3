"""Resume los CSV de Locust: p50/p95/p99, throughput y tasa de error (para el informe)."""
import json
import sys

import pandas as pd

prefix = sys.argv[1] if len(sys.argv) > 1 else "results/run"
st = pd.read_csv(prefix + "_stats.csv")
row = st[st["Name"] == "Aggregated"].iloc[0]
out = {
    "requests": int(row["Request Count"]), "failures": int(row["Failure Count"]),
    "error_rate_pct": round(100 * row["Failure Count"] / max(row["Request Count"], 1), 3),
    "throughput_rps": round(float(row["Requests/s"]), 1),
    "avg_ms": round(float(row["Average Response Time"]), 1),
    "p50_ms": float(row["50%"]), "p95_ms": float(row["95%"]), "p99_ms": float(row["99%"]),
}
print(json.dumps(out, indent=2))
