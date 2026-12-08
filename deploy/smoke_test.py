"""Prueba de humo contra un despliegue: salud, autenticación, predicción y rechazo sin token. Sale con código 1 si falla."""
import argparse
import os
import sys

import requests

ap = argparse.ArgumentParser()
ap.add_argument("--url", required=True)
ap.add_argument("--insecure", action="store_true", help="acepta certificado autofirmado (demo)")
a = ap.parse_args()
base, verify = a.url.rstrip("/"), not a.insecure
cid = os.environ.get("API_CLIENT_ID", "whatsapp-connector")
sec = os.environ.get("API_CLIENT_SECRET", "demo-secret")


def check(name, ok):
    print(("OK   " if ok else "FALLA"), name)
    return ok


res = []
r = requests.get(base + "/health", verify=verify, timeout=10)
res.append(check("GET /health 200 y modelo cargado", r.status_code == 200 and r.json().get("model_loaded")))
sin = requests.post(base + "/v1/intents/predict", json={"text": "hola"}, verify=verify, timeout=10)
res.append(check("predict sin token -> 401", sin.status_code == 401))
t = requests.post(base + "/auth/token", json={"client_id": cid, "client_secret": sec}, verify=verify, timeout=10)
res.append(check("POST /auth/token 200", t.status_code == 200))
if t.status_code == 200:
    h = {"Authorization": "Bearer " + t.json()["access_token"]}
    p = requests.post(base + "/v1/intents/predict", json={"text": "no tengo internet"}, headers=h, verify=verify, timeout=30)
    res.append(check("predict -> falla_internet", p.status_code == 200 and p.json().get("intent") == "falla_internet"))
sys.exit(0 if all(res) else 1)
