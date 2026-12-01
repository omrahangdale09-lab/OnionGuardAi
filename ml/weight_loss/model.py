"""LSTM weight-loss architecture placeholder. No sequential storage observations exist."""

from __future__ import annotations

ARCHITECTURE = {
    "model": "LSTM",
    "purpose": "Future onion weight-loss and deterioration trajectory",
    "status": "awaiting_validated_storage_data",
    "message": "Storage prediction model awaiting validated experimental dataset.",
    "required_sequential_fields": [
        "initial_weight",
        "daily_weight",
        "storage_duration",
        "historical_temperature",
        "historical_humidity",
        "quality_deterioration_label",
    ],
    "proposed_architecture": {
        "input_timesteps": "variable daily storage window",
        "lstm_units": [64, 32],
        "dense_head": [16, 1],
        "loss": "MAE on remaining weight fraction",
        "framework": "Keras Sequential (untrained; data unavailable)",
    },
    "available": False,
}


def build_untrained_lstm(timesteps: int = 14, n_features: int = 4):
    """Return an untrained Keras LSTM if TensorFlow is installed, else the schema only."""
    try:
        from tensorflow import keras
    except Exception:
        return None, ARCHITECTURE

    model = keras.Sequential(
        [
            keras.layers.Input(shape=(timesteps, n_features)),
            keras.layers.LSTM(64, return_sequences=True),
            keras.layers.LSTM(32),
            keras.layers.Dense(16, activation="relu"),
            keras.layers.Dense(1, activation="sigmoid"),
        ]
    )
    model.compile(optimizer="adam", loss="mae")
    return model, ARCHITECTURE
