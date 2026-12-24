"""Member 4: reconcile source, valid, rejected and loaded counts and totals.

Standalone: python -m src.member4_reporting.reconcile [run_id]
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import text


def _number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def reconcile(engine, run_id: str, counts: dict | None = None, folder: Path | None = None) -> tuple:
    """Return (checks DataFrame, passed). Works from the database, so tampering is detected."""
    with engine.connect() as conn:
        if counts is None:
            row = conn.execute(text("SELECT * FROM etl_run_log WHERE run_id=:r"), {"r": run_id}).mappings().first()
            if row is None:
                raise ValueError(f"Unknown run_id {run_id}")
            counts = dict(row)
        staged = pd.DataFrame(conn.execute(text(
            "SELECT s.*, t.order_id AS target_id, t.net_sales FROM staging_sales s "
            "LEFT JOIN sales t ON t.order_id = TRIM(s.order_id) AND s.load_action <> 'rejected' "
            "WHERE s.run_id=:r ORDER BY s.source_row"), {"r": run_id}).mappings().all())
        duplicates = conn.execute(text(
            "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM sales")).scalar()

    accepted, missing, wrong, source_gross, rejected_gross = [], [], [], 0.0, 0.0
    for row in staged.to_dict("records"):
        q, p, d = (_number(row[c]) for c in ("quantity", "unit_price", "discount"))
        gross = round(q * round(p, 2), 2) if q is not None and p is not None else 0.0
        source_gross += gross
        if row["load_action"] == "rejected":
            rejected_gross += gross
            continue
        expected = round(gross - round(d, 2), 2)
        accepted.append(expected)
        actual = float(row["net_sales"]) if pd.notna(row["net_sales"]) else None
        item = {"order_id": row["order_id"], "source_row": row["source_row"],
                "load_action": row["load_action"], "expected_net_sales": expected,
                "warehouse_net_sales": actual}
        if actual is None:
            missing.append(item)
        elif abs(actual - expected) > 0.005:
            wrong.append(item)

    unexplained = [w for w in wrong if w["load_action"] != "skipped"]
    skipped_difference = sum(w["warehouse_net_sales"] - w["expected_net_sales"]
                             for w in wrong if w["load_action"] == "skipped")
    expected_total = round(sum(accepted), 2)
    missing_total = sum(m["expected_net_sales"] for m in missing)
    difference_total = sum(w["warehouse_net_sales"] - w["expected_net_sales"] for w in wrong)
    warehouse_total = round(expected_total - missing_total + difference_total, 2)
    processed = sum(counts[c] for c in ("inserted_count", "updated_count",
                                        "unchanged_count", "skipped_count"))
    checks = []

    def check(name, expected, actual, note=""):
        ok = abs(float(expected) - float(actual)) <= 0.005
        checks.append({"check": name, "expected": round(float(expected), 2),
                       "actual": round(float(actual), 2),
                       "status": "PASS" if ok else "FAIL", "explanation": note})

    def info(name, value, note):
        checks.append({"check": name, "expected": None, "actual": round(float(value), 2),
                       "status": "INFO", "explanation": note})

    check("source = valid + rejected", counts["source_row_count"],
          counts["valid_row_count"] + counts["rejected_row_count"])
    check("staged rows = source rows", counts["source_row_count"], len(staged))
    check("valid = inserted + updated + unchanged + skipped", counts["valid_row_count"], processed,
          "skipped = already loaded (incremental mode)")
    check("accepted orders missing from warehouse", 0, len(missing))
    check("duplicate order_ids in warehouse", 0, duplicates)
    check("orders with unexplained amount differences", 0, len(unexplained))
    check("accepted net_sales = warehouse net_sales + skipped changes", expected_total,
          warehouse_total - skipped_difference)
    info("loaded rows", counts["loaded_row_count"], "rows written: inserted + updated")
    info("source gross amount (parsable rows)", source_gross, "before discounts and rejection")
    info("rejected gross amount", rejected_gross, "not loaded: see rejected_records")
    info("accepted net_sales", expected_total, "quantity x unit_price - discount")
    info("warehouse net_sales for this batch", warehouse_total, "read back from MySQL")
    info("difference from skipped changed orders", skipped_difference,
         "incremental mode keeps the earlier version; run full mode to apply corrections")

    result = pd.DataFrame(checks)
    if folder:
        folder.mkdir(parents=True, exist_ok=True)
        result.to_csv(folder / "reconciliation.csv", index=False)
        pd.DataFrame(missing + wrong, columns=["order_id", "source_row", "load_action",
                     "expected_net_sales", "warehouse_net_sales"]).to_csv(
            folder / "reconciliation_discrepancies.csv", index=False)
    return result, not (result["status"] == "FAIL").any()


def main() -> int:
    from src.common.config import load_settings
    from src.common.logging_setup import get_logger
    from src.member3_loading.database import connect

    settings = load_settings()
    engine = connect(settings, get_logger(settings.logs_dir), create=False)
    with engine.connect() as conn:
        run_id = sys.argv[1] if len(sys.argv) > 1 else conn.execute(text(
            "SELECT run_id FROM etl_run_log WHERE status IN ('success','partial_success') "
            "ORDER BY start_time DESC LIMIT 1")).scalar()
    if not run_id:
        print("No completed run found.")
        return 1
    result, passed = reconcile(engine, run_id, folder=settings.reports_dir / "runs" / run_id)
    print(f"Run {run_id}\n{result.to_string(index=False)}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
