# OnionGuard AI

AI-powered onion quality, mandi price and economic decision-support system for SIH problem statement **SIH26031**.

This is a **software-only** project. It does not use Arduino, ESP32, DHT22 or any physical sensors.

## What the supplied data actually contains

Inspected from the workspace (do not assume extra columns):

| Source | Finding |
|---|---|
| Nested image zip (`image datasetet red & white onions`) | **16,300** JPEGs of leaves and bulbs, with folder labels for healthy/unhealthy, red/white (bulbs), single/multiple |
| Unhealthy bulb folders | **4,040** images used as the defective-onion subset (Dataset 2 is not a separate archive) |
| `image datasetet red & white onions1` | Truncated zip — **not used** |
| `price datasets for projects.zip` | Daily onion prices for **Ahmedabad, Hyderabad, Mumbai** (2020-01-01 to 2024-01-31) |
| `All Metadata.xlsx` | Camera EXIF only — no shelf-life or storage labels |

**Not available:** labelled storage duration, daily weight loss, warehouse temperature/humidity. XGBoost shelf-life and LSTM weight-loss UIs are present but clearly marked as awaiting data.

## Stack

- Frontend: Next.js, React, TypeScript, Tailwind CSS, Recharts
- Backend: FastAPI
- Models: EfficientNet-B0 (PyTorch), Random Forest, SARIMAX
- Local history: SQLite

## Local setup

Python 3.12 is required (PyTorch does not install cleanly on 3.14). A `.venv` can be created with `uv`.

```bash
cd onionguard-ai
# if the venv does not exist:
uv venv .venv --python 3.12
source .venv/bin/activate
pip install -r requirements.txt

export PYTHONPATH=.
python -m ml.data_processing.inspect_datasets
python -m ml.price_forecasting.train_sarimax
python -m ml.quality_prediction.train_rf
python -m ml.image_classification.train --epochs 4 --max-per-class 250

# API
uvicorn backend.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000 (API at http://127.0.0.1:8000).

Optional one-shot training:

```bash
PYTHONPATH=. python -m ml.train_pipeline
```

Image training can take several minutes. `--max-per-class 0` uses every labelled image.

## API

- `POST /api/predict/image`
- `POST /api/predict/batch`
- `GET  /api/market/prices`
- `POST /api/market/forecast`
- `POST /api/financial/calculate`
- `POST /api/decision/recommend`
- `GET  /api/models/status`
- `GET  /api/datasets/summary`
- `GET  /api/dashboard`

## Limitations

See `reports/limitations.md` and `reports/data_readiness.md`.

Visual unhealthy predictions are **not** proof of internal defects. Sell/store recommendations that use weight-loss or spoilage percentages are **hypothetical scenarios** unless a validated storage dataset is added later.
