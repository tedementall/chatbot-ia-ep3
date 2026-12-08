"""Alarmas de CloudWatch para el endpoint de SageMaker (latencia, errores 5XX) y notificación por SNS.
Uso: python deploy/create_alarms.py --email correo@dominio.cl   (requiere permisos CloudWatch/SNS; en Learner Lab puede estar limitado)."""
import argparse

import boto3

ap = argparse.ArgumentParser()
ap.add_argument("--endpoint", default="chatbot-intent-endpoint")
ap.add_argument("--variant", default="AllTraffic")
ap.add_argument("--email", required=True)
ap.add_argument("--region", default="us-east-1")
a = ap.parse_args()
sns = boto3.client("sns", region_name=a.region)
cw = boto3.client("cloudwatch", region_name=a.region)
topic = sns.create_topic(Name="chatbot-alertas")["TopicArn"]
sns.subscribe(TopicArn=topic, Protocol="email", Endpoint=a.email)
dims = [{"Name": "EndpointName", "Value": a.endpoint}, {"Name": "VariantName", "Value": a.variant}]
specs = [
    ("chatbot-5xx", "Invocation5XXErrors", "Sum", 60, 1, 5, "Errores 5XX >= 5 en 1 min"),
    ("chatbot-latencia-p95", "ModelLatency", "p95", 60, 3, 800000, "ModelLatency p95 > 800 ms (microsegundos)"),
]
for name, metric, stat, period, evals, thr, desc in specs:
    kw = {"ExtendedStatistic": stat} if stat.startswith("p") else {"Statistic": stat}
    cw.put_metric_alarm(AlarmName=name, Namespace="AWS/SageMaker", MetricName=metric, Dimensions=dims, Period=period,
                        EvaluationPeriods=evals, Threshold=thr, ComparisonOperator="GreaterThanOrEqualToThreshold",
                        AlarmActions=[topic], TreatMissingData="notBreaching", AlarmDescription=desc, **kw)
    print("Alarma creada:", name)
