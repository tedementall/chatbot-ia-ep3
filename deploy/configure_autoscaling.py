"""Auto scaling (target tracking) para la variante del endpoint: 1-3 instancias, objetivo de invocaciones/instancia."""
import argparse

import boto3

ap = argparse.ArgumentParser()
ap.add_argument("--endpoint", default="chatbot-intent-endpoint")
ap.add_argument("--variant", default="AllTraffic")
ap.add_argument("--min", type=int, default=1)
ap.add_argument("--max", type=int, default=3)
ap.add_argument("--target", type=float, default=100.0, help="invocaciones por instancia por minuto")
a = ap.parse_args()

client = boto3.client("application-autoscaling", region_name="us-east-1")
resource = "endpoint/%s/variant/%s" % (a.endpoint, a.variant)
client.register_scalable_target(ServiceNamespace="sagemaker", ResourceId=resource,
                                ScalableDimension="sagemaker:variant:DesiredInstanceCount",
                                MinCapacity=a.min, MaxCapacity=a.max)
client.put_scaling_policy(
    PolicyName="chatbot-invocations-target", ServiceNamespace="sagemaker", ResourceId=resource,
    ScalableDimension="sagemaker:variant:DesiredInstanceCount", PolicyType="TargetTrackingScaling",
    TargetTrackingScalingPolicyConfiguration={
        "TargetValue": a.target,
        "PredefinedMetricSpecification": {"PredefinedMetricType": "SageMakerVariantInvocationsPerInstance"},
        "ScaleInCooldown": 300, "ScaleOutCooldown": 60})
print("Auto scaling configurado:", resource, "min", a.min, "max", a.max, "target", a.target)
