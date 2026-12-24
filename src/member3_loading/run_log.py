"""Member 3: run logging to MySQL, with a local fallback when MySQL is down."""
from __future__ import annotations

import json

from sqlalchemy import text

FIELDS = ["run_id", "batch_name", "load_mode", "source_file", "start_time", "end_time",
          "duration_seconds", "status", "source_row_count", "valid_row_count",
          "rejected_row_count", "loaded_row_count", "inserted_count", "updated_count",
          "unchanged_count", "skipped_count", "error_stage", "error_details"]

_UPSERT = text(
    f"INSERT INTO etl_run_log ({', '.join(FIELDS)}) "
    f"VALUES ({', '.join(':' + f for f in FIELDS)}) AS new ON DUPLICATE KEY UPDATE "
    + ", ".join(f"{f}=new.{f}" for f in FIELDS[1:]))


def write_local(settings, record: dict, db_logged: bool) -> None:
    line = {**{f: record.get(f) for f in FIELDS},
            "db_name": settings.db_name, "db_logged": db_logged}
    with open(settings.logs_dir / "run_log.jsonl", "a", encoding="utf-8") as handle:
        handle.write(json.dumps(line, default=str) + "\n")


def log_run(engine, record: dict) -> None:
    """Insert or update one run in etl_run_log."""
    with engine.begin() as conn:
        conn.execute(_UPSERT, {f: record.get(f) for f in FIELDS})


def recover_logs(engine, settings, logger) -> None:
    """Copy runs that never reached MySQL, then close runs left in 'running'.

    Call only while holding the pipeline lock.
    """
    path = settings.logs_dir / "run_log.jsonl"
    latest = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue                                   # half-written line
            if item.get("db_name") == settings.db_name:
                latest[item["run_id"]] = item
    for item in latest.values():
        if item["db_logged"] is False and item["status"] != "running":
            log_run(engine, item)
            write_local(settings, item, True)
            logger.info("Recovered log of run %s into etl_run_log", item["run_id"])
    with engine.begin() as conn:
        closed = conn.execute(text(
            "UPDATE etl_run_log SET status='failed', end_time=NOW(3), "
            "error_stage='unknown', error_details='Run ended without a final status "
            "(process stopped)' WHERE status='running'")).rowcount
    if closed:
        logger.warning("Marked %s interrupted run(s) as failed", closed)
