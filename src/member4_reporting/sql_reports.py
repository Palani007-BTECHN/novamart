"""Member 4: execute the ten business queries and export them to CSV.

Run: python -m src.member4_reporting.sql_reports [run_id]
"""
from __future__ import annotations

import sys

import pandas as pd

from src.common.config import load_settings
from src.common.logging_setup import get_logger
from src.common.sqlutil import statements
from src.member3_loading.database import connect


def run_reports(engine, folder, run_id: str | None = None) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    results = {}
    with engine.connect() as conn:
        for name, sql in statements("member4_business_reports.sql"):
            if sql.upper().startswith("SET @RUN_ID") and run_id:
                conn.exec_driver_sql("SET @run_id = %s", (run_id,))
                continue
            cursor = conn.exec_driver_sql(sql)
            if name:
                results[name] = pd.DataFrame(cursor.fetchall(), columns=list(cursor.keys()))
                results[name].to_csv(folder / f"{name}.csv", index=False)
    return results


if __name__ == "__main__":
    config = load_settings()
    database = connect(config, get_logger(config.logs_dir), create=False)
    output = config.reports_dir / "sql"
    for title, table in run_reports(database, output, sys.argv[1] if len(sys.argv) > 1 else None).items():
        print(f"\n== {title} ==\n{table.head(15).to_string(index=False)}")
    print(f"\nFull results saved in {output}")
