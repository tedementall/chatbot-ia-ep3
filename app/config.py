"""Configuracion centralizada por variables de entorno (ver .env.example). Se lee al instanciar."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _get(name, default):
    return os.environ.get(name, default)


class Settings:
    def __init__(self):
        self.model_dir = _get("MODEL_DIR", str(ROOT / "artifacts"))
        self.predictor_backend = _get("PREDICTOR_BACKEND", "local")      # local | sagemaker
        self.sagemaker_endpoint = _get("SAGEMAKER_ENDPOINT", "chatbot-intent-endpoint")
        self.aws_region = _get("AWS_REGION", "us-east-1")
        self.event_bus = _get("EVENT_BUS", "memory")                      # memory | rabbitmq
        self.rabbitmq_url = _get("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/%2F")
        self.db_path = _get("DB_PATH", str(ROOT / "data" / "events.db"))
        self.jwt_secret = _get("JWT_SECRET", "cambiar-este-secreto-en-produccion-32b")
        self.jwt_ttl_seconds = int(_get("JWT_TTL_SECONDS", "900"))
        self.client_id = _get("API_CLIENT_ID", "whatsapp-connector")
        self.client_secret = _get("API_CLIENT_SECRET", "demo-secret")
        self.rate_limit = _get("RATE_LIMIT", "120/minute")
        self.escalation_threshold = float(_get("ESCALATION_THRESHOLD", "0.55"))


def get_settings():
    return Settings()
