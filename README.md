# Chatbot IA para atención al cliente — EFT (ITY1102)

Sistema de inteligencia artificial empresarial orientado a la clasificación automática de intenciones en mensajes de atención al cliente en español.

El proyecto implementa una arquitectura AIaaS (Artificial Intelligence as a Service) mediante AWS SageMaker, integrando una API REST, procesamiento asíncrono de eventos, mecanismos de seguridad, monitorización y escalamiento automático.

**Integrantes:** Andru Alarcón, Victor Ramos y Antonio Ponce.

**Estado:** despliegue verificado el 08/12/2026. El laboratorio se detuvo tras las pruebas; no se garantiza una URL pública activa.

## Características

- Clasificación automática de 10 intenciones.
- Predicciones con nivel de confianza y explicación.
- Derivación a atención humana según intención o confianza.
- API REST con documentación Swagger.
- Autenticación mediante JWT.
- Comunicación HTTPS mediante Nginx.
- Procesamiento asíncrono mediante RabbitMQ.
- Dashboard de monitorización con Streamlit.
- Escalamiento automático mediante AWS Application Auto Scaling.
- Monitorización mediante Amazon CloudWatch.
- Pruebas automatizadas y pruebas de carga.
- CI/CD con GitHub Actions, runner autohospedado y smoke tests.
- Alarmas CloudWatch y suscripción SNS confirmada.

## Tecnologías utilizadas

| Componente | Tecnología |
|---|---|
| Lenguaje | Python |
| Machine Learning | Scikit-learn |
| Modelo | TF-IDF + Regresión Logística |
| API REST | FastAPI |
| Documentación API | Swagger / OpenAPI |
| Mensajería | RabbitMQ |
| Base de datos | SQLite |
| Dashboard | Streamlit |
| Proxy inverso | Nginx |
| Contenedores | Docker y Docker Compose |
| Infraestructura | AWS EC2 |
| Servicio de IA | AWS SageMaker |
| Almacenamiento | Amazon S3 |
| Monitorización | Amazon CloudWatch |
| Escalamiento | AWS Application Auto Scaling |
| Pruebas automatizadas | Pytest |
| Pruebas de carga | Locust |

## Arquitectura

```mermaid
flowchart LR
    C[Cliente] -->|HTTPS| N[Nginx]
    N --> A[FastAPI]
    A -->|Inferencia| S[AWS SageMaker]
    S --> A
    A -->|Eventos| R[RabbitMQ]
    R --> W[Worker]
    W --> DB[(SQLite)]
    DB --> D[Streamlit]
    S -.-> CW[CloudWatch]
    CW -.-> AS[Application Auto Scaling]
    AS -.-> S
```

La infraestructura de aplicación se ejecuta en una instancia EC2 mediante Docker Compose. Durante las pruebas, el modelo de inteligencia artificial se desplegó como un endpoint administrado de AWS SageMaker.

La comunicación entre los componentes internos se realiza mediante la red privada de Docker.

## Estructura del proyecto

```text
chatbot-ia-ep3/
├── .github/workflows/
├── app/
├── artifacts/
├── dashboard/
├── data/
├── deploy/
├── docs/
├── loadtest/
├── ml/
├── tests/
├── worker/
├── .dockerignore
├── .env.example
├── .gitattributes
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── docker-compose.override.yml
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Modelo de inteligencia artificial

El modelo utiliza TF-IDF para transformar los mensajes de texto en representaciones numéricas y regresión logística para clasificar las intenciones.

El conjunto de datos contiene 2.000 mensajes sintéticos distribuidos de manera equilibrada entre 10 clases.

### Resultados de evaluación

| Métrica | Resultado |
|---|---:|
| Accuracy | 99,75 % |
| Precision macro | 99,76 % |
| Recall macro | 99,75 % |
| F1-score macro | 99,75 % |
| Muestras de prueba | 400 |

Estas métricas corresponden al artefacto de evaluación del proyecto. El conjunto de datos es sintético, por lo que los resultados no garantizan el mismo rendimiento sobre conversaciones reales.

## Infraestructura AWS

| Recurso | Configuración |
|---|---|
| Región | us-east-1 |
| EC2 | t3.medium |
| Sistema operativo | Amazon Linux 2023 |
| Almacenamiento EC2 | 20 GiB gp3 |
| Endpoint SageMaker | chatbot-intent-endpoint |
| Instancia de inferencia | ml.m5.large |
| Variante | AllTraffic |
| Capacidad mínima evaluada | 1 instancia |
| Capacidad máxima evaluada | 3 instancias |
| Objetivo de escalamiento | 100 invocaciones por instancia por minuto |
| Scale-out cooldown | 60 segundos |
| Scale-in cooldown | 300 segundos |

## Instalación local

Crear un entorno virtual:

```bash
python -m venv .venv
```

Activar en Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activar en Linux:

```bash
source .venv/bin/activate
```

Instalar dependencias:

```bash
pip install -r requirements-dev.txt
```

Generar el conjunto de datos y entrenar el modelo local:

```bash
python ml/generate_dataset.py --out data/intents.csv --per-class 200 --seed 42
python ml/train.py --data data/intents.csv --model-dir artifacts
```

## Configuración de variables de entorno

Crear un archivo `.env` utilizando `.env.example` como referencia.

Configurar las siguientes variables:

| Variable | Descripción |
|---|---|
| PREDICTOR_BACKEND | Backend local o sagemaker |
| SAGEMAKER_ENDPOINT | Nombre del endpoint |
| AWS_REGION | Región de AWS |
| JWT_SECRET | Clave privada para JWT |
| JWT_TTL_SECONDS | Duración del token |
| API_CLIENT_ID | Identificador del cliente |
| API_CLIENT_SECRET | Secreto del cliente |
| RATE_LIMIT | Límite de solicitudes |
| ESCALATION_THRESHOLD | Umbral de confianza |
| RABBITMQ_PASSWORD | Contraseña de RabbitMQ |

Los secretos deben generarse de manera segura y no deben incluirse en el repositorio.

## Despliegue con Docker

Desde Linux o WSL, con Docker y Docker Compose instalados:

```bash
cp .env.example .env
```

Configurar los secretos y seleccionar el backend correspondiente antes de iniciar los servicios.

```bash
bash deploy/gen_selfsigned.sh
docker compose up -d --build
docker compose ps
```

Servicios disponibles:

| Servicio | Dirección |
|---|---|
| Swagger | https://localhost/docs |
| Health check | https://localhost/health |
| Dashboard | http://localhost:8501 |

FastAPI y RabbitMQ no publican sus puertos internos directamente.

## Despliegue en AWS

El despliegue fue realizado utilizando AWS Academy Learner Lab.

El script `deploy/ec2_user_data.sh` prepara la instancia EC2 mediante la instalación de Docker y Docker Compose.

Para repositorios privados, el proyecto puede transferirse mediante SCP, evitando almacenar credenciales de GitHub en la instancia.

Consultar la documentación de despliegue en:

- [Guía de despliegue AWS](docs/GUIA_DESPLIEGUE_AWS.md)

### Acceso remoto al dashboard

```bash
ssh -i RUTA_LLAVE.pem -L 8501:127.0.0.1:8501 -N ec2-user@IP_EC2
```

Abrir `http://localhost:8501` mientras el túnel esté activo. No publicar el puerto 8501 ni las credenciales.

### CI/CD implementado

- `ci.yml`: lint, pytest, análisis de seguridad y construcción de imagen.
- `cd.yml`: se ejecuta tras CI exitoso por push a `main` del mismo repositorio, en el entorno `production`, mediante runner autohospedado en EC2.
- Valida `.env`, certificados y Docker Compose, reconstruye servicios y ejecuta `deploy/smoke_test.py` con reintentos.
- Verificación del 08/12/2026: CI 2 min 22 s, CD 1 min 37 s, cuatro comprobaciones de humo aprobadas (salud, 401 sin token, emisión de token y predicción).
- El modelo SageMaker se despliega por separado mediante scripts de `deploy/`. No hay rollback automático. El runner comparte EC2 y tiene acceso a Docker.
- Con el laboratorio detenido, el CD puede quedar esperando al runner. No se requiere reactivar AWS para editar documentación.

## Endpoints de la API

| Método | Ruta | Autenticación | Descripción |
|---|---|---|---|
| GET | /health | No | Estado del sistema |
| POST | /auth/token | Credenciales | Generación de JWT |
| POST | /v1/intents/predict | Bearer | Clasificación individual |
| POST | /v1/intents/batch | Bearer | Clasificación de hasta 50 textos |
| GET | /v1/model/metrics | Bearer | Métricas del modelo |
| GET | /v1/stats | Bearer | Estadísticas del sistema |

## Seguridad

- Autenticación JWT mediante HS256.
- Expiración de tokens de 900 segundos.
- Cifrado HTTPS mediante Nginx.
- Rate limiting de 120 solicitudes por minuto.
- Credenciales administradas mediante variables de entorno.
- Ejecución de la aplicación en contenedores sin privilegios root.
- RabbitMQ sin exposición pública.
- FastAPI accesible externamente mediante el proxy inverso.
- Restricción de acceso mediante Security Groups.
- Acceso a AWS mediante roles IAM.
- Exclusión de secretos mediante .gitignore y .dockerignore.

Durante las pruebas de carga se aumentó temporalmente el límite de solicitudes. Una vez finalizadas, se restauró la configuración original.

## Pruebas automatizadas

```bash
python -m pytest tests -q
```

Resultados obtenidos:

| Indicador | Resultado |
|---|---:|
| Pruebas aprobadas | 39 |
| Pruebas fallidas | 0 |
| Duración local registrada | 1,5 segundos |

Incluye pruebas unitarias, de integración, seguridad, resiliencia y siete pruebas funcionales. El CI también ejecuta ruff, bandit y pip-audit.

## Pruebas de rendimiento

Las pruebas fueron ejecutadas mediante Locust contra la infraestructura desplegada en AWS, utilizando HTTPS y autenticación JWT.

| Usuarios | Duración | Solicitudes | Errores | RPS | Latencia media | P95 |
|---:|---:|---:|---:|---:|---:|---:|
| 5 | 30 s | 131 | 0 | 4,41 | 150 ms | 200 ms |
| 50 | 120 s | 5.213 | 0 | 43,54 | 142,86 ms | 160 ms |
| 100 | 180 s | 14.732 | 0 | 81,97 | 196,33 ms | 370 ms |

Resultados acumulados:

- 20.076 solicitudes HTTP.
- 18.066 solicitudes de predicción.
- 0 fallos registrados por Locust.
- Hasta 100 usuarios concurrentes.
- Rendimiento promedio máximo de 81,97 solicitudes por segundo.

La ausencia de errores HTTP no implica que todas las predicciones hayan sido verificadas semánticamente.

## Escalamiento automático

Durante la prueba de 100 usuarios concurrentes, AWS Application Auto Scaling detectó el aumento de demanda y solicitó incrementar la capacidad del endpoint.

| Indicador | Resultado |
|---|---|
| Capacidad inicial | 1 instancia |
| Capacidad alcanzada | 3 instancias |
| Estado de la actividad | Successful |
| Tiempo de aprovisionamiento | 3 minutos y 14 segundos |

El escalamiento automático fue validado mediante AWS CLI y Amazon CloudWatch.

El aprovisionamiento de las tres instancias finalizó después de la prueba de carga, por lo que no se atribuye el rendimiento medido a una infraestructura de tres instancias completamente operativa.

Posteriormente, la capacidad fue reducida manualmente a una instancia para disminuir el consumo de créditos del laboratorio.

## Monitorización con CloudWatch

Las métricas fueron obtenidas directamente desde AWS:

```bash
python deploy/fetch_cloudwatch_metrics.py --hours 1
```

| Indicador | Resultado |
|---|---:|
| Máximo de invocaciones por minuto | 4.608 |
| Latencia media del modelo por minuto | 4,105–5,704 ms |
| Overhead medio por minuto | 3,132–43,562 ms |
| Errores de invocación 4XX | 0 |
| Errores de invocación 5XX | 0 |
| Errores del modelo | 0 |

Los errores corresponden a los períodos con datos disponibles.

La latencia interna del modelo no equivale a la latencia total percibida por el cliente.

### Alarmas y verificación final (08/12/2026)

| Alarma | Condición | Estado observado |
|---|---|---|
| chatbot-5xx | 5 errores 5XX o más en 1 minuto | OK |
| chatbot-latencia-p95 | p95 de ModelLatency ≥ 800 ms durante 3 periodos de 60 s | OK |

Suscripción SNS por correo confirmada; no se probó el envío ante una alarma real. Se registró un datapoint p95 de 5.183 microsegundos (5,183 ms) para `AllTraffic`. No equivale al p95 HTTP de 370 ms medido con 100 usuarios.

El dashboard registró 16.478 predicciones y 1.294 escalamientos. La diferencia respecto de las 18.066 predicciones de Locust no fue investigada; no se usa el dashboard como conteo oficial de carga.

El escalado 1–3 se verificó el 28/11; no se comprobó nuevamente la política tras recrear el endpoint el 08/12. Costo base estimado: US$119,18/mes, no consumo real del laboratorio.

## Limitaciones

- El conjunto de datos utilizado es sintético.
- WhatsApp y Siebel son integraciones propuestas, no conectadas a sistemas reales.
- No se midió el impacto empresarial en producción.
- El certificado HTTPS es autofirmado y está destinado a un entorno académico.
- El dashboard utiliza HTTP ligado a 127.0.0.1:8501; el acceso remoto requiere un túnel SSH.
- SQLite puede presentar limitaciones ante mayores niveles de concurrencia.
- RabbitMQ, FastAPI y el dashboard se ejecutan en una única instancia EC2.
- El worker no dispone de un healthcheck HTTP propio.
- La infraestructura depende de los permisos y créditos de AWS Academy.
- El script de inicialización actualizado requiere validación en una instancia nueva.

## Mejoras futuras

- Entrenamiento con conversaciones reales anonimizadas.
- Implementación de certificados TLS de confianza.
- Gestión de secretos mediante AWS Secrets Manager.
- Migración de SQLite a una base de datos administrada.
- Despliegue distribuido de los componentes de aplicación.
- Monitorización avanzada y trazabilidad distribuida.
- Rollback automático, aprobación manual y aislamiento del runner de CD.

## Documentación EFT

- [Arquitectura arc42](docs/arc42/ARC42.md)
- [Diagramas C4](docs/c4/)
- [Guía AWS](docs/GUIA_DESPLIEGUE_AWS.md)
- Informe técnico y presentación: entregables académicos con evidencias de las pruebas.

No se recibió retroalimentación formal de la EP3; las mejoras se basaron en la autoevaluación del equipo y la pauta EFT.

## Declaración de uso de inteligencia artificial

El proyecto fue desarrollado con apoyo de herramientas de inteligencia artificial

Los componentes fueron revisados, configurados, ejecutados y validados mediante pruebas locales y un despliegue real en AWS Academy.
