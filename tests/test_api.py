"""Pruebas de integracion de la API (auth, validacion, eventos, rate limiting, seguridad)."""
import time

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import get_settings


def test_health_publico(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["model_loaded"] is True


def test_openapi_y_swagger_disponibles(client):
    assert client.get("/openapi.json").json()["info"]["title"].startswith("Chatbot IA")
    assert client.get("/docs").status_code == 200


def test_token_credenciales_validas(client):
    r = client.post("/auth/token", json={"client_id": "whatsapp-connector", "client_secret": "demo-secret"})
    assert r.status_code == 200 and r.json()["token_type"] == "bearer"


def test_token_credenciales_invalidas(client):
    r = client.post("/auth/token", json={"client_id": "x", "client_secret": "y"})
    assert r.status_code == 401


def test_predict_sin_token_401(client):
    assert client.post("/v1/intents/predict", json={"text": "hola"}).status_code == 401


def test_predict_token_invalido_401(client):
    r = client.post("/v1/intents/predict", json={"text": "hola"}, headers={"Authorization": "Bearer abc"})
    assert r.status_code == 401


def test_predict_token_expirado_401(client):
    s = get_settings()
    old = jwt.encode({"sub": "x", "exp": int(time.time()) - 10}, s.jwt_secret, algorithm="HS256")
    r = client.post("/v1/intents/predict", json={"text": "hola"}, headers={"Authorization": "Bearer " + old})
    assert r.status_code == 401


def test_predict_ok_estructura(client, auth):
    r = client.post("/v1/intents/predict", json={"text": "cuanto debo este mes", "session_id": "s1"}, headers=auth)
    body = r.json()
    assert r.status_code == 200
    assert body["intent"] == "consulta_factura"
    assert {"confidence", "escalate", "top_intents", "explanation", "latency_ms", "event_id"} <= set(body)


@pytest.mark.parametrize("payload", [{}, {"text": ""}, {"text": "a" * 501}])
def test_predict_validacion_422(client, auth, payload):
    assert client.post("/v1/intents/predict", json=payload, headers=auth).status_code == 422


def test_batch_ok_y_limite(client, auth):
    assert len(client.post("/v1/intents/batch", json={"texts": ["hola", "quiero roaming"]}, headers=auth).json()["predictions"]) == 2
    assert client.post("/v1/intents/batch", json={"texts": ["hola"] * 51}, headers=auth).status_code == 422


def test_evento_persistido_y_stats(client, auth):
    before = client.get("/v1/stats", headers=auth).json()["total_predictions"]
    client.post("/v1/intents/predict", json={"text": "quiero hablar con un ejecutivo"}, headers=auth)
    after = client.get("/v1/stats", headers=auth).json()
    assert after["total_predictions"] == before + 1 and after["escalations"] >= 1


def test_escalamiento_genera_evento_escalation(client, auth):
    client.post("/v1/intents/predict", json={"text": "pasame con una persona real", "session_id": "esc-1"}, headers=auth)
    row = client.app.state.db.execute("SELECT reason FROM escalations WHERE session_id='esc-1'").fetchone()
    assert row and row[0] == "solicitud_explicita"


def test_metricas_modelo_endpoint(client, auth):
    assert "test" in client.get("/v1/model/metrics", headers=auth).json()


def test_rate_limiting_429(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT", "3/minute")
    import importlib
    import app.main as main
    importlib.reload(main)
    with TestClient(main.app) as c:
        codes = [c.post("/auth/token", json={"client_id": "x", "client_secret": "y"}).status_code for _ in range(5)]
    assert 429 in codes
    monkeypatch.setenv("RATE_LIMIT", "100000/minute")
    importlib.reload(main)


def test_fallo_de_inferencia_devuelve_502(client, auth, monkeypatch):
    def boom(texts):
        raise RuntimeError("endpoint caido")
    monkeypatch.setattr(client.app.state.predictor, "predict", boom)
    assert client.post("/v1/intents/predict", json={"text": "hola"}, headers=auth).status_code == 502
