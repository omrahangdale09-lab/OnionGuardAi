# OnionGuard AI — Data Readiness Report

Generated: 2026-11-12T19:25:09.408876Z

Raw supplier files were preserved in the parent workspace. Processed manifests live under `datasets/manifests/`.

## Dataset inventory (as found)

| Workspace file | Role | Status |
|---|---|---|
| `image datasetet red & white onions` (nested zip) | Red/white onion images + healthy/unhealthy labels | Used |
| `image datasetet red & white onions1` | Apparent second image archive | **Unusable** (truncated zip, missing central directory) |
| `Image Dataset of Red and White Onion Bulbs and Lea.zip` | Duplicate name | **Empty (0 bytes)** |
| `price datasets for projects.zip` | Mandi prices | Used (Ahmedabad, Hyderabad, Mumbai) |
| `All Metadata.xlsx` | Image EXIF metadata | Used for inspection only |

## Dataset 1 & 2 — Onion images

- Total JPEG files: **16300**
- Defective/unhealthy bulb images (Dataset 2 subset): **4040**
- Corrupted images: **0**
- Duplicate-content groups: **28** (57 files involved)
- Unlabelled images: **0**

### Class counts (from folder names)

- `bulb_healthy_red`: 4110
- `bulb_healthy_white`: 4110
- `bulb_unhealthy_red`: 2020
- `bulb_unhealthy_white`: 2020
- `leaf_healthy`: 2020
- `leaf_unhealthy`: 2020

- Parts: `{'bulb': 12260, 'leaf': 4040}`
- Health: `{'unhealthy': 6060, 'healthy': 10240}`
- Colour (None = leaf images without colour folder): `{'white': 6130, 'red': 6130, 'None': 4040}`
- Composition: `{'multiple': 6260, 'single': 10040}`
- Resolution range: [576, 768] to [1024, 768] (2 unique sizes)

### Label notes

- Folder structure provides part (leaf/bulb), health, colour (bulbs only) and composition.
- No bounding-box or pixel-level defect annotations were found.
- Second workspace archive 'image datasetet red & white onions1' is a truncated zip and was not used.
- Visual unhealthy labels are not proof of internal defects.
- All Metadata.xlsx contains camera EXIF fields, not quality or storage labels.

## Dataset 3 — Mandi prices

### Ahmedabad (Gujarat)

- Raw rows: 1492
- Rows with a modal price: **776**
- Date range (valid rows): 2020-01-02 to 2024-01-08
- Modal price range: 650.0 – 5250.0 (mean 1786.59)
- Missing cells: `{'Min.Price': 716, 'Max.Price': 716, 'Model.Price': 716, 'Retail.Price': 716, 'ArrivalQty': 716}`
- Columns present: `['Month', 'Min.Price', 'Max.Price', 'Model.Price', 'Retail.Price', 'ArrivalQty']`

### Hyderabad (Telangana)

- Raw rows: 1492
- Rows with a modal price: **1123**
- Date range (valid rows): 2020-01-01 to 2024-01-31
- Modal price range: 500.0 – 7600.0 (mean 1701.42)
- Missing cells: `{'Min.Price': 369, 'Max.Price': 369, 'Model.Price': 369, 'Retail.Price': 369, 'ArrivalQty': 369}`
- Columns present: `['Month', 'Min.Price', 'Max.Price', 'Model.Price', 'Retail.Price', 'ArrivalQty']`

### Mumbai (Maharashtra)

- Raw rows: 1492
- Rows with a modal price: **1072**
- Date range (valid rows): 2020-01-01 to 2024-01-31
- Modal price range: 750.0 – 7000.0 (mean 1939.76)
- Missing cells: `{'Min.Price': 420, 'Max.Price': 420, 'Model.Price': 420, 'Retail.Price': 420, 'ArrivalQty': 420}`
- Columns present: `['Month', 'Min.Price', 'Max.Price', 'Model.Price', 'Retail.Price', 'ArrivalQty']`

### Schema gaps

- **state**: Not present in CSV; inferred from filename only.
- **district**: Not present in CSV; inferred from filename only.
- **commodity**: Not present as a column; files are named onion_price_dataset_*.csv.
- **variety**: Not present.
- **market**: Not present as a column; inferred from filename.

- Combined valid onion price rows: **2971**
- Values match typical Agmarknet onion quotations in INR per quintal; the files do not contain an explicit unit column.

## Unavailable modelling data

The following modules cannot be trained from the supplied files:

- Shelf-life / storage-duration labels (XGBoost regressor)
- Sequential weight-loss observations (LSTM)
- Warehouse temperature and humidity histories
- Ground-truth internal defect labels

Those model cards are implemented as awaiting validated experimental datasets.

## Preprocessing actions taken

- Image manifest written with folder-derived labels.
- Price records with empty modal prices dropped (not imputed).
- Dates parsed to ISO `YYYY-MM-DD`.
- Market/state/district attached from filenames only, and documented as inferred.
