import pytest

from src.common.errors import EmptyInputError, SchemaError
from src.member1_extraction.extract import extract_data, read_source
from src.member1_extraction.profile import profile_data


def test_sources_have_at_least_30_rows(settings):
    data = extract_data(settings, settings.source_dir / settings.batches["batch1"])
    assert all(len(frame) >= 30 for frame in data.values())
    assert len(profile_data(data)) == 4


def test_missing_column(tmp_path):
    path = tmp_path / "s.csv"
    path.write_text("order_id,order_date\n1,2026-01-01\n")
    with pytest.raises(SchemaError, match="discount"):
        read_source(path, "sales")


def test_zero_byte_file(tmp_path):
    path = tmp_path / "s.csv"
    path.write_text("")
    with pytest.raises(EmptyInputError):
        read_source(path, "sales")
