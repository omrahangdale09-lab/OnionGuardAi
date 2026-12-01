#!/usr/bin/env python3
"""XGBoost shelf-life training entrypoint.

Does not fabricate labels. Exits with a documented awaiting-data status.
"""

from __future__ import annotations

import json

from ml.paths import REPORTS
from ml.shelf_life.model import STATUS


def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    payload = {
        **STATUS,
        "training_attempted": True,
        "rows_found": 0,
        "reason": "No storage-duration or quality-rejection labels exist in the supplied datasets.",
    }
    (REPORTS / "shelf_life_status.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
