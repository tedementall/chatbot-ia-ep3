"""Worker RabbitMQ: consume analytics_q y escalation_q y persiste en SQLite (alimenta el dashboard).

    python -m worker.consumer
En produccion, escalation_q se conectaria al CRM Siebel (creacion de caso / handoff a agente).
"""
import json
import logging
import os
import time

import pika

from app import events
from app.config import get_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s worker %(message)s")
log = logging.getLogger("worker")


def run():
    s = get_settings()
    conn_db = events.connect_db()
    while True:
        try:
            conn = pika.BlockingConnection(pika.URLParameters(s.rabbitmq_url))
            ch = conn.channel()
            events.declare_topology(ch)
            ch.basic_qos(prefetch_count=20)

            def make_cb(routing_key):
                def cb(channel, method, props, body):
                    try:
                        events.handle_event(conn_db, routing_key, json.loads(body))
                        channel.basic_ack(method.delivery_tag)
                    except Exception:
                        log.exception("Evento invalido, descartado")
                        channel.basic_nack(method.delivery_tag, requeue=False)
                return cb

            for queue, key in events.QUEUES.items():
                ch.basic_consume(queue, make_cb(key))
            log.info("Consumiendo %s", list(events.QUEUES))
            ch.start_consuming()
        except pika.exceptions.AMQPConnectionError:
            log.warning("RabbitMQ no disponible, reintentando en 5 s")
            time.sleep(5)


if __name__ == "__main__":
    run()
