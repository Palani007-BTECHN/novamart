"""Member 3: run all stages in order with logging and error handling."""
from __future__ import annotations

import time
import uuid
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import text

from src.common.config import Settings
from src.common.errors import DatabaseUnavailableError, ETLError, SimulatedFailure
from src.common.logging_setup import get_logger
from src.member1_extraction.extract import extract_data
from src.member1_extraction.profile import profile_data
from src.member2_transformation.transform import transform_data
from src.member2_transformation.validate import enforce_threshold, validate_data
from src.member3_loading.database import connect
from src.member3_loading.loader import load_masters, load_sales, stage_and_quarantine
from src.member3_loading.run_log import FIELDS, log_run, recover_logs, write_local
from src.member4_reporting.reconcile import reconcile
from src.member4_reporting.scorecard import quality_scorecard
from src.member4_reporting.verify import verify

COUNTERS = [f for f in FIELDS if f.endswith("_count")]


def run_pipeline(settings: Settings, batch: str | None = None, sales_file: str | None = None,
                 mode: str | None = None, fail_after: int | None = None,
                 crash_stage: str | None = None) -> dict:
    """Execute one ETL run and return its run record."""
    logger = get_logger(settings.logs_dir)
    batch = batch or settings.batch_name
    mode = mode or settings.load_mode
    if sales_file:
        sales_path, batch = Path(sales_file).resolve(), Path(sales_file).stem
    elif batch in settings.batches:
        sales_path = settings.source_dir / settings.batches[batch]
    else:
        raise ETLError(f"Unknown batch '{batch}'. Configured: {list(settings.batches)}")

    started, clock = datetime.now(), time.perf_counter()
    run_id = f"RUN-{started:%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"
    record = {"run_id": run_id, "batch_name": batch, "load_mode": mode,
              "source_file": sales_path.name, "start_time": started, "status": "running",
              **{c: 0 for c in COUNTERS}}
    folder = settings.reports_dir / "runs" / run_id
    folder.mkdir(parents=True, exist_ok=True)
    write_local(settings, record, False)
    logger.info("%s started: batch=%s mode=%s file=%s", run_id, batch, mode, sales_path.name)

    engine, lock, logged_start, stage = None, None, False, "connect"

    def enter(name: str) -> None:
        nonlocal stage
        stage = name
        logger.info("Stage: %s", name)
        if crash_stage == name:
            raise SimulatedFailure(f"Injected unexpected failure in stage '{name}'")

    try:
        engine = connect(settings, logger)
        lock = engine.connect()
        if lock.execute(text("SELECT GET_LOCK(:n, 0)"),
                        {"n": f"etl_{settings.db_name}"[:64]}).scalar() != 1:
            raise ETLError("Another pipeline run is already in progress")
        recover_logs(engine, settings, logger)
        log_run(engine, record)
        logged_start = True

        enter("extract")
        data = extract_data(settings, sales_path)
        record["source_row_count"] = len(data["sales"])
        profile_data(data, folder)

        enter("validate")
        clean, rejected = validate_data(data, settings, sales_path.name)
        record["valid_row_count"] = len(clean["sales"])
        record["rejected_row_count"] = int((rejected["source_file"] == sales_path.name).sum())
        rejected.to_csv(folder / "rejected_records.csv", index=False)
        rejected.to_csv(settings.rejected_dir / f"rejected_{run_id}.csv", index=False)
        stage_and_quarantine(engine, run_id, data["sales"], rejected, sales_path.name)
        quality_scorecard(data, rejected, sales_path.name, settings, folder)
        enforce_threshold(record["source_row_count"], record["valid_row_count"],
                          settings.min_valid_percentage)

        enter("transform")
        tables = transform_data(clean, settings)
        tables["sales"].to_csv(settings.processed_dir / f"processed_sales_{run_id}.csv", index=False)
        tables["reporting"].to_csv(folder / "reporting_dataset.csv", index=False)

        enter("load")
        load_masters(engine, tables)
        load_sales(engine, run_id, tables["sales"], mode, settings.chunk_size, record, fail_after)

        enter("reconcile")
        _, reconciled = reconcile(engine, run_id, record, folder)
        _, verified = verify(engine, folder)
        if not reconciled:
            record.update(status="failed", error_stage="reconcile",
                          error_details="Reconciliation failed: see reconciliation.csv")
        elif not verified or len(rejected):
            record["status"] = "partial_success"
        else:
            record["status"] = "success"
    except DatabaseUnavailableError as exc:
        record.update(status="failed", error_stage=stage, error_details=str(exc))
        logger.error("%s", exc)
    except (Exception, KeyboardInterrupt) as exc:
        record.update(status="failed", error_stage=stage,
                      error_details=f"{type(exc).__name__}: {exc}"[:2000])
        logger.error("%s failed in stage '%s': %s", run_id, stage, record["error_details"],
                     exc_info=not isinstance(exc, ETLError))
    finally:
        record["end_time"] = datetime.now()
        record["duration_seconds"] = round(time.perf_counter() - clock, 3)
        saved = False
        if logged_start:
            try:
                log_run(engine, record)
                saved = True
            except Exception as exc:                       # MySQL lost during the run
                logger.error("Could not write run log to MySQL: %s", exc)
        write_local(settings, record, saved)
        pd.DataFrame([{f: record.get(f) for f in FIELDS}]).to_csv(folder / "run_summary.csv", index=False)
        if lock is not None:
            try:
                lock.execute(text("SELECT RELEASE_LOCK(:n)"), {"n": f"etl_{settings.db_name}"[:64]})
                lock.close()
            except Exception as exc:
                logger.warning("Lock release skipped: %s", exc)
        if engine is not None:
            engine.dispose()
        logger.info("%s finished: status=%s source=%s valid=%s rejected=%s inserted=%s "
                    "updated=%s unchanged=%s skipped=%s", run_id, record["status"],
                    *[record[c] for c in ("source_row_count", "valid_row_count",
                                          "rejected_row_count", "inserted_count",
                                          "updated_count", "unchanged_count", "skipped_count")])
    return record
