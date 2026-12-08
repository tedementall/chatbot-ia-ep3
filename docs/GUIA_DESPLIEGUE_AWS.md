
# Guía de despliegue en AWS Academy

## 1. Preparación del entorno

- Iniciar AWS Academy Learner Lab.
- Seleccionar la región us-east-1.
- Configurar las credenciales temporales de AWS CLI.
- Verificar la identidad mediante AWS STS.
- Crear un bucket S3 con un nombre único.

```bash
aws sts get-caller-identity
aws s3 mb s3://chatbot-ia-TUAPELLIDO-2026 --region us-east-1
```

Instalar las dependencias del proyecto y utilizar SageMaker SDK 2.x.

## 2. Entrenamiento y despliegue del modelo

```bash
python ml/generate_dataset.py --out data/intents.csv
python deploy/deploy_sagemaker.py --bucket chatbot-ia-TUAPELLIDO-2026 --instance ml.m5.large
```

Verificar que el entrenamiento finalice correctamente y que el endpoint chatbot-intent-endpoint alcance el estado InService.

## 3. Configuración del escalamiento automático

```bash
python deploy/configure_autoscaling.py --min 1 --max 3 --target 100
```

Configuración utilizada:

- Capacidad mínima: 1 instancia.
- Capacidad máxima: 3 instancias.
- Objetivo: 100 invocaciones por instancia por minuto.
- Scale-out cooldown: 60 segundos.
- Scale-in cooldown: 300 segundos.

## 4. Creación de la instancia EC2

Configuración utilizada:

- Amazon Linux 2023 x86_64.
- Tipo de instancia: t3.medium.
- Almacenamiento: 20 GiB gp3.
- IAM Instance Profile: LabInstanceProfile.
- IMDSv2 obligatorio.
- Metadata response hop limit: 2.

Configurar el Security Group:

| Puerto | Servicio | Origen |
|---|---|---|
| 22 | SSH | IP autorizada |
| 443 | HTTPS | IP autorizada |
| 8501 | Streamlit | IP autorizada |

No publicar los puertos 8000, 5672 ni 15672.

Utilizar deploy/ec2_user_data.sh como User Data para preparar Docker y Docker Compose.

Si la inicialización automática falla, ejecutar la preparación manualmente con privilegios administrativos.

## 5. Transferencia del proyecto

Debido a que el repositorio es privado, se utiliza SCP para transferir los archivos sin almacenar credenciales de GitHub en EC2.

Desde PowerShell:

```powershell
git archive --format=tar.gz -o chatbot-deploy.tar.gz HEAD
scp -i "$HOME\Downloads\chatbot-key.pem" chatbot-deploy.tar.gz ec2-user@IP_PUBLICA:/home/ec2-user/
```

Desde EC2:

```bash
mkdir -p ~/chatbot-ia-ep3
tar -xzf ~/chatbot-deploy.tar.gz -C ~/chatbot-ia-ep3
cd ~/chatbot-ia-ep3
cp .env.example .env
sed -i 's/\r$//' .env
chmod 600 .env
```

Configurar PREDICTOR_BACKEND=sagemaker y generar secretos seguros mediante openssl rand -hex 32.

Configurar JWT_SECRET, API_CLIENT_SECRET y RABBITMQ_PASSWORD antes de iniciar los servicios.

No utilizar las contraseñas de ejemplo.

## 6. Despliegue de los contenedores

```bash
bash deploy/gen_selfsigned.sh
docker compose up -d --build
docker compose ps
```

Esperar a que la API termine de inicializarse.

```bash
curl -k https://localhost/health
```

Respuesta esperada:

```json
{
  "status": "ok",
  "backend": "sagemaker",
  "event_bus": "rabbitmq",
  "model_loaded": true
}
```

Servicios disponibles:

- Swagger: https://IP_PUBLICA/docs
- Dashboard: http://IP_PUBLICA:8501
- Health check: https://IP_PUBLICA/health

El certificado autofirmado es exclusivo del entorno académico.

Verificar RabbitMQ:

```bash
docker compose exec rabbitmq rabbitmqctl list_queues name messages consumers
```

## 7. Pruebas de carga

Configurar API_CLIENT_ID y API_CLIENT_SECRET mediante variables de entorno.

Para el certificado autofirmado del laboratorio, configurar temporalmente LOCUST_VERIFY_TLS=false.

Aumentar temporalmente RATE_LIMIT a 30000/minute en EC2 y recrear la API antes de las pruebas.

```bash
docker compose up -d --no-build --force-recreate api
docker compose restart nginx
```

Esperar a que el health check responda correctamente.

Ejecutar desde el equipo local:

```bash
locust -f loadtest/locustfile.py --host https://IP_PUBLICA --headless -u 5 -r 1 -t 30s --csv results/aws_smoke --html results/aws_smoke.html

locust -f loadtest/locustfile.py --host https://IP_PUBLICA --headless -u 50 -r 10 -t 120s --csv results/aws_moderate --html results/aws_moderate.html

locust -f loadtest/locustfile.py --host https://IP_PUBLICA --headless -u 100 -r 10 -t 180s --csv results/aws_high --html results/aws_high.html
```

Crear previamente el directorio results.

Restaurar RATE_LIMIT a 120/minute después de las pruebas y recrear la API.

## 8. Monitorización

```bash
python deploy/fetch_cloudwatch_metrics.py --hours 1
```

Consultar las métricas:

- Invocations.
- InvocationsPerInstance.
- ModelLatency.
- OverheadLatency.
- Invocation4XXErrors.
- Invocation5XXErrors.
- InvocationModelErrors.
- CPUUtilization.
- MemoryUtilization.

Verificar las actividades de escalamiento:

```bash
aws application-autoscaling describe-scaling-activities --service-namespace sagemaker --resource-id endpoint/chatbot-intent-endpoint/variant/AllTraffic --region us-east-1
```

Durante la evaluación se alcanzaron tres instancias mediante escalamiento automático.

El aprovisionamiento finalizó después de la prueba de carga.

## 9. Control de costos

Consultar periódicamente los créditos disponibles en AWS Academy.

Una vez finalizadas las pruebas, se puede limitar temporalmente la capacidad a una instancia:

```bash
aws application-autoscaling register-scalable-target --service-namespace sagemaker --resource-id endpoint/chatbot-intent-endpoint/variant/AllTraffic --scalable-dimension sagemaker:variant:DesiredInstanceCount --min-capacity 1 --max-capacity 1 --region us-east-1
```

Esta reducción es manual y no constituye una validación de scale-in automático.

Para restaurar la capacidad de escalamiento:

```bash
python deploy/configure_autoscaling.py --min 1 --max 3 --target 100
```

## 10. Limpieza de recursos

Una vez finalizada la evaluación y respaldadas las evidencias:

- Eliminar las políticas de escalamiento y desregistrar el objetivo escalable.
- Eliminar el endpoint de SageMaker.
- Eliminar la configuración del endpoint y el modelo asociado.
- Terminar la instancia EC2.
- Eliminar los volúmenes que no sean necesarios.
- Vaciar y eliminar el bucket S3 si ya no se requiere.
- Revisar los recursos restantes y finalizar el laboratorio.

No eliminar recursos necesarios para una demostración pendiente sin preparar previamente un plan de recuperación.
