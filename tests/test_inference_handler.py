"""Pruebas del handler que corre dentro del contenedor de SageMaker (contrato model_fn/input_fn/predict_fn/output_fn)."""
import json
import os

import pytest

import inference
from conftest import ROOT


@pytest.fixture(scope="module")
def model():
    return inference.model_fn(os.path.join(ROOT, "artifacts"))


def test_contrato_sagemaker_extremo_a_extremo(model):
    texts = inference.input_fn(json.dumps({"text": "no tengo internet"}))
    body, ctype = inference.output_fn(inference.predict_fn(texts, model))
    assert ctype == "application/json" and json.loads(body)["predictions"][0]["intent"] == "falla_internet"


def test_input_rechaza_content_type_y_vacios():
    with pytest.raises(ValueError):
        inference.input_fn("{}", "text/csv")
    with pytest.raises(ValueError):
        inference.input_fn(json.dumps({"text": "  "}))
