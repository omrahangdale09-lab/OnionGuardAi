from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATASETS = ROOT / "datasets"
ONION_IMAGES = DATASETS / "onion_images"
DEFECTIVE_ONIONS = DATASETS / "defective_onions"
MANDI_PRICES = DATASETS / "mandi_prices"
RAW = DATASETS / "raw"
REPORTS = ROOT / "reports"
TRAINED_MODELS = ROOT / "trained_models"
MANIFESTS = DATASETS / "manifests"

for path in (REPORTS, TRAINED_MODELS, MANIFESTS, DEFECTIVE_ONIONS):
    path.mkdir(parents=True, exist_ok=True)
