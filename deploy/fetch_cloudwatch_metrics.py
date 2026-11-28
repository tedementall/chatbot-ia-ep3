import argparse
import datetime as dt

import boto3

ap = argparse.ArgumentParser()
ap.add_argument("--endpoint", default="chatbot-intent-endpoint")
ap.add_argument("--hours", type=int, default=1)
ap.add_argument("--region", default="us-east-1")
a = ap.parse_args()

cw = boto3.client("cloudwatch", region_name=a.region)

end = dt.datetime.now(dt.timezone.utc)
start = end - dt.timedelta(hours=a.hours)

dims = [
    {"Name": "EndpointName", "Value": a.endpoint},
    {"Name": "VariantName", "Value": "AllTraffic"}
]

metrics = [
    ("Invocations", "Sum"),
    ("InvocationsPerInstance", "Sum"),
    ("ModelLatency", "Average"),
    ("OverheadLatency", "Average"),
    ("Invocation4XXErrors", "Sum"),
    ("Invocation5XXErrors", "Sum"),
    ("InvocationModelErrors", "Sum")
]

print(f"Endpoint: {a.endpoint}")
print(f"Region: {a.region}")
print(f"Periodo UTC: {start.isoformat()} - {end.isoformat()}")

for metric, stat in metrics:
    response = cw.get_metric_statistics(
        Namespace="AWS/SageMaker",
        MetricName=metric,
        Dimensions=dims,
        StartTime=start,
        EndTime=end,
        Period=60,
        Statistics=[stat]
    )

    points = sorted(
        response["Datapoints"],
        key=lambda point: point["Timestamp"]
    )

    print(f"\n{metric}")

    if not points:
        print("Sin datos disponibles")
        continue

    for point in points:
        value = point[stat]
        unit = point.get("Unit", "")

        if metric in ("ModelLatency", "OverheadLatency"):
            value /= 1000
            unit = "ms"

        print(
            f"{point['Timestamp'].astimezone(dt.timezone.utc).isoformat()} | "
            f"{value:.3f} {unit}"
        )
