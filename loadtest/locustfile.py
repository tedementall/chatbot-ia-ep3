
import os
import random

from locust import HttpUser, between, task
from locust.exception import StopUser
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

PHRASES = [
    "quiero ver mi factura de este mes",
    "me cobraron de mas en mi cuenta",
    "no tengo internet desde ayer",
    "mi router no enciende",
    "quiero cambiar mi plan",
    "quiero hacer la portabilidad de mi numero",
    "quiero dar de baja mi linea",
    "voy a viajar a Peru, funciona mi linea",
    "quiero hablar con un ejecutivo",
    "hola buenas tardes",
    "cuanto debo este mes",
    "internet muy lento",
    "como configuro mi modem",
]


class ChatbotUser(HttpUser):
    wait_time = between(0.5, 1.5)

    def on_start(self):
        self.client.verify = os.environ.get(
            "LOCUST_VERIFY_TLS", "true"
        ).lower() != "false"

        with self.client.post(
            "/auth/token",
            json={
                "client_id": os.environ["API_CLIENT_ID"],
                "client_secret": os.environ["API_CLIENT_SECRET"]
            },
            name="/auth/token",
            catch_response=True
        ) as response:
            try:
                token = response.json().get("access_token")

                if response.status_code != 200 or not token:
                    response.failure("Error de autenticacion")
                    raise StopUser()

                self.headers = {
                    "Authorization": f"Bearer {token}"
                }
            except ValueError:
                response.failure("Respuesta JSON invalida")
                raise StopUser()

    @task(10)
    def predict(self):
        self.client.post(
            "/v1/intents/predict",
            json={
                "text": random.choice(PHRASES),
                "session_id": "lt"
            },
            headers=self.headers,
            name="/v1/intents/predict"
        )

    @task(1)
    def health(self):
        self.client.get("/health", name="/health")
