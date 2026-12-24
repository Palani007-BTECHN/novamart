"""Member 1: profile incoming data (counts, types, nulls, duplicates, samples)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

KEYS = {"sales": "order_id", "customers": "customer_id",
        "products": "product_id", "stores": "store_id"}


def inferred_type(series: pd.Series) -> str:
    values = series[series.str.strip() != ""]
    if values.empty:
        return "empty"
    if pd.to_numeric(values, errors="coerce").notna().all():
        return "numeric"
    if pd.to_datetime(values, format="%Y-%m-%d", errors="coerce").notna().all():
        return "date"
    return "text"


def profile_data(data: dict, output_dir: Path | None = None) -> pd.DataFrame:
    """Return the dataset summary; optionally save summary, column and sample reports."""
    summary, columns, samples = [], [], []
    for name, frame in data.items():
        blank = frame.apply(lambda s: s.str.strip() == "")
        summary.append({
            "dataset": name,
            "row_count": len(frame),
            "column_count": len(frame.columns),
            "null_values": int(blank.sum().sum()),
            "duplicate_rows": int(frame.duplicated().sum()),
            "duplicate_keys": int(frame[KEYS[name]].str.strip().duplicated().sum()),
        })
        for column in frame.columns:
            columns.append({"dataset": name, "column": column,
                            "data_type": inferred_type(frame[column]),
                            "pandas_dtype": str(frame[column].dtype),
                            "null_count": int(blank[column].sum()),
                            "distinct_values": int(frame[column].nunique())})
        samples.append(f"--- {name}: first 5 records ---\n{frame.head().to_string(index=False)}\n")
    result = pd.DataFrame(summary)
    if output_dir:
        output_dir.mkdir(parents=True, exist_ok=True)
        result.to_csv(output_dir / "profile_summary.csv", index=False)
        pd.DataFrame(columns).to_csv(output_dir / "profile_columns.csv", index=False)
        (output_dir / "profile_samples.txt").write_text("\n".join(samples), encoding="utf-8")
    return result


def main() -> None:
    """Standalone run: python -m src.member1_extraction.profile"""
    from src.common.config import load_settings
    from src.member1_extraction.extract import extract_data

    settings = load_settings()
    data = extract_data(settings, settings.source_dir / settings.batches["batch1"])
    folder = settings.reports_dir / "extraction"
    print(profile_data(data, folder).to_string(index=False))
    print((folder / "profile_columns.csv").read_text())
    print((folder / "profile_samples.txt").read_text())
    print(f"Reports saved in {folder}")


if __name__ == "__main__":
    main()
