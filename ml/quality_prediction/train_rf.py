#!/usr/bin/env python3
from __future__ import annotations

import csv
import json

import joblib
import numpy as np
from PIL import Image
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.preprocessing import StandardScaler

from ml.image_classification.infer import visual_features
from ml.paths import MANIFESTS, ONION_IMAGES, REPORTS, TRAINED_MODELS, ROOT

FEATURE_ORDER = ["mean_r", "mean_g", "mean_b", "std_r", "std_g", "std_b", "redness", "brightness"]


def load_split_features(split: str, max_per_class: int = 400):
    rows = list(csv.DictReader((MANIFESTS / "image_splits.csv").open(encoding="utf-8")))
    rows = [r for r in rows if r["split"] == split and r.get("health") in {"healthy", "unhealthy"}]
    counts: dict[str, int] = {}
    X, y = [], []
    for row in rows:
        key = row["health"]
        counts[key] = counts.get(key, 0)
        if counts[key] >= max_per_class:
            continue
        path = ONION_IMAGES / row["relative_path"]
        with Image.open(path) as img:
            feats = visual_features(img)
        X.append([feats[k] for k in FEATURE_ORDER])
        y.append(1 if row["health"] == "unhealthy" else 0)
        counts[key] += 1
    return np.array(X, dtype=np.float32), np.array(y), counts


def main():
    X_train, y_train, train_counts = load_split_features("train")
    X_test, y_test, test_counts = load_split_features("test", max_per_class=200)
    scaler = StandardScaler()
    Xtr = scaler.fit_transform(X_train)
    Xte = scaler.transform(X_test)
    clf = RandomForestClassifier(
        n_estimators=250,
        max_depth=12,
        min_samples_leaf=3,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(Xtr, y_train)
    pred = clf.predict(Xte)
    report = classification_report(y_test, pred, target_names=["healthy", "unhealthy"], output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, pred, labels=[0, 1]).tolist()
    importance = dict(zip(FEATURE_ORDER, clf.feature_importances_.tolist()))
    bundle = {"model": clf, "scaler": scaler, "feature_order": FEATURE_ORDER}
    out = TRAINED_MODELS / "quality_risk_rf.joblib"
    joblib.dump(bundle, out)
    metrics = {
        "model": "RandomForestClassifier",
        "status": "trained",
        "features": FEATURE_ORDER,
        "train_counts": train_counts,
        "test_counts": test_counts,
        "classification_report": report,
        "confusion_matrix": cm,
        "feature_importance": importance,
        "checkpoint": str(out.relative_to(ROOT)),
        "notes": [
            "Labels are folder-derived healthy vs unhealthy.",
            "Features are colour/brightness statistics computed from the image pixels.",
            "This is a visual quality-risk model, not a storage-condition model.",
        ],
    }
    (REPORTS / "quality_rf_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("RF f1", report["macro avg"]["f1-score"])


if __name__ == "__main__":
    main()
