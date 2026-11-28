"""Handler de inferencia para el endpoint de SageMaker (contenedor scikit-learn).

Entrada  (application/json): {"text": "..."}  o  {"texts": ["...", "..."]}
Salida   (application/json): {"predictions": [{intent, confidence, escalate, top_intents, explanation}], "model_version": "..."}
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from intent_model import load_metrics, load_model, predict  # noqa: E402

MAX_BATCH = 50


def model_fn(model_dir):
    return {"pipeline": load_model(model_dir), "metrics": load_metrics(model_dir)}


def input_fn(request_body, content_type="application/json"):
    if content_type != "application/json":
        raise ValueError("Content-Type no soportado: %s" % content_type)
    payload = json.loads(request_body)
    texts = payload.get("texts") or ([payload["text"]] if "text" in payload else [])
    if not texts or not all(isinstance(t, str) and t.strip() for t in texts):
        raise ValueError("Se requiere 'text' o 'texts' con cadenas no vacias")
    if len(texts) > MAX_BATCH:
        raise ValueError("Maximo %d textos por solicitud" % MAX_BATCH)
    return texts


def predict_fn(texts, model):
    threshold = model["metrics"].get("escalation_threshold", 0.55)
    return predict(model["pipeline"], texts, threshold=threshold)


def output_fn(predictions, accept="application/json"):
    return json.dumps({"predictions": predictions, "model_version": "intent-tfidf-lr-v1"}, ensure_ascii=False), "application/json"
