# Notebook-style inspection notes

Run the canonical inspector instead of duplicating logic:

```bash
cd onionguard-ai
source .venv/bin/activate
PYTHONPATH=. python -m ml.data_processing.inspect_datasets
```

Outputs:

- `reports/data_readiness.md`
- `reports/dataset_summary.json`
- `datasets/manifests/image_manifest.csv`
- `datasets/manifests/mandi_prices_clean.csv`
