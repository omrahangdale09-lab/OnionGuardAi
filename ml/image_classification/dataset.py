from __future__ import annotations

import csv
from pathlib import Path

from PIL import Image
from torch.utils.data import Dataset
from torchvision import transforms

from ml.data_processing.labels import CLASS_TO_INDEX
from ml.paths import ONION_IMAGES

IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def train_transforms():
    return transforms.Compose(
        [
            transforms.Resize((256, 256)),
            transforms.RandomResizedCrop(224, scale=(0.7, 1.0)),
            transforms.RandomHorizontalFlip(),
            transforms.RandomVerticalFlip(p=0.15),
            transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.15),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )


def eval_transforms():
    return transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
        ]
    )


def infer_transforms():
    return eval_transforms()


class OnionImageDataset(Dataset):
    def __init__(self, split_csv: Path, split: str, transform=None, max_per_class: int | None = None):
        self.transform = transform or eval_transforms()
        rows = list(csv.DictReader(split_csv.open(encoding="utf-8")))
        rows = [r for r in rows if r.get("split") == split and r.get("class_name") in CLASS_TO_INDEX]
        if max_per_class:
            counts: dict[str, int] = {}
            limited = []
            for row in rows:
                cls = row["class_name"]
                counts[cls] = counts.get(cls, 0)
                if counts[cls] < max_per_class:
                    limited.append(row)
                    counts[cls] += 1
            rows = limited
        self.rows = rows

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int):
        row = self.rows[idx]
        path = ONION_IMAGES / row["relative_path"]
        image = Image.open(path).convert("RGB")
        if self.transform:
            image = self.transform(image)
        label = CLASS_TO_INDEX[row["class_name"]]
        return image, label, row["relative_path"]
