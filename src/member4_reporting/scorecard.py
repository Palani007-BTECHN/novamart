"""Member 4: batch data-quality scorecard."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

KEYS = {"sales": "order_id", "customers": "customer_id",
        "products": "product_id", "stores": "store_id"}


def quality_scorecard(data: dict, rejected: pd.DataFrame, sales_file: str, settings,
                      folder: Path | None = None) -> pd.DataFrame:
    rows = []
    for name, frame in data.items():
        filename = sales_file if name == "sales" else settings.master_files[name]
        bad = rejected[rejected["source_file"] == filename]
        total = len(frame)
        missing = sum(int((frame[c].str.strip() == "").sum()) for c in frame.columns)
        rows.append({
            "dataset": name,
            "total_rows": total,
            "valid_rows": total - len(bad),
            "rejected_rows": len(bad),
            "flagged_for_review": int((bad["issue_type"] == "review").sum()),
            "duplicate_keys": int(frame[KEYS[name]].str.strip().str.upper().duplicated().sum()),
            "missing_mandatory_values": missing,
            "valid_percentage": round(100 * (total - len(bad)) / total, 2) if total else 0.0,
        })
    result = pd.DataFrame(rows)
    if folder:
        result.to_csv(folder / "quality_scorecard.csv", index=False)
    return result
