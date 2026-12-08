"""Prueba de carga con Locust.

Headless:
  locust -f loadtest/locustfile.py --host http://localhost:8000 --headless -u 50 -r 10 -t 60s --csv results/run
Contra AWS: --host https://<IP-o-DNS-EC2> (usar --insecure no existe en locust; con certificado autofirmado
exportar REQUESTS_CA_BUNDLE o apuntar al puerto HTTP 8000 para la medicion).
"""
import os
import random

from locust import HttpUser, between, task

PHRASES = [
    "quiero ver mi factura de este mes", "me cobraron de mas en mi cuenta", "no tengo internet desde ayer",
    "mi router no enciende", "quiero cambiar mi plan", "quiero hacer la portabilidad de mi numero",
    "quiero dar de baja mi linea", "voy a viajar a Peru, funciona mi linea", "quiero hablar con un ejecutivo",
    "hola buenas tardes", "cuanto debo este mes", "internet muy lento", "como configuro mi modem",
]


class ChatbotUser(HttpUser):
    wait_time = between(0.05, 0.3)

    def on_start(self):
        r = self.client.post("/auth/token", json={
            "client_id": os.environ.get("API_CLIENT_ID", "whatsapp-connector"),
            "client_secret": os.environ.get("API_CLIENT_SECRET", "demo-secret")}, name="/auth/token")
        self.headers = {"Authorization": "Bearer " + r.json()["access_token"]}

    @task(10)
    def predict(self):
        self.client.post("/v1/intents/predict", json={"text": random.choice(PHRASES), "session_id": "lt"},
                         headers=self.headers, name="/v1/intents/predict")

    @task(1)
    def health(self):
        self.client.get("/health", name="/health")
