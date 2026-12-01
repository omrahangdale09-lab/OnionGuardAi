from __future__ import annotations

from functools import lru_cache

import joblib
import numpy as np
from PIL import Image

from ml.image_classification.infer import visual_features
from ml.paths import TRAINED_MODELS


@lru_cache(maxsize=1)
def load_rf():
    path = TRAINED_MODELS / "quality_risk_rf.joblib"
    if not path.exists():
        return None
    return joblib.load(path)


def predict_quality_risk(image: Image.Image) -> dict:
    bundle = load_rf()
    if bundle is None:
        return {"available": False, "reason": "Random forest checkpoint not found."}
    feats = visual_features(image)
    x = np.array([[feats[k] for k in bundle["feature_order"]]], dtype=np.float32)
    xs = bundle["scaler"].transform(x)
    proba = bundle["model"].predict_proba(xs)[0]
    classes = list(bundle["model"].classes_)
    defect_index = classes.index(1) if 1 in classes else int(np.argmax(classes))
    defect_p = float(proba[defect_index])
    if defect_p >= 0.66:
        risk = "high"
    elif defect_p >= 0.4:
        risk = "moderate"
    else:
        risk = "low"
    return {
        "available": True,
        "defect_probability": defect_p,
        "quality_risk": risk,
        "visual_features": feats,
    }
