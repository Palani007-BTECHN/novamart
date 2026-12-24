"""Member 1: read the CSV sources and check their structure."""
from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

from src.common.errors import EmptyInputError, SchemaError

REQUIRED_COLUMNS = {
    "sales": ["order_id", "order_date", "customer_id", "product_id",
              "quantity", "unit_price", "discount", "store_id"],
    "customers": ["customer_id", "customer_name", "email", "city", "registration_date"],
    "products": ["product_id", "product_name", "category", "standard_price", "active_flag"],
    "stores": ["store_id", "store_name", "city", "region"],
}


def standardise_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """'  Order ID ' becomes 'order_id'."""
    frame.columns = [str(c).strip().lower().replace(" ", "_").replace("-", "_")
                     for c in frame.columns]
    return frame


def read_source(path: Path, dataset: str) -> pd.DataFrame:
    """Read one CSV as text so that bad values survive to validation."""
    path = Path(path)
    if not path.is_file():
        raise EmptyInputError(f"Source file not found: {path}")
    try:
        frame = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    except pd.errors.EmptyDataError as exc:
        raise EmptyInputError(f"{path.name} is completely empty (no header)") from exc
    except (pd.errors.ParserError, UnicodeDecodeError) as exc:
        raise SchemaError(f"{path.name} is not a readable UTF-8 CSV: {exc}") from exc
    frame = standardise_columns(frame)
    if frame.columns.duplicated().any():
        raise SchemaError(f"{path.name} has repeated column names")
    missing = [c for c in REQUIRED_COLUMNS[dataset] if c not in frame.columns]
    if missing:
        raise SchemaError(f"{path.name} is missing required column(s): {', '.join(missing)}")
    extra = [c for c in frame.columns if c not in REQUIRED_COLUMNS[dataset]]
    if extra:
        logging.getLogger("novamart").warning(
            "Schema change: %s has extra column(s) %s (ignored)", path.name, extra)
    return frame[REQUIRED_COLUMNS[dataset]].copy()


def extract_data(settings, sales_path: Path) -> dict:
    """Return the four source datasets as DataFrames."""
    data = {"sales": read_source(sales_path, "sales")}
    for name, filename in settings.master_files.items():
        data[name] = read_source(settings.source_dir / filename, name)
        if data[name].empty:
            raise EmptyInputError(f"Master file {filename} has a header but no rows")
    if data["sales"].empty:
        message = f"{Path(sales_path).name} has a header but no data rows"
        if settings.empty_sales_policy == "fail":
            raise EmptyInputError(message)
        logging.getLogger("novamart").warning(message)
    return data
