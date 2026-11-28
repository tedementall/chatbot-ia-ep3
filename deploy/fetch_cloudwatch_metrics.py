"""Descarga metricas de CloudWatch del endpoint (ultima hora) para el informe: Invocations, ModelLatency, errores."""
import argparse
import datetime as dt

import boto3

ap = argparse.ArgumentParser()
ap.add_argument("--endpoint", default="chatbot-intent-endpoint")
ap.add_argument("--hours", type=int, default=1)
a = ap.parse_args()
cw = boto3.client("cloudwatch", region_name="us-east-1")
end = dt.datetime.utcnow(); start = end - dt.timedelta(hours=a.hours)
dims = [{"Name": "EndpointName", "Value": a.endpoint}, {"Name": "VariantName", "Value": "AllTraffic"}]
for metric, stat in [("Invocations", "Sum"), ("ModelLatency", "Average"), ("OverheadLatency", "Average"),
                     ("Invocation4XXErrors", "Sum"), ("Invocation5XXErrors", "Sum")]:
    r = cw.get_metric_statistics(Namespace="AWS/SageMaker", MetricName=metric, Dimensions=dims,
                                 StartTime=start, EndTime=end, Period=60, Statistics=[stat])
    pts = sorted(r["Datapoints"], key=lambda d: d["Timestamp"])
    print("%-22s %s" % (metric, [round(p[stat], 1) for p in pts][-12:]))
print("Nota: ModelLatency/OverheadLatency estan en microsegundos.")
