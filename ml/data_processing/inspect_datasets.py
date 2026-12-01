#!/usr/bin/env python3
"""Inspect supplied datasets and write an honest data-readiness report."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from PIL import Image

from ml.data_processing.labels import parse_image_path
from ml.paths import (
    DEFECTIVE_ONIONS,
    MANIFESTS,
    MANDI_PRICES,
    ONION_IMAGES,
    RAW,
    REPORTS,
    ROOT,
)

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
MARKET_META = {
    "ahmedabad": {"market": "Ahmedabad", "district": "Ahmedabad", "state": "Gujarat"},
    "hyderabad": {"market": "Hyderabad", "district": "Hyderabad", "state": "Telangana"},
    "mumbai": {"market": "Mumbai", "district": "Mumbai", "state": "Maharashtra"},
}


def file_md5(path: Path, chunk: int = 1024 * 1024) -> str:
    h = hashlib.md5()
    with path.open("rb") as f:
        while True:
            block = f.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def inspect_images() -> dict:
    files = [p for p in ONION_IMAGES.rglob("*") if p.suffix.lower() in IMAGE_EXTS]
    class_counts: Counter[str] = Counter()
    health_counts: Counter[str] = Counter()
    color_counts: Counter[str] = Counter()
    part_counts: Counter[str] = Counter()
    composition_counts: Counter[str] = Counter()
    unlabeled = 0
    corrupted: list[str] = []
    hashes: dict[str, list[str]] = defaultdict(list)
    sizes: list[tuple[int, int]] = []
    rows: list[dict] = []

    for path in files:
        rel = path.relative_to(ONION_IMAGES)
        labels = parse_image_path(rel)
        if not labels["class_name"]:
            unlabeled += 1
        else:
            class_counts[labels["class_name"]] += 1
        health_counts[str(labels["health"])] += 1
        color_counts[str(labels["color"])] += 1
        part_counts[str(labels["part"])] += 1
        composition_counts[str(labels["composition"])] += 1

        width = height = None
        mode = None
        try:
            with Image.open(path) as img:
                img.verify()
            with Image.open(path) as img:
                width, height = img.size
                sizes.append(img.size)
                mode = img.mode
        except Exception as exc:
            corrupted.append(str(rel))
            labels["corrupt_reason"] = str(exc)

        digest = file_md5(path)
        hashes[digest].append(str(rel))
        row = {
            **labels,
            "relative_path": str(rel).replace("\\", "/"),
            "bytes": path.stat().st_size,
            "md5": digest,
            "width": width,
            "height": height,
            "mode": mode,
        }
        rows.append(row)

    duplicate_groups = {k: v for k, v in hashes.items() if len(v) > 1}
    duplicate_files = sum(len(v) for v in duplicate_groups.values())

    MANIFESTS.mkdir(parents=True, exist_ok=True)
    manifest_path = MANIFESTS / "image_manifest.csv"
    fieldnames = [
        "filename",
        "relative_path",
        "onion_id",
        "part",
        "health",
        "color",
        "composition",
        "class_name",
        "is_defective_bulb",
        "bytes",
        "md5",
        "width",
        "height",
        "mode",
    ]
    with manifest_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    defective_rows = [r for r in rows if r.get("is_defective_bulb")]
    defective_manifest = MANIFESTS / "defective_bulb_manifest.csv"
    with defective_manifest.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(defective_rows)

    readme = DEFECTIVE_ONIONS / "README.txt"
    readme.write_text(
        "Dataset 2 (defective / unhealthy onion bulbs) is a labelled subset of Dataset 1.\n"
        f"Unhealthy bulb images: {len(defective_rows)}\n"
        "Labels come from folder names (2. Unhealthy / Red Onion / White Onion).\n"
        "No separate annotation files were supplied. Images are not copied here to avoid duplication;\n"
        "see datasets/manifests/defective_bulb_manifest.csv.\n",
        encoding="utf-8",
    )

    width_vals = [w for w, _ in sizes]
    height_vals = [h for _, h in sizes]
    return {
        "source": str(ONION_IMAGES),
        "total_images": len(files),
        "unlabeled": unlabeled,
        "corrupted_count": len(corrupted),
        "corrupted_examples": corrupted[:20],
        "duplicate_groups": len(duplicate_groups),
        "duplicate_file_count": duplicate_files,
        "class_counts": dict(class_counts),
        "health_counts": dict(health_counts),
        "color_counts": dict(color_counts),
        "part_counts": dict(part_counts),
        "composition_counts": dict(composition_counts),
        "image_size_min": [min(width_vals), min(height_vals)] if sizes else None,
        "image_size_max": [max(width_vals), max(height_vals)] if sizes else None,
        "unique_resolutions": len(set(sizes)),
        "manifest": str(manifest_path.relative_to(ROOT)),
        "defective_bulb_count": len(defective_rows),
        "notes": [
            "Folder structure provides part (leaf/bulb), health, colour (bulbs only) and composition.",
            "No bounding-box or pixel-level defect annotations were found.",
            "Second workspace archive 'image datasetet red & white onions1' is a truncated zip and was not used.",
            "Visual unhealthy labels are not proof of internal defects.",
            "All Metadata.xlsx contains camera EXIF fields, not quality or storage labels.",
        ],
    }


def inspect_prices() -> dict:
    csv_files = sorted(MANDI_PRICES.glob("*.csv"))
    markets = []
    combined_rows: list[dict] = []
    missing_columns_global = {
        "state": "Not present in CSV; inferred from filename only.",
        "district": "Not present in CSV; inferred from filename only.",
        "commodity": "Not present as a column; files are named onion_price_dataset_*.csv.",
        "variety": "Not present.",
        "market": "Not present as a column; inferred from filename.",
    }

    for csv_path in csv_files:
        key = csv_path.stem.replace("onion_price_dataset_", "").lower()
        meta = MARKET_META.get(key, {"market": key, "district": None, "state": None})
        with csv_path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            columns = reader.fieldnames or []
            rows = list(reader)

        missing_counts: Counter[str] = Counter()
        valid = 0
        modal_values: list[float] = []
        dates: list[datetime] = []
        for row in rows:
            for col in columns:
                if row.get(col) is None or str(row.get(col)).strip() == "":
                    missing_counts[col] += 1
            raw_date = (row.get("Month") or "").strip()
            dt = None
            for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%d-%m-%Y"):
                try:
                    dt = datetime.strptime(raw_date, fmt)
                    break
                except ValueError:
                    continue
            modal_raw = (row.get("Model.Price") or "").strip()
            if dt and modal_raw:
                valid += 1
                modal = float(modal_raw)
                modal_values.append(modal)
                dates.append(dt)
                min_p = (row.get("Min.Price") or "").strip()
                max_p = (row.get("Max.Price") or "").strip()
                retail = (row.get("Retail.Price") or "").strip()
                arrival = (row.get("ArrivalQty") or "").strip()
                combined_rows.append(
                    {
                        "date": dt.strftime("%Y-%m-%d"),
                        "state": meta["state"],
                        "district": meta["district"],
                        "market": meta["market"],
                        "commodity": "Onion",
                        "variety": None,
                        "min_price": float(min_p) if min_p else None,
                        "max_price": float(max_p) if max_p else None,
                        "modal_price": modal,
                        "retail_price": float(retail) if retail else None,
                        "arrival_qty": float(arrival) if arrival else None,
                        "source_file": csv_path.name,
                    }
                )

        markets.append(
            {
                "source_file": csv_path.name,
                "market": meta["market"],
                "state": meta["state"],
                "district": meta["district"],
                "columns": columns,
                "raw_rows": len(rows),
                "valid_modal_rows": valid,
                "missing_counts": dict(missing_counts),
                "date_min": min(dates).strftime("%Y-%m-%d") if dates else None,
                "date_max": max(dates).strftime("%Y-%m-%d") if dates else None,
                "modal_min": min(modal_values) if modal_values else None,
                "modal_max": max(modal_values) if modal_values else None,
                "modal_mean": (sum(modal_values) / len(modal_values)) if modal_values else None,
            }
        )

    cleaned_path = MANIFESTS / "mandi_prices_clean.csv"
    fieldnames = [
        "date",
        "state",
        "district",
        "market",
        "commodity",
        "variety",
        "min_price",
        "max_price",
        "modal_price",
        "retail_price",
        "arrival_qty",
        "source_file",
    ]
    with cleaned_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(sorted(combined_rows, key=lambda r: (r["market"], r["date"])))

    return {
        "source": str(MANDI_PRICES),
        "files": [p.name for p in csv_files],
        "markets": markets,
        "valid_combined_rows": len(combined_rows),
        "cleaned_csv": str(cleaned_path.relative_to(ROOT)),
        "missing_schema_fields": missing_columns_global,
        "price_unit_assumption": "Values match typical Agmarknet onion quotations in INR per quintal; the files do not contain an explicit unit column.",
        "notes": [
            "Column 'Month' stores calendar dates, not months.",
            "Column 'Model.Price' is treated as modal price.",
            "Empty price cells were dropped; they were not imputed.",
            "No variety field is available.",
        ],
    }


def inspect_metadata() -> dict:
    xlsx = RAW / "All Metadata.xlsx"
    return {
        "path": str(xlsx.relative_to(ROOT)) if xlsx.exists() else None,
        "present": xlsx.exists(),
        "observed_fields": [
            "file_path",
            "width",
            "height",
            "dimensions",
            "vertical_resolution",
            "bit_depth",
            "color_representation",
            "camera_maker",
            "camera_model",
            "exposure_time",
            "iso_speed",
            "flash_mode",
        ],
        "quality_or_storage_labels": False,
        "notes": [
            "Metadata workbook is camera/EXIF information for image files.",
            "It does not contain shelf-life, weight-loss, temperature or humidity series.",
        ],
    }


def write_markdown(summary: dict) -> None:
    img = summary["images"]
    prices = summary["prices"]
    lines = [
        "# OnionGuard AI — Data Readiness Report",
        "",
        f"Generated: {summary['generated_at']}",
        "",
        "Raw supplier files were preserved in the parent workspace. Processed manifests live under `datasets/manifests/`.",
        "",
        "## Dataset inventory (as found)",
        "",
        "| Workspace file | Role | Status |",
        "|---|---|---|",
        "| `image datasetet red & white onions` (nested zip) | Red/white onion images + healthy/unhealthy labels | Used |",
        "| `image datasetet red & white onions1` | Apparent second image archive | **Unusable** (truncated zip, missing central directory) |",
        "| `Image Dataset of Red and White Onion Bulbs and Lea.zip` | Duplicate name | **Empty (0 bytes)** |",
        "| `price datasets for projects.zip` | Mandi prices | Used (Ahmedabad, Hyderabad, Mumbai) |",
        "| `All Metadata.xlsx` | Image EXIF metadata | Used for inspection only |",
        "",
        "## Dataset 1 & 2 — Onion images",
        "",
        f"- Total JPEG files: **{img['total_images']}**",
        f"- Defective/unhealthy bulb images (Dataset 2 subset): **{img['defective_bulb_count']}**",
        f"- Corrupted images: **{img['corrupted_count']}**",
        f"- Duplicate-content groups: **{img['duplicate_groups']}** ({img['duplicate_file_count']} files involved)",
        f"- Unlabelled images: **{img['unlabeled']}**",
        "",
        "### Class counts (from folder names)",
        "",
    ]
    for name, count in sorted(img["class_counts"].items()):
        lines.append(f"- `{name}`: {count}")
    lines += [
        "",
        f"- Parts: `{img['part_counts']}`",
        f"- Health: `{img['health_counts']}`",
        f"- Colour (None = leaf images without colour folder): `{img['color_counts']}`",
        f"- Composition: `{img['composition_counts']}`",
        f"- Resolution range: {img['image_size_min']} to {img['image_size_max']} ({img['unique_resolutions']} unique sizes)",
        "",
        "### Label notes",
        "",
    ]
    lines += [f"- {n}" for n in img["notes"]]
    lines += ["", "## Dataset 3 — Mandi prices", ""]
    for m in prices["markets"]:
        lines += [
            f"### {m['market']} ({m['state']})",
            "",
            f"- Raw rows: {m['raw_rows']}",
            f"- Rows with a modal price: **{m['valid_modal_rows']}**",
            f"- Date range (valid rows): {m['date_min']} to {m['date_max']}",
            f"- Modal price range: {m['modal_min']} – {m['modal_max']} (mean {m['modal_mean']:.2f})",
            f"- Missing cells: `{m['missing_counts']}`",
            f"- Columns present: `{m['columns']}`",
            "",
        ]
    lines += ["### Schema gaps", ""]
    for k, v in prices["missing_schema_fields"].items():
        lines.append(f"- **{k}**: {v}")
    lines += [
        "",
        f"- Combined valid onion price rows: **{prices['valid_combined_rows']}**",
        f"- {prices['price_unit_assumption']}",
        "",
        "## Unavailable modelling data",
        "",
        "The following modules cannot be trained from the supplied files:",
        "",
        "- Shelf-life / storage-duration labels (XGBoost regressor)",
        "- Sequential weight-loss observations (LSTM)",
        "- Warehouse temperature and humidity histories",
        "- Ground-truth internal defect labels",
        "",
        "Those model cards are implemented as awaiting validated experimental datasets.",
        "",
        "## Preprocessing actions taken",
        "",
        "- Image manifest written with folder-derived labels.",
        "- Price records with empty modal prices dropped (not imputed).",
        "- Dates parsed to ISO `YYYY-MM-DD`.",
        "- Market/state/district attached from filenames only, and documented as inferred.",
        "",
    ]
    (REPORTS / "data_readiness.md").write_text("\n".join(lines), encoding="utf-8")


def copy_class_samples(summary: dict) -> None:
    sample_dir = ROOT / "datasets" / "samples"
    sample_dir.mkdir(parents=True, exist_ok=True)
    manifest = MANIFESTS / "image_manifest.csv"
    by_class: dict[str, str] = {}
    with manifest.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cls = row["class_name"]
            if cls and cls not in by_class:
                by_class[cls] = row["relative_path"]
    copied = {}
    for cls, rel in by_class.items():
        src = ONION_IMAGES / rel
        dest = sample_dir / f"{cls}.jpg"
        if src.exists():
            shutil.copy2(src, dest)
            copied[cls] = str(dest.relative_to(ROOT))
    summary["sample_images"] = copied


def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    summary = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "project": "OnionGuard AI",
        "software_only": True,
        "images": inspect_images(),
        "prices": inspect_prices(),
        "metadata": inspect_metadata(),
        "storage_series_available": False,
        "shelf_life_labels_available": False,
    }
    copy_class_samples(summary)
    (REPORTS / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    write_markdown(summary)
    print(json.dumps({
        "images": summary["images"]["total_images"],
        "defective_bulbs": summary["images"]["defective_bulb_count"],
        "price_rows": summary["prices"]["valid_combined_rows"],
        "report": "reports/data_readiness.md",
    }, indent=2))


if __name__ == "__main__":
    main()
