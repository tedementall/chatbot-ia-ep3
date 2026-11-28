# Chatbot IA para atención al cliente - EP3 (ITY1102)

Sistema de IA empresarial (Caso 2): clasificador de intenciones en español servido como AIaaS en **AWS SageMaker**,
detrás de una **API REST (FastAPI + Swagger)**, con **RabbitMQ**, **dashboard Streamlit**, seguridad (JWT, TLS, rate limiting),
pruebas y carga con **Locust**.

> **Dataset sintético:** `ml/generate_dataset.py` genera 2.000 mensajes (10 intenciones). Sirve para demostrar el ciclo
> completo; las métricas son optimistas. Reemplazar `data/intents.csv` (columnas `text,intent`) por datos reales y re-entrenar.

## Arquitectura
`Cliente -> nginx(TLS) -> FastAPI -> SageMaker endpoint` y `FastAPI -> RabbitMQ (chatbot.events) -> Worker -> SQLite -> Dashboard`.
Ver `docs/img/arquitectura.png` y `docs/img/secuencia.png`.

## Inicio rápido (local)
```bash
pip install -r requirements-dev.txt
python ml/generate_dataset.py --out data/intents.csv --per-class 200 --seed 42
python ml/train.py --data data/intents.csv --model-dir artifacts      # genera model.joblib + metrics.json
python -m pytest tests -q                                             # 32 pruebas
uvicorn app.main:app --port 8000                                      # Swagger: http://localhost:8000/docs
streamlit run dashboard/app.py --server.port 8501
```
Probar con curl:
```bash
TOKEN=$(curl -s -X POST localhost:8000/auth/token -H 'Content-Type: application/json' \
  -d '{"client_id":"whatsapp-connector","client_secret":"demo-secret"}' | python -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
curl -s -X POST localhost:8000/v1/intents/predict -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"text":"me cobraron de mas en mi factura","session_id":"demo"}'
```

## Stack completo (Docker + RabbitMQ + TLS)
```bash
cp .env.example .env && ./deploy/gen_selfsigned.sh && docker compose up -d --build
# API https://localhost/docs | RabbitMQ UI http://localhost:15672 (guest/guest) | Dashboard http://localhost:8501
```
## Despliegue en AWS
Ver `docs/GUIA_DESPLIEGUE_AWS.md`. Guion de demo: `docs/GUION_DEMO.md`.

## Endpoints
| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| GET | /health | no | Estado, backend, bus, modelo cargado |
| POST | /auth/token | no | JWT (client credentials, 15 min) |
| POST | /v1/intents/predict | Bearer | Intención, confianza, escalamiento, explicación |
| POST | /v1/intents/batch | Bearer | Hasta 50 textos |
| GET | /v1/model/metrics | Bearer | Métricas del modelo |
| GET | /v1/stats | Bearer | Totales y latencia media |

## Seguridad
JWT HS256 con expiración, rate limiting (slowapi, `RATE_LIMIT`), TLS en nginx, contenedor sin root, secretos por entorno.
Limitaciones: certificado autofirmado y secreto compartido en la demo; en producción usar ACM/Secrets Manager.

## Declaración de uso de IA
Este proyecto se desarrolló con apoyo de un asistente de IA generativa (Claude) para generar código base, documentación y
datos sintéticos; el equipo revisó, ejecutó y validó los resultados.
