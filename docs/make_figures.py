"""Genera las figuras del informe a partir de artifacts/metrics.json y results/*.csv."""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(R, "docs", "img")
m = json.load(open(os.path.join(R, "artifacts", "metrics.json"), encoding="utf-8"))
NAVY, TEAL, RED, GREY = "#1F3A5F", "#2A9D8F", "#C0392B", "#6B7280"


def box(ax, x, y, w, h, text, color=NAVY, fs=8.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=color, ec="none"))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", color="white", fontsize=fs, fontweight="bold")


def arrow(ax, x1, y1, x2, y2, label=None, ly=0.12):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="->", color=GREY, lw=1.4))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + ly, label, ha="center", fontsize=7, color=GREY)


def architecture():
    fig, ax = plt.subplots(figsize=(10, 4.6)); ax.set_xlim(0, 10); ax.set_ylim(0, 4.6); ax.axis("off")
    ax.add_patch(FancyBboxPatch((2.1, 0.2), 7.7, 4.1, boxstyle="round,pad=0.02,rounding_size=0.1", fc="#EEF2F7", ec=GREY, ls="--"))
    ax.text(2.25, 4.1, "AWS (us-east-1) - AWS Academy", fontsize=8, color=GREY)
    box(ax, 0.1, 3.0, 1.5, 0.7, "Cliente\nWhatsApp / Web", GREY)
    box(ax, 0.1, 1.2, 1.5, 0.7, "Locust / Postman", GREY)
    box(ax, 2.4, 2.1, 1.8, 1.0, "nginx (TLS)\n+ EC2 Docker\nFastAPI", NAVY)
    box(ax, 5.0, 3.2, 1.9, 0.7, "SageMaker Endpoint\n(auto scaling 1-3)", TEAL)
    box(ax, 5.0, 2.0, 1.9, 0.7, "RabbitMQ\nchatbot.events", NAVY)
    box(ax, 7.6, 2.0, 1.9, 0.7, "Worker\n(consumidor)", NAVY)
    box(ax, 7.6, 0.6, 1.9, 0.7, "SQLite -> Dashboard\nStreamlit :8501", NAVY)
    box(ax, 2.4, 0.6, 1.8, 0.7, "CloudWatch\nmetricas / alarmas", "#B7791F")
    box(ax, 7.6, 3.2, 1.9, 0.7, "CRM Siebel\n(escalamiento)", GREY)
    arrow(ax, 1.6, 3.35, 2.4, 2.8, "HTTPS+JWT", 0.25); arrow(ax, 1.6, 1.55, 2.4, 2.3, "HTTPS", -0.3)
    arrow(ax, 4.2, 2.9, 5.0, 3.55, "invoke", 0.2); arrow(ax, 4.2, 2.35, 5.0, 2.35, "publish", -0.3)
    arrow(ax, 6.9, 2.35, 7.6, 2.35, "consume"); arrow(ax, 8.55, 2.0, 8.55, 1.3)
    arrow(ax, 8.55, 2.7, 8.55, 3.2, None); ax.text(8.65, 2.85, "escalation_q", fontsize=7, color=GREY)
    arrow(ax, 5.0, 3.3, 4.0, 1.3, None); ax.text(4.15, 1.55, "metricas", fontsize=7, color=GREY)
    fig.savefig(os.path.join(OUT, "arquitectura.png"), dpi=200, bbox_inches="tight"); plt.close(fig)


def sequence():
    actors = ["Cliente", "FastAPI", "SageMaker", "RabbitMQ", "Worker", "Dashboard"]
    xs = np.linspace(0.7, 9.3, len(actors))
    fig, ax = plt.subplots(figsize=(10, 4.8)); ax.set_xlim(0, 10); ax.set_ylim(0, 6); ax.axis("off")
    for x, a in zip(xs, actors):
        box(ax, x - 0.65, 5.3, 1.3, 0.45, a, NAVY, 8)
        ax.plot([x, x], [0.2, 5.3], color=GREY, lw=0.8, ls=":")
    steps = [(0, 1, "1. POST /auth/token", 4.8), (1, 0, "2. JWT (15 min)", 4.4), (0, 1, "3. POST /v1/intents/predict + Bearer", 3.9),
             (1, 2, "4. invoke_endpoint {texts}", 3.5), (2, 1, "5. intent, confianza, explicacion", 3.1),
             (1, 3, "6. publish prediction.created / escalation.triggered", 2.6), (1, 0, "7. 200 JSON (sin esperar al worker)", 2.2),
             (3, 4, "8. entrega asincrona (analytics_q, escalation_q)", 1.7), (4, 5, "9. escribe SQLite; dashboard lee", 1.2)]
    for a, b, t, y in steps:
        ax.annotate("", xy=(xs[b], y), xytext=(xs[a], y), arrowprops=dict(arrowstyle="->", color=TEAL if a < b else RED, lw=1.3))
        ax.text((xs[a] + xs[b]) / 2, y + 0.08, t, ha="center", fontsize=7)
    fig.savefig(os.path.join(OUT, "secuencia.png"), dpi=200, bbox_inches="tight"); plt.close(fig)


def confusion():
    cm = np.array(m["confusion_matrix"]); labels = m["classes"]
    fig, ax = plt.subplots(figsize=(6.4, 5.2))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(labels))); ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=60, ha="right", fontsize=7); ax.set_yticklabels(labels, fontsize=7)
    for i in range(len(labels)):
        for j in range(len(labels)):
            if cm[i, j]:
                ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=7, color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_xlabel("Prediccion"); ax.set_ylabel("Real"); ax.set_title("Matriz de confusion (test, n=%d)" % m["n_test"], fontsize=10)
    fig.savefig(os.path.join(OUT, "confusion.png"), dpi=200, bbox_inches="tight"); plt.close(fig)


def threshold():
    c = pd.DataFrame(m["coverage_curve"])
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.plot(c["threshold"], c["coverage"] * 100, marker="o", color=TEAL, label="Cobertura (% atendido por el bot)")
    ax.plot(c["threshold"], c["accuracy_on_covered"] * 100, marker="s", color=NAVY, label="Exactitud sobre lo atendido (%)")
    ax.axvline(m["escalation_threshold"], color=RED, ls="--", lw=1); ax.text(m["escalation_threshold"] + 0.01, 50, "umbral 0.55", color=RED, fontsize=8)
    ax.set_xlabel("Umbral de confianza"); ax.set_ylabel("%"); ax.legend(fontsize=8); ax.grid(alpha=.3)
    fig.savefig(os.path.join(OUT, "umbral.png"), dpi=200, bbox_inches="tight"); plt.close(fig)


def load():
    rows = []
    for u in (10, 50, 100):
        p = os.path.join(R, "results", "u%d_stats.csv" % u)
        if not os.path.exists(p):
            return
        s = pd.read_csv(p); a = s[s["Name"] == "Aggregated"].iloc[0]
        rows.append((u, a["50%"], a["95%"], a["99%"], a["Requests/s"]))
    d = pd.DataFrame(rows, columns=["u", "p50", "p95", "p99", "rps"])
    fig, ax = plt.subplots(figsize=(6.4, 3.4)); x = np.arange(len(d)); w = .25
    for k, (col, c) in enumerate([("p50", TEAL), ("p95", NAVY), ("p99", RED)]):
        ax.bar(x + (k - 1) * w, d[col], w, label=col, color=c)
    ax.set_xticks(x); ax.set_xticklabels(["%d usuarios" % u for u in d["u"]]); ax.set_ylabel("Latencia (ms)")
    ax2 = ax.twinx(); ax2.plot(x, d["rps"], color="black", marker="o", label="req/s"); ax2.set_ylabel("Throughput (req/s)")
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, fontsize=8, loc="upper left")
    fig.savefig(os.path.join(OUT, "carga_local.png"), dpi=200, bbox_inches="tight"); plt.close(fig)


for f in (architecture, sequence, confusion, threshold, load):
    f()
print(os.listdir(OUT))
