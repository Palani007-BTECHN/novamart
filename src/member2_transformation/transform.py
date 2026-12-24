"""Member 2: clean, standardise, join and calculate."""
from __future__ import annotations

import pandas as pd

from src.member2_transformation.validate import parse_date

CITY_ALIASES = {"bangalore": "Bengaluru", "bombay": "Mumbai", "madras": "Chennai",
                "calcutta": "Kolkata", "hyd": "Hyderabad", "new delhi": "Delhi"}


def normalise_text(value: str) -> str:
    return " ".join(value.split()).title()


def normalise_city(value: str) -> str:
    cleaned = " ".join(value.split())
    return CITY_ALIASES.get(cleaned.lower(), cleaned.title())


def transform_data(clean: dict, settings) -> dict:
    """Return typed master tables, sales facts and the joined reporting dataset."""
    customers = clean["customers"].drop(columns="source_row").copy()
    products = clean["products"].drop(columns="source_row").copy()
    stores = clean["stores"].drop(columns="source_row").copy()
    sales = clean["sales"].copy()

    customers["city"] = customers["city"].map(normalise_city)
    customers["email"] = customers["email"].str.lower()
    customers["registration_date"] = customers["registration_date"].map(
        lambda v: parse_date(v, settings.date_formats))
    products["category"] = products["category"].map(normalise_text)
    products["standard_price"] = products["standard_price"].astype(float).round(2)
    products["active_flag"] = products["active_flag"].str.upper()
    stores["city"] = stores["city"].map(normalise_city)
    stores["region"] = stores["region"].map(normalise_text)

    sales["order_date"] = sales["order_date"].map(lambda v: parse_date(v, settings.date_formats))
    sales["quantity"] = sales["quantity"].astype(float).astype(int)
    for column in ("unit_price", "discount"):
        sales[column] = sales[column].astype(float).round(2)
    sales["gross_amount"] = (sales["quantity"] * sales["unit_price"]).round(2)
    sales["net_sales"] = (sales["gross_amount"] - sales["discount"]).round(2)

    reporting = (sales
                 .merge(customers[["customer_id", "customer_name", "city"]], on="customer_id", how="left")
                 .rename(columns={"city": "customer_city"})
                 .merge(products[["product_id", "product_name", "category"]], on="product_id", how="left")
                 .merge(stores, on="store_id", how="left")
                 .rename(columns={"city": "store_city"}))
    return {"customers": customers, "products": products, "stores": stores,
            "sales": sales, "reporting": reporting}
