"""API REST del chatbot inteligente (clasificador de intenciones). Swagger en /docs, OpenAPI en /openapi.json."""
import logging
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address

from . import events
from .config import get_settings
from .predictor import MODEL_VERSION, build_predictor
from .schemas import (BatchRequest, HealthResponse, PredictRequest, PredictResponse, TokenRequest, TokenResponse)
from .security import issue_token, require_auth

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("chatbot-api")
limiter = Limiter(key_func=get_remote_address, default_limits=[get_settings().rate_limit])


@asynccontextmanager
async def lifespan(app):
    app.state.predictor = build_predictor()
    app.state.db = events.connect_db()
    app.state.bus = events.build_bus(app.state.db)
    log.info("API lista | backend=%s bus=%s", app.state.predictor.name, app.state.bus.name)
    yield


app = FastAPI(
    title="Chatbot IA - API de clasificacion de intenciones",
    description="Servicio AIaaS para atencion al cliente (Caso 2). Clasifica la intencion de un mensaje, "
                "explica la decision y publica eventos en RabbitMQ.",
    version="1.0.0", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)


@app.get("/health", response_model=HealthResponse, tags=["operacion"])
@limiter.exempt
def health(request: Request):
    p = request.app.state.predictor
    return HealthResponse(status="ok", backend=p.name, event_bus=request.app.state.bus.name, model_loaded=bool(p.loaded))


@app.post("/auth/token", response_model=TokenResponse, tags=["seguridad"])
def token(request: Request, body: TokenRequest):
    access, ttl = issue_token(body.client_id, body.client_secret)
    return TokenResponse(access_token=access, expires_in=ttl)


def _run(request, text, session_id):
    started = time.perf_counter()
    try:
        result = request.app.state.predictor.predict([text])[0]
    except Exception as exc:  # fallo del modelo/endpoint
        log.exception("Error de inferencia")
        raise HTTPException(502, "Servicio de inferencia no disponible") from exc
    latency = round((time.perf_counter() - started) * 1000, 3)
    event = events.new_event(text, session_id, result, latency)
    bus = request.app.state.bus
    try:
        bus.publish("prediction.created", event)
        if result["escalate"]:
            reason = "solicitud_explicita" if result["intent"] == "hablar_agente" else "baja_confianza"
            bus.publish("escalation.triggered", {**event, "reason": reason})
    except Exception:
        log.exception("No se pudo publicar el evento (la respuesta al cliente continua)")
    return result, latency, event["event_id"]


@app.post("/v1/intents/predict", response_model=PredictResponse, tags=["inferencia"])
def predict_intent(request: Request, body: PredictRequest, _claims=Depends(require_auth)):
    result, latency, event_id = _run(request, body.text.strip(), body.session_id)
    return PredictResponse(**result, model_version=MODEL_VERSION, latency_ms=latency, event_id=event_id)


@app.post("/v1/intents/batch", tags=["inferencia"])
def predict_batch(request: Request, body: BatchRequest, _claims=Depends(require_auth)):
    texts = [t.strip() for t in body.texts]
    if not all(texts):
        raise HTTPException(422, "Los textos no pueden estar vacios")
    return {"predictions": request.app.state.predictor.predict(texts), "model_version": MODEL_VERSION}


@app.get("/v1/model/metrics", tags=["modelo"])
def model_metrics(request: Request, _claims=Depends(require_auth)):
    return request.app.state.predictor.metrics


@app.get("/v1/stats", tags=["operacion"])
def stats(request: Request, _claims=Depends(require_auth)):
    db = request.app.state.db
    total, esc, avg = db.execute("SELECT COUNT(*), COALESCE(SUM(escalate),0), COALESCE(AVG(latency_ms),0) FROM predictions").fetchone()
    return {"total_predictions": total, "escalations": int(esc), "avg_latency_ms": round(avg, 3)}
