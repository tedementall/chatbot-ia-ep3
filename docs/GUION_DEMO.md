# Guion de demo en vivo (≈ 4 min dentro de los 15)

1. **Swagger** (`/docs`): mostrar endpoints y esquema OpenAPI. (20 s)
2. **Autenticación**: `POST /auth/token` -> copiar JWT; mostrar 401 sin token. (30 s)
3. **Predicción**: "me cobraron de más en mi factura" -> `reclamo_cobro`, confianza y términos explicativos. (40 s)
4. **Escalamiento**: "quiero hablar con un ejecutivo" -> `escalate: true`; mostrar en dashboard la cola de escalamiento. (40 s)
5. **curl/Postman** desde terminal con el mismo flujo. (30 s)
6. **Dashboard** (`:8501`): volumen, intenciones, latencia p50/p95. (30 s)
7. **Flujo completo**: RabbitMQ UI/`list_queues` + CloudWatch Invocations subiendo. (40 s)
8. **Plan B** si falla internet/AWS: ejecutar local `uvicorn app.main:app` y mostrar capturas del despliegue.
