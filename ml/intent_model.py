"""Logica compartida del clasificador de intenciones (entrenamiento, inferencia SageMaker y backend local).

Interpretabilidad: el modelo es TF-IDF + regresion logistica, por lo que la contribucion de cada termino a la
clase predicha se calcula como (valor TF-IDF del termino) x (coeficiente del termino para esa clase).
"""
import json
import os

import joblib
import numpy as np

MODEL_FILE = "model.joblib"
METRICS_FILE = "metrics.json"
DEFAULT_THRESHOLD = 0.55


def load_model(model_dir):
    return joblib.load(os.path.join(model_dir, MODEL_FILE))


def load_metrics(model_dir):
    path = os.path.join(model_dir, METRICS_FILE)
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def explain(pipeline, text, class_index, top_k=5):
    """Devuelve los terminos que mas empujan la prediccion hacia la clase `class_index`."""
    vectorizer = pipeline.named_steps["tfidf"]
    classifier = pipeline.named_steps["clf"]
    x = vectorizer.transform([text])
    if x.nnz == 0:
        return []
    names = vectorizer.get_feature_names_out()
    coef = classifier.coef_[class_index]
    contributions = x.toarray()[0] * coef
    order = np.argsort(contributions)[::-1][:top_k]
    return [
        {"term": str(names[i]), "weight": round(float(contributions[i]), 4)}
        for i in order
        if contributions[i] > 0
    ]


def predict(pipeline, texts, threshold=DEFAULT_THRESHOLD, top_k_terms=5, top_k_intents=3):
    """Predice intencion, confianza, decision de escalamiento y explicacion para cada texto."""
    probs = pipeline.predict_proba(texts)
    classes = list(pipeline.classes_)
    results = []
    for text, row in zip(texts, probs):
        order = np.argsort(row)[::-1]
        best = int(order[0])
        confidence = float(row[best])
        results.append(
            {
                "intent": str(classes[best]),
                "confidence": round(confidence, 4),
                "escalate": bool(confidence < threshold or classes[best] == "hablar_agente"),
                "top_intents": [
                    {"intent": str(classes[i]), "probability": round(float(row[i]), 4)}
                    for i in order[:top_k_intents]
                ],
                "explanation": explain(pipeline, text, best, top_k_terms),
            }
        )
    return results
