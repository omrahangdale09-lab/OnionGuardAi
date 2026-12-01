#!/usr/bin/env python3
"""Run inspection, splits, price model, RF, then EfficientNet."""

from ml.data_processing.inspect_datasets import main as inspect_main
from ml.data_processing.splits import build_splits


def main():
    inspect_main()
    build_splits()
    from ml.price_forecasting.train_sarimax import main as train_prices
    from ml.quality_prediction.train_rf import main as train_rf
    from ml.image_classification.train import main as train_images

    from ml.defect_detection.train import main as train_defect
    from ml.shelf_life.train import main as train_shelf

    train_prices()
    train_rf()
    train_defect()
    train_shelf()
    train_images()


if __name__ == "__main__":
    main()
