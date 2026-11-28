"""Capa de prediccion: modelo local (desarrollo/pruebas) o endpoint de SageMaker (produccion en AWS)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ml"))
from intent_model import load_metrics, load_model, predict  # noqa: E402

from .config import get_settings

MODEL_VERSION = "intent-tfidf-lr-v1"


class LocalPredictor:
    name = "local"

    def __init__(self, model_dir):
        self.pipeline = load_model(model_dir)
        self.metrics = load_metrics(model_dir)
        self.threshold = get_settings().escalation_threshold

    @property
    def loaded(self):
        return self.pipeline is not None

    def predict(self, texts):
        return predict(self.pipeline, texts, threshold=self.threshold)


class SageMakerPredictor:
    name = "sagemaker"

    def __init__(self, endpoint, region, model_dir):
        import boto3
        self.client = boto3.client("sagemaker-runtime", region_name=region)
        self.endpoint = endpoint
        self.metrics = load_metrics(model_dir)
        self.loaded = True

    def predict(self, texts):
        resp = self.client.invoke_endpoint(EndpointName=self.endpoint, ContentType="application/json",
                                           Body=json.dumps({"texts": texts}))
        return json.loads(resp["Body"].read())["predictions"]


def build_predictor():
    s = get_settings()
    if s.predictor_backend == "sagemaker":
        return SageMakerPredictor(s.sagemaker_endpoint, s.aws_region, s.model_dir)
    return LocalPredictor(s.model_dir)
