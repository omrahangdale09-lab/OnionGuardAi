# Stage 1: Build static Next.js frontend
FROM node:20-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: FastAPI + ML inference runtime
FROM python:3.12-slim
WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1

# Install CPU-only PyTorch wheels first to avoid multi-GB CUDA downloads on Render
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend ./backend
COPY ml ./ml
COPY reports ./reports
COPY trained_models ./trained_models
COPY datasets/mandi_prices ./datasets/mandi_prices
COPY datasets/manifests/mandi_prices_clean.csv ./datasets/manifests/mandi_prices_clean.csv

# Precomputed forecasts + price CSV are already included; ensure forecast cache exists
RUN test -f reports/sarimax_forecasts.json || python -m ml.price_forecasting.train_sarimax && rm -f trained_models/sarimax_*.joblib

# Copy static frontend export to be served by FastAPI
COPY --from=frontend-builder /app/frontend/out ./frontend/out

EXPOSE 10000
CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
