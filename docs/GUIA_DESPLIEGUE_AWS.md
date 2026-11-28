# Guía paso a paso: despliegue en AWS Academy (Learner Lab)

Tiempo estimado: 60-90 min. **Importante:** el Learner Lab se apaga solo (sesión ~4 h) y los endpoints/EC2 siguen costando
crédito. Al terminar, ejecuta el paso 9 (limpieza). Cada paso indica qué **captura de pantalla** guardar (📸) para el informe.

## 0. Preparación
1. Inicia el Learner Lab (Start Lab) y espera el círculo verde. Región: **us-east-1**.
2. Click en *AWS Details* -> *AWS CLI: Show* y copia las credenciales a `~/.aws/credentials` (incluye `aws_session_token`).
3. En tu PC: `pip install sagemaker boto3`. Verifica: `aws sts get-caller-identity`.
4. Crea un bucket S3 (nombre único): `aws s3 mb s3://chatbot-ia-TUAPELLIDO-2026`.

## 1. Entrenar y desplegar el modelo en SageMaker
```bash
python ml/generate_dataset.py --out data/intents.csv
python deploy/deploy_sagemaker.py --bucket chatbot-ia-TUAPELLIDO-2026 --instance ml.m5.large
```
- Si el Lab bloquea training jobs o la instancia: usa `--skip-train` (empaqueta el modelo ya entrenado) o `--instance ml.t2.medium`.
- Si falla la versión del framework: `python -c "import sagemaker;print(sagemaker.image_uris.retrieve('sklearn','us-east-1',version='1.2-1',instance_type='ml.m5.large'))"` y ajusta `FRAMEWORK`.
- 📸 Consola SageMaker -> Endpoints (estado *InService*), y Training jobs si lo usaste.

Prueba directa: `aws sagemaker-runtime invoke-endpoint --endpoint-name chatbot-intent-endpoint --content-type application/json --body '{"text":"no tengo internet"}' --cli-binary-format raw-in-base64-out out.json && cat out.json`

## 2. Auto scaling
```bash
python deploy/configure_autoscaling.py --min 1 --max 3 --target 100
```
Si el Lab no permite Application Auto Scaling, documenta el error con captura y explica la política igualmente (declarar como limitación).
📸 Endpoint -> pestaña *Endpoint runtime settings* con la política.

## 3. Lanzar EC2 para API + RabbitMQ + dashboard
1. EC2 -> Launch instance: Amazon Linux 2023, **t3.small** (o t3.medium), par de claves, *IAM instance profile* = **LabInstanceProfile**.
2. Security group: 22 (tu IP), 443, 8501 (tu IP), 8000 opcional. **No abras 5672/15672 al mundo.**
3. En *Advanced -> User data* pega `deploy/ec2_user_data.sh` (cambia la URL de tu repo GitHub).
4. Espera ~5 min. En la instancia: `cd app && nano .env` -> `PREDICTOR_BACKEND=sagemaker`, secretos nuevos; luego `docker compose up -d`.
📸 Instancia *running*, security group.

## 4. Verificar
- `https://IP-PUBLICA/docs` (acepta el certificado autofirmado) -> Swagger. 📸
- `curl -k` con el flujo de token (ver README). 📸
- `http://IP-PUBLICA:8501` dashboard con datos. 📸
- RabbitMQ: `ssh` + `docker compose exec rabbitmq rabbitmqctl list_queues` (colas `analytics_q`, `escalation_q`). 📸

## 5. Prueba de carga contra AWS
Desde tu PC (o una segunda EC2): `locust -f loadtest/locustfile.py --host https://IP --headless -u 50 -r 10 -t 120s --csv results/aws`
y `python loadtest/analyze_locust.py results/aws`. Para certificado autofirmado exporta `REQUESTS_CA_BUNDLE=deploy/certs/server.crt` o prueba por el puerto 8000.
Para ver el **auto scaling**, sube a 200 usuarios varios minutos y observa *DesiredInstanceCount*. 📸 resultados Locust.

## 6. CloudWatch
`python deploy/fetch_cloudwatch_metrics.py --hours 1` y capturas de CloudWatch -> Metrics -> AWS/SageMaker (Invocations, ModelLatency).
Crea una alarma sobre `ModelLatency` o `Invocation5XXErrors`. 📸

## 7. Costos
Calcula con el AWS Pricing Calculator: ml.m5.large (aprox. USD 0,115/h según tarifa pública derivada; verifica), EC2 t3.small, S3. Anota horas de uso reales
(Billing/Learner Lab *AWS Details* muestra el crédito gastado). 📸

## 8. Completar el informe
Reemplaza los recuadros amarillos **[COMPLETAR AWS]** del informe con tus capturas y mediciones reales (latencias AWS, instancias alcanzadas, costo).

## 9. Limpieza (obligatorio)
```bash
aws sagemaker delete-endpoint --endpoint-name chatbot-intent-endpoint
aws sagemaker delete-endpoint-config --endpoint-config-name chatbot-intent-endpoint
# EC2: Terminate instance. S3: vaciar y borrar bucket.
```
