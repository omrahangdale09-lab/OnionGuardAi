#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import classification_report, confusion_matrix
from torch import nn
from torch.utils.data import DataLoader
from tqdm import tqdm

from ml.data_processing.labels import CLASS_NAMES
from ml.data_processing.splits import build_splits
from ml.image_classification.dataset import OnionImageDataset, eval_transforms, train_transforms
from ml.image_classification.model import build_efficientnet_b0, freeze_backbone
from ml.paths import MANIFESTS, REPORTS, TRAINED_MODELS, ROOT


def device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def run_epoch(model, loader, criterion, optimizer, dev, train: bool):
    model.train(train)
    total_loss = 0.0
    correct = 0
    n = 0
    for images, labels, _ in tqdm(loader, leave=False):
        images = images.to(dev)
        labels = labels.to(dev)
        if train:
            optimizer.zero_grad()
        logits = model(images)
        loss = criterion(logits, labels)
        if train:
            loss.backward()
            optimizer.step()
        total_loss += loss.item() * images.size(0)
        pred = logits.argmax(1)
        correct += (pred == labels).sum().item()
        n += images.size(0)
    return total_loss / max(n, 1), correct / max(n, 1)


@torch.no_grad()
def collect_predictions(model, loader, dev):
    y_true, y_pred, y_prob = [], [], []
    model.eval()
    for images, labels, _ in loader:
        images = images.to(dev)
        logits = model(images)
        prob = torch.softmax(logits, dim=1).cpu().numpy()
        y_prob.append(prob)
        y_pred.extend(prob.argmax(1).tolist())
        y_true.extend(labels.numpy().tolist())
    return np.array(y_true), np.array(y_pred), np.concatenate(y_prob, axis=0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--max-per-class", type=int, default=300, help="Cap per split/class to keep training tractable. Use 0 for all images.")
    parser.add_argument("--unfreeze-from-epoch", type=int, default=2)
    args = parser.parse_args()

    build_splits()
    split_csv = MANIFESTS / "image_splits.csv"
    max_per = args.max_per_class or None
    train_ds = OnionImageDataset(split_csv, "train", train_transforms(), max_per)
    val_ds = OnionImageDataset(split_csv, "val", eval_transforms(), max_per)
    test_ds = OnionImageDataset(split_csv, "test", eval_transforms(), max_per)

    train_labels = [train_ds.rows[i]["class_name"] for i in range(len(train_ds))]
    counts = Counter(train_labels)
    weights = torch.tensor(
        [1.0 / max(counts.get(name, 1), 1) for name in CLASS_NAMES], dtype=torch.float32
    )
    weights = weights / weights.sum() * len(CLASS_NAMES)

    dev = device()
    model = build_efficientnet_b0(pretrained=True)
    freeze_backbone(model, freeze=True)
    model.to(dev)
    criterion = nn.CrossEntropyLoss(weight=weights.to(dev))
    optimizer = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=args.lr)

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=args.batch_size, shuffle=False, num_workers=0)

    history = []
    best_val = -1.0
    ckpt = TRAINED_MODELS / "efficientnet_b0_onion.pt"
    for epoch in range(1, args.epochs + 1):
        if epoch == args.unfreeze_from_epoch:
            print("Unfreezing top feature blocks for fine-tuning...")
            for p in model.features[-3:].parameters():
                p.requires_grad = True
            optimizer = torch.optim.AdamW(filter(lambda p: p.requires_grad, model.parameters()), lr=args.lr * 0.2)
        tr_loss, tr_acc = run_epoch(model, train_loader, criterion, optimizer, dev, True)
        va_loss, va_acc = run_epoch(model, val_loader, criterion, optimizer, dev, False)
        history.append({"epoch": epoch, "train_loss": tr_loss, "train_acc": tr_acc, "val_loss": va_loss, "val_acc": va_acc})
        print(f"epoch {epoch} train_acc={tr_acc:.3f} val_acc={va_acc:.3f}")
        if va_acc >= best_val:
            best_val = va_acc
            torch.save(
                {
                    "state_dict": model.state_dict(),
                    "class_names": CLASS_NAMES,
                    "val_acc": va_acc,
                    "train_images": len(train_ds),
                    "val_images": len(val_ds),
                    "test_images": len(test_ds),
                    "max_per_class": max_per,
                },
                ckpt,
            )

    bundle = torch.load(ckpt, map_location=dev, weights_only=False)
    model.load_state_dict(bundle["state_dict"])
    y_true, y_pred, _ = collect_predictions(model, test_loader, dev)
    report = classification_report(y_true, y_pred, target_names=CLASS_NAMES, output_dict=True, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(CLASS_NAMES)))).tolist()
    metrics = {
        "model": "EfficientNet-B0",
        "status": "trained",
        "device": str(dev),
        "train_images_used": len(train_ds),
        "val_images_used": len(val_ds),
        "test_images_used": len(test_ds),
        "max_per_class": max_per,
        "best_val_acc": best_val,
        "test_classification_report": report,
        "confusion_matrix": cm,
        "class_names": CLASS_NAMES,
        "history": history,
        "checkpoint": str(ckpt.relative_to(ROOT)),
        "notes": [
            "Metrics below are from the held-out test split of the images actually used in this run.",
            "Visual unhealthy labels are folder-derived and do not prove internal defects.",
        ],
    }
    (REPORTS / "image_model_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print("saved", ckpt)
    print("test macro f1", report["macro avg"]["f1-score"])


if __name__ == "__main__":
    main()
