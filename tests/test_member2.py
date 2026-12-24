import pytest

from src.common.errors import DataQualityError
from src.member1_extraction.extract import extract_data
from src.member2_transformation.transform import normalise_city, transform_data
from src.member2_transformation.validate import enforce_threshold, validate_data


def test_every_injected_problem_is_rejected(settings):
    data = extract_data(settings, settings.source_dir / "sales_orders.csv")
    clean, rejected = validate_data(data, settings, "sales_orders.csv")
    reasons = " ".join(rejected.rejection_reason)
    for code in ("INVALID_QUANTITY", "UNKNOWN_PRODUCT", "INACTIVE_PRODUCT", "INVALID_ORDER_DATE",
                 "UNKNOWN_CUSTOMER", "INVALID_UNIT_PRICE", "DISCOUNT_EXCEEDS_GROSS",
                 "MISSING_STORE_ID", "DUPLICATE_ORDER_ID"):
        assert code in reasons
    assert len(clean["sales"]) + len(rejected) == len(data["sales"])
    sales = transform_data(clean, settings)["sales"]
    expected = (sales.quantity * sales.unit_price - sales.discount).round(2)
    assert (sales.net_sales == expected).all()


def test_city_and_threshold():
    assert normalise_city("  bangalore ") == "Bengaluru"
    with pytest.raises(DataQualityError):
        enforce_threshold(10, 2, 50)
