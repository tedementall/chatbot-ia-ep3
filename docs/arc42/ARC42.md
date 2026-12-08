# Documentación de arquitectura (arc42) — Chatbot IA de atención al cliente

Proyecto ITY1102 · Arquitectura de Sistemas de IA · DUOC UC Sede Maipú · Sección 002D. Basada en la plantilla arc42 (https://arc42.org).
Los diagramas C4 están en `docs/c4/` (fuente Mermaid `.mmd` y render `.png`). Las cifras de rendimiento y costo provienen de las pruebas del 28/11/2026 en AWS Academy Learner Lab y de la estimación de AWS Pricing Calculator; el dataset es **sintético**.

## 1. Introducción y objetivos
**Caso.** Chatbot de atención al cliente para una operadora de telecomunicaciones (WhatsApp, CRM Siebel, AWS). El sistema implementado clasifica la intención de cada mensaje, explica la decisión, decide si escala a un agente humano y publica eventos para analítica e integración con el CRM.

| Objetivo de calidad | Meta | Evidencia |
|---|---|---|
| Latencia | p95 < 500 ms extremo a extremo | p95 agregado 370 ms a 100 usuarios (Locust, AWS) |
| Disponibilidad | Servicio continuo en horario comercial | Health check, política `restart: unless-stopped`, alarmas propias en CloudWatch |
| Escalabilidad | Absorber picos sin rediseño | Auto Scaling SageMaker 1–3 instancias |
| Seguridad | Acceso autenticado y cifrado en tránsito | JWT, TLS, rate limiting, IAM |
| Mantenibilidad | Cambiar modelo sin tocar la API | Backend intercambiable por variable de entorno |
| Entrega | Despliegue repetible y verificado | CI (4 ejecuciones verdes) y CD con smoke test (1 ejecución verde) |

**Stakeholders.** Clientes finales (resultado correcto y rápido); agentes de soporte (reciben escalamientos con contexto); equipo de operaciones (monitoreo); negocio (costo y satisfacción); docente evaluador; equipo de desarrollo.

## 2. Restricciones
- AWS Academy Learner Lab: rol `LabRole`, crédito limitado (US$50), sesiones de 4 horas, sin recursos persistentes garantizados; el endpoint debe eliminarse tras las pruebas.
- Dataset sintético en español (no hay conversaciones reales etiquetadas).
- Modelo ligero en CPU (sin GPU).
- Integraciones con WhatsApp y Siebel solo propuestas (sin credenciales reales).
- Certificado TLS autofirmado en la demostración.
- Equipo de cuatro estudiantes, dos semanas para el encargo.
- La IP pública de la EC2 cambia al detenerla; el CD se ejecuta con un runner dentro del servidor para no depender de llaves SSH externas.

## 3. Contexto y alcance
Ver `docs/c4/c1_contexto.png`.

| Interfaz externa | Dirección | Protocolo | Estado |
|---|---|---|---|
| WhatsApp Business API / cliente web | entrada | HTTPS, JSON, JWT | propuesta; cliente curl/Postman/Locust probado |
| CRM Siebel | salida (cola `escalation_q`) | AMQP → adaptador | propuesta |
| SageMaker Runtime | salida | HTTPS, IAM SigV4 | implementada |
| CloudWatch | salida | métricas nativas | implementada |

Flujo general de datos: mensaje → API → modelo → respuesta síncrona; en paralelo, evento asíncrono → RabbitMQ → worker → SQLite → dashboard.

## 4. Estrategia de solución
1. **AIaaS (SageMaker)** para servir el modelo: endpoint gestionado, escalado y métricas nativas.
2. **API REST con contrato OpenAPI** como único punto de entrada (FastAPI).
3. **Event-driven con Pub/Sub** (RabbitMQ topic) para desacoplar analítica y escalamiento de la respuesta al cliente.
4. **Contenedores** (Docker Compose en EC2) para empaquetar API, worker, dashboard y broker.
5. **Seguridad por capas**: TLS, JWT, rate limiting, validación, mínimo privilegio.
6. **Calidad automatizada**: pytest, ruff, bandit, pip-audit, CI/CD y prueba de humo.

## 5. Vista de bloques de construcción
- Nivel 1 (contexto): `c1_contexto.png`.
- Nivel 2 (contenedores): `c2_contenedores.png` — nginx, API, RabbitMQ, worker, SQLite, dashboard, SageMaker, S3, CloudWatch.
- Nivel 3 (componentes de la API): `c3_componentes.png` — rate limiter, seguridad, esquemas, controladores, predictor, publicador de eventos, configuración.
- Nivel 4 (código): `c4_codigo.png` — abstracciones `Predictor` y `EventBus` (contratos implícitos de Python) con dos implementaciones cada una.

| Componente | Responsabilidad | Archivo |
|---|---|---|
| Controladores | Rutas, orquestación, manejo de errores (502 controlado) | `app/main.py` |
| Seguridad | Emisión/validación JWT, comparación en tiempo constante | `app/security.py` |
| Esquemas | Validación Pydantic (1–500 caracteres, máx. 50 textos) | `app/schemas.py` |
| Predictor | Local o SageMaker según `PREDICTOR_BACKEND` | `app/predictor.py` |
| Eventos | Bus en memoria o RabbitMQ; persistencia | `app/events.py`, `worker/consumer.py` |
| Modelo | TF-IDF + regresión logística, explicación | `ml/` |
| Dashboard | Volumen, intenciones, latencia, escalamientos | `dashboard/app.py` |

## 6. Vista de tiempo de ejecución
**Escenario A — predicción.** Cliente solicita token (`POST /auth/token`) → recibe JWT de 15 min → `POST /v1/intents/predict` con Bearer → la API valida, invoca SageMaker, publica `prediction.created` (y `escalation.triggered` si corresponde) y responde con intención, confianza, explicación y latencia. Ver `docs/img/secuencia.png`.
**Escenario B — fallo del broker.** La publicación falla, se registra el error y la API **sigue respondiendo** (degradación controlada).
**Escenario C — fallo de inferencia.** La excepción se transforma en HTTP 502 sin filtrar detalles internos.
**Escenario D — pico de carga.** Superado el objetivo de 100 invocaciones/min por instancia, Application Auto Scaling agrega instancias hasta 3 (60 s de cooldown de salida, 300 s de entrada).
**Entrenamiento.** `ml/train.py` en SageMaker (script mode, sklearn 1.2-1, ml.m5.large, ≈ 2 min) → `model.tar.gz` en S3 → endpoint.

## 7. Vista de despliegue
- Región us-east-1. EC2 t3.medium (2 vCPU, 4 GiB), Amazon Linux 2023, EBS gp3 20 GB, Docker Compose con cinco contenedores (nginx, api, rabbitmq, worker, dashboard).
- **CI/CD:** GitHub Actions. CI (`ci.yml`) en push/PR a `main` y `eft`: ruff, pytest, bandit, pip-audit, docker build. CD (`cd.yml`) en un runner autoalojado (servicio systemd en la EC2) solo tras CI exitoso por push a `main` del mismo repositorio; entorno `production` limitado a `main`; ejecuta `docker compose up -d --build` y `deploy/smoke_test.py` con reintentos.
- SageMaker endpoint `chatbot-intent-endpoint`, ml.m5.large, variante AllTraffic, 1–3 instancias.
- S3 para datos y artefactos; CloudWatch para métricas/alarmas.
- Seguridad de red: solo 443 (API) y 8501 (dashboard) expuestos; el endpoint de SageMaker no es público.

**Dimensionamiento.** t3.medium: cinco contenedores simultáneos caben en 4 GiB; la API satura ≈ 270 req/s locales con 2 vCPU. Con Locust a 100 usuarios sobre HTTPS desde un PC externo se midieron 82 req/s sin fallos. Demanda de negocio esperada del caso: bajo-media (miles de conversaciones por día), muy por debajo de la capacidad medida.

**Costo (AWS Pricing Calculator, 24×30):** SageMaker 82,81 + EC2/EBS 31,97 + S3 0,03 + CloudWatch 0,72 + IPv4 3,65 = **US$119,18/mes** (US$1.430,16/año). No es el consumo real del Learner Lab.

## 8. Conceptos transversales
- **Seguridad:** JWT HS256 de 15 min (client credentials), TLS en nginx, rate limiting 120/min por IP, validación de entrada, contenedor sin root, secretos por entorno (generados aleatorios en el servidor, `.env` fuera del repositorio), RabbitMQ con clave, sin credenciales por defecto en el smoke test, IAM sobre SageMaker. Mejora: Secrets Manager, ACM+ALB, WAF.
- **Observabilidad:** `/health`, logs de aplicación, dashboard Streamlit, CloudWatch (invocaciones, ModelLatency, 4XX/5XX), alarmas propias `chatbot-5xx` (Invocation5XXErrors ≥ 5 en 1 min) y `chatbot-latencia-p95` (ModelLatency p95 ≥ 800 ms, 3 periodos), creadas con `deploy/create_alarms.py` y en estado OK; tema SNS creado (no se probó la entrega del correo).
- **Resiliencia:** colas durables con ack manual, degradación si falla RabbitMQ, 502 controlado, Auto Scaling.
- **Interpretabilidad:** top-3 intenciones y términos con mayor contribución (TF-IDF × coeficiente).
- **Gobernanza del modelo:** versión `intent-tfidf-lr-v1` incluida en cada respuesta; umbral de escalamiento 0,55 recalibrable.

## 9. Decisiones de arquitectura (ADR)
| # | Decisión | Alternativas | Motivo |
|---|---|---|---|
| 1 | Clasificador TF-IDF + LR | LLM/RAG, BERT | CPU, interpretable, métricas claras, costo bajo; LLM como capa futura |
| 2 | SageMaker endpoint (AIaaS) | Modelo dentro de EC2; Lambda | Escalado y métricas gestionadas, mismo contrato; Lambda tiene cold start y límites de tamaño |
| 3 | FastAPI | Flask, Django REST | OpenAPI/Swagger automático, validación Pydantic, buen rendimiento |
| 4 | RabbitMQ (topic) | Kafka, SQS/SNS | Enrutamiento por clave, ack por mensaje, operación simple |
| 5 | Docker Compose en EC2 | EKS/ECS | Cinco contenedores y un nodo: Kubernetes agrega complejidad sin beneficio en este volumen |
| 6 | SQLite WAL | RDS/DynamoDB | Suficiente para demo; migrar en producción |
| 7 | JWT client credentials | API Key, Cognito | Coherente con conector WhatsApp (EP2); Cognito en producción |
| 8 | GitHub Actions con runner autoalojado en EC2 | Jenkins, CodePipeline, SSH desde runners de GitHub | Integrado al repositorio; sin llaves SSH en GitHub ni puerto 22 abierto a internet; riesgo: el runner comparte servidor con la app |

## 10. Requisitos de calidad (escenarios)
| Atributo | Escenario | Medida / resultado |
|---|---|---|
| Latencia | 100 usuarios concurrentes por HTTPS | p95 370 ms, p99 940 ms (meta p95 < 500 ms cumplida en p95; p99 no) |
| Disponibilidad | Caída de un contenedor | Reinicio por Docker (`restart: unless-stopped`, agregado tras las pruebas AWS); health check cada 30 s |
| Escalabilidad | Superar 100 inv/min por instancia | Escala 1→3 en 3 min 14 s (terminó tras la prueba) |
| Seguridad | Petición sin token / token vencido / exceso de tasa | 401 / 401 / 429 (pruebas automatizadas) |
| Resiliencia | Falla del bus o del modelo | API continúa / 502 controlado |
| Mantenibilidad | Cambiar de modelo o de backend | Cambio de variable de entorno, mismo contrato |

## 11. Riesgos y deuda técnica
| Riesgo | Prob. | Impacto | Mitigación |
|---|---|---|---|
| Métricas optimistas por datos sintéticos | Alta | Alto | Etiquetar datos reales, reentrenar, recalibrar umbral |
| Deriva de datos (jerga, campañas nuevas) | Media | Alto | Monitoreo de confianza media y tasa de escalamiento; reentrenamiento periódico |
| Sobrecosto por endpoint 24/7 | Media | Medio | Scheduled scaling, apagar en pruebas, serverless inference |
| Punto único de falla (una EC2, SQLite) | Media | Alto | ALB + 2 AZ, RDS, Amazon MQ |
| Secreto compartido / TLS autofirmado | Media | Medio | Secrets Manager, ACM, WAF, rotación |
| Latencia de cola (p99 940 ms) | Media | Medio | Más workers, caché, batching, ALB |
| Integraciones externas no probadas | Alta | Medio | Adaptadores con contrato de eventos; pruebas con sandbox del proveedor |
| Runner de CD en el mismo servidor que la app | Baja | Alto | Solo push a main del mismo repositorio; a futuro revisor obligatorio, runner efímero o CodeDeploy |
| Límites del Learner Lab (sesión 4 h, crédito) | Alta | Medio | Scripts de recreación (`deploy/`), guía de despliegue |

## 12. Glosario
**AIaaS:** IA como servicio gestionado. **C4:** modelo de diagramas de contexto, contenedores, componentes y código. **JWT:** token firmado de acceso. **Pub/Sub:** publicación/suscripción. **Target tracking:** política de escalado que mantiene una métrica objetivo. **F1 macro:** promedio del F1 de cada clase. **p95/p99:** latencia bajo la cual cae el 95 % / 99 % de las solicitudes.
