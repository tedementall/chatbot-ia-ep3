"""Entrena en SageMaker y despliega el endpoint en tiempo real. Pensado para AWS Academy Learner Lab.

  python deploy/deploy_sagemaker.py --bucket <bucket-s3> [--instance ml.m5.large] [--skip-train]

Requisitos: credenciales del Learner Lab en ~/.aws/credentials (con session token) y rol LabRole.
"""
import argparse
import os
import tarfile
import tempfile

import boto3
import sagemaker
from sagemaker.sklearn.estimator import SKLearn
from sagemaker.sklearn.model import SKLearnModel

FRAMEWORK = "1.2-1"  # verificar con sagemaker.image_uris.retrieve("sklearn", region, version=FRAMEWORK)
ENDPOINT = "chatbot-intent-endpoint"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bucket", required=True)
    ap.add_argument("--instance", default="ml.m5.large")
    ap.add_argument("--endpoint", default=ENDPOINT)
    ap.add_argument("--skip-train", action="store_true", help="empaqueta artifacts/ locales sin lanzar un training job")
    args = ap.parse_args()

    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    region = boto3.Session().region_name or "us-east-1"
    sess = sagemaker.Session(boto_session=boto3.Session(region_name=region))
    role = boto3.client("iam").get_role(RoleName="LabRole")["Role"]["Arn"]

    if args.skip_train:
        tgz = os.path.join(tempfile.mkdtemp(), "model.tar.gz")
        with tarfile.open(tgz, "w:gz") as t:
            for f in ("model.joblib", "metrics.json"):
                t.add(os.path.join(root, "artifacts", f), arcname=f)
        model_data = sess.upload_data(tgz, bucket=args.bucket, key_prefix="chatbot-intent/model")
    else:
        train_uri = sess.upload_data(os.path.join(root, "data", "intents.csv"), bucket=args.bucket, key_prefix="chatbot-intent/data")
        est = SKLearn(entry_point="train.py", source_dir=os.path.join(root, "ml"), role=role,
                      instance_type="ml.m5.large", instance_count=1, framework_version=FRAMEWORK,
                      py_version="py3", sagemaker_session=sess, hyperparameters={"seed": 42})
        est.fit({"train": train_uri})
        model_data = est.model_data

    model = SKLearnModel(model_data=model_data, role=role, entry_point="inference.py",
                         source_dir=os.path.join(root, "ml"), framework_version=FRAMEWORK, py_version="py3",
                         sagemaker_session=sess)
    model.deploy(initial_instance_count=1, instance_type=args.instance, endpoint_name=args.endpoint)
    print("Endpoint listo:", args.endpoint)


if __name__ == "__main__":
    main()
