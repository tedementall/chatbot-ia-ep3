import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "ml"))
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ["EVENT_BUS"] = "memory"
os.environ["PREDICTOR_BACKEND"] = "local"
os.environ["RATE_LIMIT"] = "100000/minute"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def auth(client):
    r = client.post("/auth/token", json={"client_id": "whatsapp-connector", "client_secret": "demo-secret"})
    return {"Authorization": "Bearer " + r.json()["access_token"]}
