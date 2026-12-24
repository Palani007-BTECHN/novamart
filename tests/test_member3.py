from sqlalchemy import text

from src.member3_loading.pipeline import run_pipeline


def count(engine):
    with engine.connect() as conn:
        return conn.execute(text("SELECT COUNT(*) FROM sales")).scalar()


def test_rerun_creates_no_duplicates(settings, database):
    first = run_pipeline(settings, "batch1")
    second = run_pipeline(settings, "batch1")
    assert count(database) == first["inserted_count"] == second["unchanged_count"]
    assert second["inserted_count"] == 0


def test_partial_load_recovers(settings, database):
    failed = run_pipeline(settings, "batch1", fail_after=15)
    assert failed["status"] == "failed" and count(database) == 15
    fixed = run_pipeline(settings, "batch1")
    assert count(database) == fixed["valid_row_count"]


def test_incremental_skips_and_full_updates(settings, database):
    run_pipeline(settings, "batch1")
    incremental = run_pipeline(settings, "batch2", mode="incremental")
    assert incremental["skipped_count"] == 8 and incremental["updated_count"] == 0
    full = run_pipeline(settings, "batch2", mode="full")
    assert full["updated_count"] == 1 and full["inserted_count"] == 0
