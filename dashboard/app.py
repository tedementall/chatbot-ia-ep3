"""Dashboard operacional (Streamlit): volumen, intenciones, latencia, escalamientos y metricas del modelo.

    streamlit run dashboard/app.py --server.port 8501
"""
import json
import os
import sqlite3

import pandas as pd
import streamlit as st

DB_PATH = os.environ.get("DB_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "events.db"))
METRICS = os.environ.get("MODEL_DIR", os.path.join(os.path.dirname(__file__), "..", "artifacts"))

st.set_page_config(page_title="Chatbot IA - Dashboard", layout="wide")
st.title("Chatbot de atencion al cliente - Dashboard operacional")
st.caption("Datos desde SQLite alimentada por el worker de RabbitMQ. Se actualiza al presionar 'Actualizar'.")
st.button("Actualizar")


@st.cache_data(ttl=5)
def load(table):
    if not os.path.exists(DB_PATH):
        return pd.DataFrame()
    conn = sqlite3.connect(DB_PATH)
    try:
        return pd.read_sql_query("SELECT * FROM %s" % table, conn)
    except Exception:
        return pd.DataFrame()
    finally:
        conn.close()


pred = load("predictions")
esc = load("escalations")

c1, c2, c3, c4 = st.columns(4)
if pred.empty:
    st.info("Aun no hay predicciones. Envie solicitudes a /v1/intents/predict.")
else:
    lat = pred["latency_ms"]
    c1.metric("Predicciones", len(pred))
    c2.metric("Escalamientos", int(pred["escalate"].sum()), "%.1f%%" % (100 * pred["escalate"].mean()))
    c3.metric("Latencia p50 / p95 (ms)", "%.1f / %.1f" % (lat.quantile(.5), lat.quantile(.95)))
    c4.metric("Confianza media", "%.2f" % pred["confidence"].mean())
    left, right = st.columns(2)
    left.subheader("Intenciones detectadas")
    left.bar_chart(pred["intent"].value_counts())
    right.subheader("Latencia en el tiempo (ms)")
    pred["fecha"] = pd.to_datetime(pred["ts"], unit="s")
    right.line_chart(pred.set_index("fecha")["latency_ms"])
    st.subheader("Ultimas predicciones")
    st.dataframe(pred.sort_values("ts", ascending=False).head(25)[["fecha", "text", "intent", "confidence", "escalate", "latency_ms"]])
    if not esc.empty:
        st.subheader("Cola de escalamiento (hacia agente / CRM)")
        st.dataframe(esc.sort_values("ts", ascending=False).head(25))

mpath = os.path.join(METRICS, "metrics.json")
if os.path.exists(mpath):
    with open(mpath, encoding="utf-8") as fh:
        m = json.load(fh)
    st.subheader("Metricas del modelo (conjunto de prueba)")
    st.json(m["test"])
    st.dataframe(pd.DataFrame(m["per_class"]).T)
    st.subheader("Umbral de confianza: cobertura vs exactitud")
    st.dataframe(pd.DataFrame(m["coverage_curve"]))
