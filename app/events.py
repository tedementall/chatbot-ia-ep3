"""Mensajeria asincrona (RabbitMQ) con respaldo en memoria, y almacen SQLite compartido con el dashboard.

Exchange topic `chatbot.events`:
  prediction.created   -> cola analytics_q   (todas las predicciones, alimenta el dashboard)
  escalation.triggered -> cola escalation_q  (casos derivados a un agente humano / CRM Siebel)
"""
import json
import sqlite3
import threading
import time
import uuid

from .config import get_settings

EXCHANGE = "chatbot.events"
QUEUES = {"analytics_q": "prediction.created", "escalation_q": "escalation.triggered"}

_lock = threading.Lock()


def connect_db(path=None):
    path = path or get_settings().db_path
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""CREATE TABLE IF NOT EXISTS predictions (
        event_id TEXT PRIMARY KEY, ts REAL, session_id TEXT, text TEXT, intent TEXT,
        confidence REAL, escalate INTEGER, latency_ms REAL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS escalations (
        event_id TEXT PRIMARY KEY, ts REAL, session_id TEXT, intent TEXT, confidence REAL, reason TEXT)""")
    conn.commit()
    return conn


def handle_event(conn, routing_key, event):
    """Persistencia de un evento (la usan el worker de RabbitMQ y el bus en memoria)."""
    with _lock:
        if routing_key == "prediction.created":
            conn.execute("INSERT OR REPLACE INTO predictions VALUES (?,?,?,?,?,?,?,?)",
                         (event["event_id"], event["ts"], event.get("session_id"), event["text"], event["intent"],
                          event["confidence"], int(event["escalate"]), event["latency_ms"]))
        elif routing_key == "escalation.triggered":
            conn.execute("INSERT OR REPLACE INTO escalations VALUES (?,?,?,?,?,?)",
                         (event["event_id"], event["ts"], event.get("session_id"), event["intent"],
                          event["confidence"], event["reason"]))
        conn.commit()


class MemoryBus:
    name = "memory"

    def __init__(self, conn):
        self.conn = conn

    def publish(self, routing_key, event):
        handle_event(self.conn, routing_key, event)


class RabbitBus:
    name = "rabbitmq"

    def __init__(self, url):
        import pika
        self.pika = pika
        self.params = pika.URLParameters(url)
        self._connect()

    def _connect(self):
        self.conn = self.pika.BlockingConnection(self.params)
        self.ch = self.conn.channel()
        declare_topology(self.ch)

    def publish(self, routing_key, event):
        body = json.dumps(event, ensure_ascii=False)
        props = self.pika.BasicProperties(delivery_mode=2, content_type="application/json")
        try:
            self.ch.basic_publish(EXCHANGE, routing_key, body, props)
        except Exception:
            self._connect()  # reconexion simple y reintento unico
            self.ch.basic_publish(EXCHANGE, routing_key, body, props)


def declare_topology(ch):
    ch.exchange_declare(EXCHANGE, exchange_type="topic", durable=True)
    for queue, key in QUEUES.items():
        ch.queue_declare(queue, durable=True)
        ch.queue_bind(queue, EXCHANGE, key)


def build_bus(conn):
    s = get_settings()
    if s.event_bus == "rabbitmq":
        return RabbitBus(s.rabbitmq_url)
    return MemoryBus(conn)


def new_event(text, session_id, result, latency_ms):
    return {"event_id": str(uuid.uuid4()), "ts": time.time(), "session_id": session_id, "text": text,
            "intent": result["intent"], "confidence": result["confidence"], "escalate": result["escalate"],
            "latency_ms": latency_ms}
