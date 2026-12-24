"""Member 4: execute INC-01..INC-10 and the deliverable proofs, and record real results.

Run: python -m src.member4_reporting.incidents
Uses a separate database (<name>_demo) which is DROPPED and recreated each time.
"""
from __future__ import annotations

import csv
import dataclasses
import sys
from datetime import datetime

from sqlalchemy import text

from src.common.config import load_settings
from src.common.logging_setup import get_logger
from src.member3_loading.database import connect
from src.member3_loading.pipeline import run_pipeline
from src.member4_reporting.reconcile import reconcile


def main() -> int:
    base = load_settings()
    folder = base.source_dir.parent / "incidents"
    folder.mkdir(parents=True, exist_ok=True)
    settings = dataclasses.replace(
        base, db_name=f"{base.db_name}_demo", logs_dir=base.logs_dir / "demo",
        reports_dir=base.reports_dir / "incidents", retry_delay=0.2)
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    logger = get_logger(settings.logs_dir)
    engine = connect(settings, logger, reset=True)

    with open(base.source_dir / base.batches["batch1"], encoding="utf-8", newline="") as handle:
        header, *rows = list(csv.reader(handle))
    good = [r for i, r in enumerate(rows[:5])]            # first five rows are valid

    def make(name, head, body):
        path = folder / name
        with open(path, "w", encoding="utf-8", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(head)
            writer.writerows(body)
        return str(path)

    def changed(column, value):
        body = [list(r) for r in good]
        body[0][header.index(column)] = value
        return body

    def scalar(sql, **params):
        with engine.connect() as conn:
            return conn.execute(text(sql), params).scalar()

    def reasons(run):
        with engine.connect() as conn:
            return " ".join(conn.execute(text(
                "SELECT rejection_reason FROM rejected_records WHERE run_id=:r AND source_file LIKE 'inc%'"),
                {"r": run["run_id"]}).scalars())

    def run(path=None, **options):
        return run_pipeline(settings, sales_file=path, **options)

    evidence = []

    def record(code, title, passed, *runs, note=""):
        evidence.append((code, title, bool(passed), [r["run_id"] for r in runs], note))

    # Controlled failures first, while the warehouse is empty
    r = run(make("inc01_no_discount.csv", [h for h in header if h != "discount"],
                 [[v for h, v in zip(header, row) if h != "discount"] for row in good]))
    record("INC-01", "Missing discount column", r["status"] == "failed"
           and "discount" in r["error_details"] and scalar("SELECT COUNT(*) FROM sales") == 0, r,
           note=r.get("error_details"))
    r = run(make("inc02_text_quantity.csv", header, changed("quantity", "three")))
    record("INC-02", "Text in quantity", "INVALID_QUANTITY" in reasons(r) and r["loaded_row_count"] == 4, r,
           note=f"loaded {r['loaded_row_count']}, rejected {r['rejected_row_count']}")
    r = run(make("inc02_fixed.csv", header, good))
    record("INC-02 fix", "Corrected file rerun", r["inserted_count"] == 1 and r["unchanged_count"] == 4, r)

    connect(settings, logger, reset=True).dispose()
    first, second = run(batch="batch1"), run(batch="batch1")
    count, distinct = scalar("SELECT COUNT(*) FROM sales"), scalar("SELECT COUNT(DISTINCT order_id) FROM sales")
    record("INC-03", "Same batch processed twice", second["inserted_count"] == 0
           and count == distinct == first["inserted_count"], first, second,
           note=f"sales rows {count}, distinct order_ids {distinct}")
    r = run(batch="batch2", mode="incremental")
    record("BATCH-2", "Incremental load of new and old order_ids",
           r["inserted_count"] > 0 and r["skipped_count"] > 0 and r["updated_count"] == 0, r,
           note=f"inserted {r['inserted_count']}, skipped {r['skipped_count']}")

    r = run(make("inc04_unknown_product.csv", header, changed("product_id", "P999")))
    record("INC-04", "Unknown product_id", "UNKNOWN_PRODUCT" in reasons(r), r)

    healthy, settings = settings, dataclasses.replace(settings, db_port=1, connect_retries=1)
    down = run(batch="batch1")
    settings = healthy
    after = run(batch="batch1")
    record("INC-05", "Database unreachable (wrong port), then recovery",
           down["status"] == "failed" and after["status"] != "failed"
           and scalar("SELECT status FROM etl_run_log WHERE run_id=:r", r=down["run_id"]) == "failed",
           down, after, note="failed run was copied from the local log into etl_run_log")

    connect(settings, logger, reset=True).dispose()
    broken = run(batch="batch1", fail_after=20)
    partial = scalar("SELECT COUNT(*) FROM sales")
    fixed = run(batch="batch1")
    total = scalar("SELECT COUNT(*) FROM sales")
    record("INC-06", "Partial load then safe rerun", broken["status"] == "failed" and partial == 20
           and fixed["unchanged_count"] == 20 and total == fixed["valid_row_count"], broken, fixed,
           note=f"after failure {partial} rows; after rerun {total} rows")

    with engine.begin() as conn:
        conn.execute(text("UPDATE sales SET gross_amount=gross_amount+500, net_sales=net_sales+500 "
                          "ORDER BY order_id LIMIT 1"))
    _, before = reconcile(engine, fixed["run_id"], folder=settings.reports_dir / "inc07_detected")
    repair = run(batch="batch1")
    _, now = reconcile(engine, repair["run_id"])
    record("INC-07", "Warehouse total tampered, traced, repaired",
           not before and now and repair["updated_count"] == 1, fixed, repair,
           note="order found in inc07_detected/reconciliation_discrepancies.csv")

    r = run(make("inc08_bad_date.csv", header, changed("order_date", "31-02-2026")))
    record("INC-08", "Invalid date", "INVALID_ORDER_DATE" in reasons(r), r)
    header_only = run(make("inc09_header_only.csv", header, []))
    (folder / "inc09_zero_bytes.csv").write_bytes(b"")
    empty = run(str(folder / "inc09_zero_bytes.csv"))
    record("INC-09", "Empty input", header_only["status"] == empty["status"] == "failed",
           header_only, empty, note=header_only.get("error_details"))
    crash = run(batch="batch1", crash_stage="transform")
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO etl_run_log (run_id,batch_name,load_mode,source_file,start_time,status) "
                          "VALUES ('RUN-KILLED-DEMO','batch1','full','sales_orders.csv',NOW(3),'running')"))
    run(batch="batch1")
    record("INC-10", "No run is left without a final status or error",
           scalar("SELECT COUNT(*) FROM etl_run_log WHERE status='running'") == 0
           and scalar("SELECT COUNT(*) FROM etl_run_log WHERE status='failed' AND "
                      "(error_details IS NULL OR end_time IS NULL)") == 0, crash,
           note="crash logged with stage; killed run closed by recovery")

    lines = ["# Incident evidence (generated by actual execution)", "",
             f"Generated {datetime.now():%Y-%m-%d %H:%M} against database `{settings.db_name}`.", "",
             "| ID | Scenario | Result | Run IDs | Notes |", "|---|---|---|---|---|"]
    lines += [f"| {c} | {t} | {'PASS' if ok else 'FAIL'} | {'<br>'.join(ids)} | {n or ''} |"
              for c, t, ok, ids, n in evidence]
    (settings.reports_dir / "incident_evidence.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n" + "\n".join(f"{c:12} {'PASS' if ok else 'FAIL'}  {t}" for c, t, ok, _, _ in evidence))
    engine.dispose()
    return 0 if all(e[2] for e in evidence) else 1


if __name__ == "__main__":
    sys.exit(main())
