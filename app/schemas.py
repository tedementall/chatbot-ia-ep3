from typing import List, Optional

from pydantic import BaseModel, Field


class TokenRequest(BaseModel):
    client_id: str = Field(..., examples=["whatsapp-connector"])
    client_secret: str = Field(..., examples=["demo-secret"])


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500, examples=["me cobraron de mas en mi factura"])
    session_id: Optional[str] = Field(None, max_length=64, examples=["wa-56912345678"])


class IntentScore(BaseModel):
    intent: str
    probability: float


class TermWeight(BaseModel):
    term: str
    weight: float


class PredictResponse(BaseModel):
    intent: str
    confidence: float
    escalate: bool
    top_intents: List[IntentScore]
    explanation: List[TermWeight]
    model_version: str
    latency_ms: float
    event_id: str


class BatchRequest(BaseModel):
    texts: List[str] = Field(..., min_length=1, max_length=50)


class HealthResponse(BaseModel):
    status: str
    backend: str
    event_bus: str
    model_loaded: bool
