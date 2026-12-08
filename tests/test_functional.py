"""Pruebas funcionales (flujos de negocio de extremo a extremo con el bus en memoria) y de requisitos no funcionales."""
import time

import pytest

FLUJOS = [
    ("me cobraron de más en mi factura", "reclamo_cobro", False),
    ("no tengo internet desde ayer", "falla_internet", False),
    ("quiero hablar con un ejecutivo", "hablar_agente", True),
]


@pytest.mark.parametrize("texto,intencion,escala", FLUJOS)
def test_flujo_cliente_completo(client, auth, texto, intencion, escala):
    """Cliente -> API -> modelo -> evento -> estadísticas."""
    antes = client.get("/v1/stats", headers=auth).json()
    r = client.post("/v1/intents/predict", json={"text": texto, "session_id": "func-1"}, headers=auth).json()
    despues = client.get("/v1/stats", headers=auth).json()
    assert r["intent"] == intencion and r["escalate"] is escala
    assert despues["total_predictions"] == antes["total_predictions"] + 1
    assert despues["escalations"] >= antes["escalations"] + (1 if escala else 0)


def test_rnf_latencia_inferencia_local(client, auth):
    """RNF de latencia: p95 de la API con modelo local por debajo de 100 ms (la meta de negocio es < 500 ms)."""
    tiempos = []
    for _ in range(40):
        t0 = time.perf_counter()
        assert client.post("/v1/intents/predict", json={"text": "quiero cambiar de plan"}, headers=auth).status_code == 200
        tiempos.append((time.perf_counter() - t0) * 1000)
    tiempos.sort()
    assert tiempos[int(0.95 * len(tiempos)) - 1] < 100


def test_rnf_error_no_expone_detalles(client, auth, monkeypatch):
    """Seguridad: un fallo interno no filtra trazas al cliente."""
    pred = client.app.state.predictor
    monkeypatch.setattr(pred, "predict", lambda texts: (_ for _ in ()).throw(RuntimeError("secreto interno")))
    r = client.post("/v1/intents/predict", json={"text": "hola"}, headers=auth)
    assert r.status_code == 502 and "secreto" not in r.text


def test_contrato_openapi_endpoints_documentados(client):
    paths = client.get("/openapi.json").json()["paths"]
    for ruta in ["/health", "/auth/token", "/v1/intents/predict", "/v1/intents/batch", "/v1/model/metrics", "/v1/stats"]:
        assert ruta in paths


def test_swagger_ui_expone_esquema_de_seguridad(client):
    esquemas = client.get("/openapi.json").json().get("components", {}).get("securitySchemes", {})
    assert esquemas  # HTTP Bearer declarado
