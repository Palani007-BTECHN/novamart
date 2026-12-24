"""Member 2: business-rule validation and quarantine."""
from __future__ import annotations

import json
import math
import re
from datetime import datetime

import pandas as pd

from src.common.errors import DataQualityError

REVIEW_REASONS = {"UNKNOWN_PRODUCT", "INACTIVE_PRODUCT"}
MAX_LENGTH = {"order_id": 20}
REJECT_COLUMNS = ["source_file", "source_row", "record_key", "rejection_reason",
                  "issue_type", "raw_data"]


def parse_date(value: str, formats: list):
    for fmt in formats:
        try:
            parsed = datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
        if 1900 <= parsed.year <= 2100:
            return parsed
    return None


def to_number(value: str):
    try:
        number = float(value.strip())
    except ValueError:
        return None
    return number if math.isfinite(number) and abs(number) < 1e9 else None


def _split(frame, filename, key, check):
    """Run check(row) -> list of reasons over every row."""
    valid, rejected, seen = [], [], set()
    for position, row in enumerate(frame.to_dict("records")):
        row = {k: v.strip() for k, v in row.items()}
        reasons = [f"MISSING_{c.upper()}" for c, v in row.items() if v == ""]
        reasons += check(row)
        record_key = row[key]
        if record_key and record_key.upper() in seen:
            reasons.append(f"DUPLICATE_{key.upper()}")
        if reasons:
            rejected.append({
                "source_file": filename,
                "source_row": position + 2,        # line number including the header
                "record_key": record_key[:50],
                "rejection_reason": ";".join(reasons),
                "issue_type": "review" if REVIEW_REASONS & set(reasons) else "rejected",
                "raw_data": json.dumps(row),
            })
        else:
            seen.add(record_key.upper())
            valid.append({**row, "source_row": position + 2})
    columns = list(frame.columns) + ["source_row"]
    return pd.DataFrame(valid, columns=columns), rejected


def validate_masters(data: dict, settings) -> tuple:
    def customer(row):
        reasons = []
        if row["email"] and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", row["email"]):
            reasons.append("INVALID_EMAIL")
        if row["registration_date"] and parse_date(row["registration_date"], settings.date_formats) is None:
            reasons.append("INVALID_REGISTRATION_DATE")
        return reasons

    def product(row):
        reasons = []
        price = to_number(row["standard_price"])
        if row["standard_price"] and (price is None or price <= 0):
            reasons.append("INVALID_STANDARD_PRICE")
        if row["active_flag"] and row["active_flag"].upper() not in ("Y", "N"):
            reasons.append("INVALID_ACTIVE_FLAG")
        return reasons

    clean, rejected = {}, []
    for name, key, check in (("customers", "customer_id", customer),
                             ("products", "product_id", product),
                             ("stores", "store_id", lambda row: [])):
        clean[name], bad = _split(data[name], settings.master_files[name], key, check)
        rejected += bad
    return clean, rejected


def validate_data(data: dict, settings, sales_filename: str) -> tuple:
    """Return (clean masters and valid sales, rejected records)."""
    clean, rejected = validate_masters(data, settings)
    customers = set(clean["customers"]["customer_id"])
    stores = set(clean["stores"]["store_id"])
    active = {r["product_id"]: r["active_flag"].upper() == "Y"
              for r in clean["products"].to_dict("records")}

    def sale(row):
        reasons = []
        for column, limit in MAX_LENGTH.items():
            if len(row[column]) > limit:
                reasons.append(f"{column.upper()}_TOO_LONG")
        if row["order_date"] and parse_date(row["order_date"], settings.date_formats) is None:
            reasons.append("INVALID_ORDER_DATE")
        if row["customer_id"] and row["customer_id"] not in customers:
            reasons.append("UNKNOWN_CUSTOMER")
        if row["product_id"] and row["product_id"] not in active:
            reasons.append("UNKNOWN_PRODUCT")
        elif row["product_id"] and not active[row["product_id"]]:
            reasons.append("INACTIVE_PRODUCT")
        if row["store_id"] and row["store_id"] not in stores:
            reasons.append("UNKNOWN_STORE")
        quantity, price = to_number(row["quantity"]), to_number(row["unit_price"])
        discount = to_number(row["discount"])
        if row["quantity"] and (quantity is None or quantity <= 0 or quantity != int(quantity)):
            reasons.append("INVALID_QUANTITY")
        if row["unit_price"] and (price is None or round(price, 2) <= 0):
            reasons.append("INVALID_UNIT_PRICE")
        if row["discount"]:
            if discount is None or discount < 0:
                reasons.append("INVALID_DISCOUNT")
            elif quantity and price and quantity > 0 and price > 0 \
                    and round(discount, 2) > round(quantity * round(price, 2), 2):
                reasons.append("DISCOUNT_EXCEEDS_GROSS")
        return reasons

    clean["sales"], bad = _split(data["sales"], sales_filename, "order_id", sale)
    rejected += bad
    return clean, pd.DataFrame(rejected, columns=REJECT_COLUMNS)


def enforce_threshold(source_rows: int, valid_rows: int, minimum: float) -> None:
    if source_rows and 100 * valid_rows / source_rows < minimum:
        raise DataQualityError(
            f"Only {valid_rows}/{source_rows} sales rows are valid; "
            f"minimum is {minimum}%. Nothing was loaded.")
