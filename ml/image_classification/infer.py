from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from ml.data_processing.labels import CLASS_NAMES
from ml.image_classification.dataset import infer_transforms
from ml.image_classification.gradcam import GradCAM
from ml.image_classification.model import build_efficientnet_b0
from ml.paths import TRAINED_MODELS


_CACHED_MODEL_BUNDLE = None
_CACHED_MTIME = 0.0


def load_image_model(device: str | None = None):
    global _CACHED_MODEL_BUNDLE, _CACHED_MTIME
    ckpt_path = TRAINED_MODELS / "efficientnet_b0_onion.pt"
    if not ckpt_path.exists():
        return None
    mtime = ckpt_path.stat().st_mtime
    if _CACHED_MODEL_BUNDLE is not None and _CACHED_MTIME == mtime:
        return _CACHED_MODEL_BUNDLE

    if device is None:
        if torch.cuda.is_available():
            device = "cuda"
        elif torch.backends.mps.is_available():
            device = "mps"
        else:
            device = "cpu"
    bundle = torch.load(ckpt_path, map_location=device, weights_only=False)
    model = build_efficientnet_b0(num_classes=len(bundle.get("class_names", CLASS_NAMES)), pretrained=False)
    model.load_state_dict(bundle["state_dict"])
    model.to(device)
    model.eval()
    _CACHED_MODEL_BUNDLE = {
        "model": model,
        "class_names": bundle.get("class_names", CLASS_NAMES),
        "device": device,
        "bundle": bundle,
    }
    _CACHED_MTIME = mtime
    return _CACHED_MODEL_BUNDLE


def visual_features(image: Image.Image) -> dict:
    arr = np.array(image.convert("RGB"))
    # Detect studio backgrounds (bright white or very dark) to focus on the onion
    is_white_bg = (arr[..., 0] > 230) & (arr[..., 1] > 230) & (arr[..., 2] > 230)
    is_black_bg = (arr[..., 0] < 25) & (arr[..., 1] < 25) & (arr[..., 2] < 25)
    bg_mask = is_white_bg | is_black_bg
    bg_ratio = bg_mask.mean()
    if 0.10 < bg_ratio < 0.95:
        pixels = arr[~bg_mask].astype(np.float32) / 255.0
        mean_rgb = pixels.mean(axis=0)
        std_rgb = pixels.std(axis=0)
        brightness = float(pixels.mean())
    else:
        pixels = arr.astype(np.float32) / 255.0
        mean_rgb = pixels.mean(axis=(0, 1))
        std_rgb = pixels.std(axis=(0, 1))
        brightness = float(pixels.mean())

    redness = float(mean_rgb[0] - mean_rgb[1])
    return {
        "mean_r": float(mean_rgb[0]),
        "mean_g": float(mean_rgb[1]),
        "mean_b": float(mean_rgb[2]),
        "std_r": float(std_rgb[0]),
        "std_g": float(std_rgb[1]),
        "std_b": float(std_rgb[2]),
        "redness": redness,
        "brightness": brightness,
    }


def predict_image(image: Image.Image, with_gradcam: bool = True) -> dict:
    loaded = load_image_model()
    if loaded is None:
        return {"available": False, "reason": "EfficientNet-B0 checkpoint not found. Train ml/image_classification/train.py."}

    image_rgb = image.convert("RGB")
    tensor = infer_transforms()(image_rgb).unsqueeze(0).to(loaded["device"])
    model = loaded["model"]
    names = loaded["class_names"]
    with torch.no_grad():
        logits = model(tensor)
        prob = torch.softmax(logits, dim=1)[0].cpu().numpy()
    pred_idx = int(prob.argmax())
    probs = {names[i]: float(prob[i]) for i in range(len(names))}

    # Identify whether the object is primarily leaf or bulb
    leaf_p = probs.get("leaf_healthy", 0.0) + probs.get("leaf_unhealthy", 0.0)
    bulb_p = sum(probs.get(k, 0.0) for k in probs if k.startswith("bulb_"))
    part = "leaf" if leaf_p > bulb_p else "bulb"

    feats = visual_features(image_rgb)

    if part == "leaf":
        color = "green"
        norm = leaf_p if leaf_p > 0 else 1.0
        defect_p = probs.get("leaf_unhealthy", 0.0) / norm
        healthy_p = 1.0 - defect_p
        health_label = "defective" if defect_p >= 0.5 else "healthy"
        predicted_class = f"leaf_{health_label}"
        confidence = probs.get(predicted_class, float(prob[pred_idx]))
    else:
        norm = bulb_p if bulb_p > 0 else 1.0
        bulb_defect_p = (probs.get("bulb_unhealthy_red", 0.0) + probs.get("bulb_unhealthy_white", 0.0)) / norm
        bulb_healthy_p = 1.0 - bulb_defect_p

        bulb_red_p = (probs.get("bulb_healthy_red", 0.0) + probs.get("bulb_unhealthy_red", 0.0)) / norm
        bulb_white_p = (probs.get("bulb_healthy_white", 0.0) + probs.get("bulb_unhealthy_white", 0.0)) / norm

        # Foreground color verification:
        # In RGB, golden/white/yellow onions absorb blue strongly ((b - g) < -0.09)
        # Red/purple onions have anthocyanin where blue is preserved ((b - g) > -0.06 and (r - g) > 0.05)
        bg_diff = feats["mean_b"] - feats["mean_g"]
        rg_diff = feats["mean_r"] - feats["mean_g"]
        if bg_diff < -0.09 or rg_diff < 0.02:
            color = "white"
        elif bg_diff > -0.06 and rg_diff > 0.05:
            color = "red"
        else:
            color = "red" if bulb_red_p >= bulb_white_p else "white"

        health_label = "defective" if bulb_defect_p >= 0.5 else "healthy"
        defect_p = bulb_defect_p
        healthy_p = bulb_healthy_p
        predicted_class = f"bulb_{health_label}_{color}"
        confidence = max(probs.get(predicted_class, float(prob[pred_idx])), float(prob[pred_idx]))

    quality_score = float(np.clip(100.0 * healthy_p, 0.0, 100.0))

    # Match gradcam to predicted category
    cam_target_idx = names.index(predicted_class) if predicted_class in names else pred_idx

    cam_b64 = None
    if with_gradcam:
        cam = None
        try:
            cam = GradCAM(model)
            cam_b64 = cam.overlay(tensor, cam_target_idx, image_rgb)
        except Exception:
            cam_b64 = None
        finally:
            if cam is not None:
                cam.close()

    return {
        "available": True,
        "predicted_class": predicted_class,
        "confidence": float(confidence),
        "probabilities": probs,
        "part": part,
        "colour": color,
        "health_label": health_label,
        "defect_probability": float(defect_p),
        "quality_score": quality_score,
        "visual_features": feats,
        "gradcam_png_base64": cam_b64,
        "disclaimer": "Predictions describe visible appearance only and are not a diagnosis of internal spoilage.",
    }
