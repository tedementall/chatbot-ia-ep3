"""Entrenamiento del clasificador de intenciones. Compatible con SageMaker (script mode) y con ejecucion local.

Local:
    python ml/train.py --data data/intents.csv --model-dir artifacts

SageMaker (lo invoca deploy/deploy_sagemaker.py): lee el canal `train` desde SM_CHANNEL_TRAIN y escribe el
modelo en SM_MODEL_DIR. Los hiperparametros llegan como argumentos de linea de comandos.
"""
import argparse
import glob
import json
import os
import sys
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             precision_recall_fscore_support)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from intent_model import DEFAULT_THRESHOLD, METRICS_FILE, MODEL_FILE  # noqa: E402


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default=os.environ.get("SM_CHANNEL_TRAIN", "data"))
    parser.add_argument("--model-dir", dest="model_dir", default=os.environ.get("SM_MODEL_DIR", "artifacts"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--test-size", dest="test_size", type=float, default=0.2)
    parser.add_argument("--cv-folds", dest="cv_folds", type=int, default=5)
    parser.add_argument("--analyzer", default="word", choices=["word", "char_wb"])
    return parser.parse_args()


def find_csv(path):
    if os.path.isfile(path):
        return path
    files = sorted(glob.glob(os.path.join(path, "*.csv")))
    if not files:
        raise FileNotFoundError("No se encontro ningun CSV en %s" % path)
    return files[0]


def coverage_curve(y_true, probs, classes):
    """Cobertura y exactitud al exigir una confianza minima (base para elegir el umbral de escalamiento)."""
    best = probs.argmax(axis=1)
    conf = probs.max(axis=1)
    pred = np.array(classes)[best]
    rows = []
    for t in [0.3, 0.4, 0.5, 0.55, 0.6, 0.7, 0.8, 0.9]:
        mask = conf >= t
        covered = float(mask.mean())
        acc = float((pred[mask] == np.array(y_true)[mask]).mean()) if mask.any() else 0.0
        rows.append({"threshold": t, "coverage": round(covered, 4), "accuracy_on_covered": round(acc, 4)})
    return rows


def main():
    args = parse_args()
    started = time.time()
    df = pd.read_csv(find_csv(args.data)).dropna()
    print("Muestras: %d | Clases: %d" % (len(df), df["intent"].nunique()))

    x_train, x_test, y_train, y_test = train_test_split(
        df["text"].tolist(), df["intent"].tolist(), test_size=args.test_size,
        random_state=args.seed, stratify=df["intent"].tolist())

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(sublinear_tf=True, strip_accents="unicode", lowercase=True, analyzer=args.analyzer)),
        ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=args.seed)),
    ])
    ngrams = [(1, 1), (1, 2)] if args.analyzer == "word" else [(2, 4), (3, 5)]
    grid = {"tfidf__ngram_range": ngrams, "tfidf__min_df": [1, 2], "clf__C": [1, 5, 10, 20]}
    search = GridSearchCV(pipeline, grid, scoring="f1_macro", n_jobs=-1,
                          cv=StratifiedKFold(args.cv_folds, shuffle=True, random_state=args.seed))
    search.fit(x_train, y_train)
    model = search.best_estimator_
    print("Mejores hiperparametros:", search.best_params_)
    print("F1 macro (validacion cruzada %d-fold): %.4f" % (args.cv_folds, search.best_score_))

    probs = model.predict_proba(x_test)
    classes = list(model.classes_)
    y_pred = np.array(classes)[probs.argmax(axis=1)]
    prec, rec, f1, _ = precision_recall_fscore_support(y_test, y_pred, average="macro", zero_division=0)
    acc = accuracy_score(y_test, y_pred)
    print(classification_report(y_test, y_pred, digits=4, zero_division=0))

    report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)
    metrics = {
        "model": "TF-IDF + LogisticRegression",
        "analyzer": args.analyzer,
        "classes": classes,
        "n_samples": int(len(df)),
        "n_train": int(len(x_train)),
        "n_test": int(len(x_test)),
        "best_params": {k: (list(v) if isinstance(v, tuple) else v) for k, v in search.best_params_.items()},
        "cv_f1_macro": round(float(search.best_score_), 4),
        "test": {
            "accuracy": round(float(acc), 4),
            "precision_macro": round(float(prec), 4),
            "recall_macro": round(float(rec), 4),
            "f1_macro": round(float(f1), 4),
        },
        "per_class": {c: {k: round(float(report[c][k]), 4) for k in ("precision", "recall", "f1-score")} |
                      {"support": int(report[c]["support"])} for c in classes},
        "confusion_matrix": confusion_matrix(y_test, y_pred, labels=classes).tolist(),
        "coverage_curve": coverage_curve(y_test, probs, classes),
        "escalation_threshold": DEFAULT_THRESHOLD,
        "train_seconds": round(time.time() - started, 2),
    }
    os.makedirs(args.model_dir, exist_ok=True)
    joblib.dump(model, os.path.join(args.model_dir, MODEL_FILE))
    with open(os.path.join(args.model_dir, METRICS_FILE), "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, ensure_ascii=False, indent=2)
    print("METRICAS_TEST " + json.dumps(metrics["test"]))
    print("Modelo guardado en %s" % args.model_dir)


if __name__ == "__main__":
    main()
