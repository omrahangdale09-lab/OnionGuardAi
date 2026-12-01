"""Create leakage-aware image splits grouped by onion_id."""

from __future__ import annotations

import csv
import json
from collections import defaultdict

from sklearn.model_selection import train_test_split

from ml.paths import MANIFESTS, REPORTS


def build_splits(seed: int = 42, train_size: float = 0.7, val_size: float = 0.15) -> dict:
    rows = list(csv.DictReader((MANIFESTS / "image_manifest.csv").open(encoding="utf-8")))
    rows = [r for r in rows if r.get("class_name")]
    by_id: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_id[row["onion_id"]].append(row)

    groups = []
    for onion_id, items in by_id.items():
        classes = {i["class_name"] for i in items}
        groups.append(
            {
                "onion_id": onion_id,
                "class_name": next(iter(classes)),
                "n_images": len(items),
                "multi_class_group": len(classes) > 1,
            }
        )

    labels = [g["class_name"] for g in groups]
    train_groups, temp_groups = train_test_split(
        groups, test_size=1 - train_size, random_state=seed, stratify=labels
    )
    temp_labels = [g["class_name"] for g in temp_groups]
    relative_val = val_size / (1 - train_size)
    val_groups, test_groups = train_test_split(
        temp_groups, test_size=1 - relative_val, random_state=seed, stratify=temp_labels
    )

    def expand(group_list: list[dict], split: str) -> list[dict]:
        ids = {g["onion_id"] for g in group_list}
        out = []
        for row in rows:
            if row["onion_id"] in ids:
                item = dict(row)
                item["split"] = split
                out.append(item)
        return out

    split_rows = expand(train_groups, "train") + expand(val_groups, "val") + expand(test_groups, "test")
    path = MANIFESTS / "image_splits.csv"
    fieldnames = list(split_rows[0].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(split_rows)

    summary = {
        "group_by": "onion_id (image stem)",
        "note": "Each filename is unique in this dataset, so grouping equals per-image splits. Stratified by class_name.",
        "n_groups": len(groups),
        "multi_class_groups": sum(1 for g in groups if g["multi_class_group"]),
        "counts": {
            "train": len(train_groups),
            "val": len(val_groups),
            "test": len(test_groups),
        },
    }
    (REPORTS / "image_splits.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
