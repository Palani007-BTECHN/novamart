import dataclasses
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.common.config import load_settings  # noqa: E402
from src.common.errors import DatabaseUnavailableError  # noqa: E402
from src.common.logging_setup import get_logger  # noqa: E402
from src.member3_loading.database import connect  # noqa: E402


@pytest.fixture
def settings(tmp_path):
    base = load_settings()
    folders = {n: tmp_path / n for n in ("processed_dir", "rejected_dir", "reports_dir", "logs_dir")}
    for folder in folders.values():
        folder.mkdir()
    return dataclasses.replace(base, db_name=f"{base.db_name}_test", connect_retries=0, **folders)


@pytest.fixture
def database(settings):
    """A fresh, separate test database. Skips when MySQL is not reachable."""
    try:
        engine = connect(settings, get_logger(settings.logs_dir), reset=True)
    except DatabaseUnavailableError as exc:
        pytest.skip(str(exc))
    yield engine
    with engine.begin() as conn:
        conn.exec_driver_sql(f"DROP DATABASE `{settings.db_name}`")
    engine.dispose()
