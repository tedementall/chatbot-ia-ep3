"""Pruebas unitarias del modelo y del dataset."""
import csv
import json
import os

import pytest

from conftest import ROOT
from generate_dataset import generate, strip_accents
from intent_model import explain, load_model, predict

MODEL_DIR = os.path.join(ROOT, "artifacts")


@pytest.fixture(scope="module")
def pipeline():
    return load_model(MODEL_DIR)


def test_dataset_balanceado_y_sin_duplicados():
    rows = generate(30, 1)
    assert len(rows) == 300
    assert len({strip_accents(t.lower()) for t, _ in rows}) == 300


def test_dataset_reproducible():
    assert generate(10, 7) == generate(10, 7)


@pytest.mark.parametrize("text,expected", [
    ("quiero ver mi factura de este mes", "consulta_factura"),
    ("me cobraron de mas", "reclamo_cobro"),
    ("no tengo internet desde ayer", "falla_internet"),
    ("quiero hablar con un ejecutivo", "hablar_agente"),
    ("voy a viajar a Peru, funciona mi linea", "roaming_viaje"),
    ("quiero dar de baja mi linea", "baja_servicio"),
])
def test_prediccion_casos_conocidos(pipeline, text, expected):
    assert predict(pipeline, [text])[0]["intent"] == expected


def test_probabilidades_validas(pipeline):
    r = predict(pipeline, ["hola"])[0]
    assert 0 <= r["confidence"] <= 1
    assert sum(i["probability"] for i in r["top_intents"]) <= 1.0001
    assert r["top_intents"][0]["probability"] == r["confidence"]


def test_escalamiento_por_baja_confianza(pipeline):
    r = predict(pipeline, ["xqzv plmk"], threshold=0.9)[0]
    assert r["escalate"] is True


def test_escalamiento_por_solicitud_explicita(pipeline):
    assert predict(pipeline, ["necesito un agente humano"])[0]["escalate"] is True


def test_explicacion_contiene_terminos_del_texto(pipeline):
    text = "me cobraron de mas en mi factura"
    exp = explain(pipeline, text, list(pipeline.classes_).index("reclamo_cobro"))
    assert exp and any(e["term"].split()[0] in text for e in exp)


def test_metricas_minimas_registradas():
    with open(os.path.join(MODEL_DIR, "metrics.json"), encoding="utf-8") as fh:
        m = json.load(fh)
    assert m["test"]["f1_macro"] >= 0.9 and len(m["classes"]) == 10
