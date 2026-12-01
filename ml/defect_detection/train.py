#!/usr/bin/env python3
"""Binary visible-defect classifier on onion bulbs using folder labels."""

from __future__ import annotations

import csv
import json

import joblib
import numpy as np
from PIL import Image
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix, precision_recall_fscore_support
from sklearn.preprocessing import StandardScaler

from ml.image_classification.infer import visual_features
from ml.paths import MANIFESTS, ONION_IMAGES, REPORTS, ROOT, TRAINED_MODELS

FEATURE_ORDER = ["mean_r", "mean_g", "mean_b", "std_r", "std_g", "std_b", "redness", "brightness"]


def _load(split: str, max_per_class: int = 500):
    rows = list(csv.DictReader((MANIFESTS / "image_splits.csv").open(encoding="utf-8")))
    rows = [
        r
        for r in rows
        if r["split"] == split and r.get("part") == "bulb" and r.get("health") in {"healthy", "unhealthy"}
    ]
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


def main() -> None:
    X_train, y_train, train_counts = _load("train")
    X_test, y_test, test_counts = _load("test", max_per_class=250)
    scaler = StandardScaler()
    clf = RandomForestClassifier(
        n_estimators=300,
        max_depth=14,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(scaler.fit_transform(X_train), y_train)
    pred = clf.predict(scaler.transform(X_test))
    precision, recall, f1, _ = precision_recall_fscore_support(y_test, pred, average="binary", zero_division=0)
    report = classification_report(y_test, pred, target_names=["healthy_bulb", "unhealthy_bulb"], output_dict=True, zero_division=0)
    cm = confusion_matrix(y_test, pred, labels=[0, 1]).tolist()
    out = TRAINED_MODELS / "defect_rf_bulbs.joblib"
    joblib.dump({"model": clf, "scaler": scaler, "feature_order": FEATURE_ORDER}, out)
    metrics = {
        "model": "RandomForestClassifier",
        "task": "binary_visible_defect_on_bulbs",
        "status": "trained",
        "train_counts": train_counts,
        "test_counts": test_counts,
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "classification_report": report,
        "confusion_matrix": cm,
        "feature_importance": dict(zip(FEATURE_ORDER, clf.feature_importances_.tolist())),
        "checkpoint": str(out.relative_to(ROOT)),
        "notes": [
            "Positive class is folder label 'unhealthy' on bulb images only.",
            "No pixel-level defect annotations were supplied.",
            "Visual unhealthy labels are not proof of internal defects.",
        ],
    }
    (REPORTS / "defect_model_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("defect bulb F1", f1)


if __name__ == "__main__":
    main()
